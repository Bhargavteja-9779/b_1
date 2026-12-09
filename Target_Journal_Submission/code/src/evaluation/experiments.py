"""Experiment orchestration (E1-E8 of the pre-registration). Every number in the manuscript comes from the CSVs
written here (results/*.csv) via src/statistics/analysis.py and src/visualization/*."""
import os, pickle, time
import numpy as np
import pandas as pd
from src.data.loader import HOSPITALS, VARS
from src.evaluation.patients import PatientSet
from src.evaluation import calibration as C
from src.evaluation.metrics import operating_point, boot_operating_point, ece, hour_level
from src.training.pipeline import load_scores, score_path
from src.preprocessing.features import build_features


# ------------------------------------------------------------------ helpers
def sets_for(cfg, data, fs, model, source, target, seed, scores=None):
    sc = scores if scores is not None else load_scores(cfg, fs, model, source, seed)
    sp_t, sp_s = data.splits[seed][target], data.splits[seed][source]
    rt, rs = data.raws[target], data.raws[source]
    w = cfg["detect_window"]
    pool = PatientSet(sc[target], rt.offsets, rt.y, sp_t["pool"], w)
    test = PatientSet(sc[target], rt.offsets, rt.y, sp_t["test"], w)
    cal = PatientSet(sc[source], rs.offsets, rs.y, sp_s["cal"], w)
    return cal, pool, test


def patient_covariates(data):
    """Label-free patient-level covariates for covariate-shift importance weighting."""
    cols = ["HR", "O2Sat", "Temp", "SBP", "MAP", "Resp", "WBC", "Creatinine", "Lactate"]
    out = {}
    allm = []
    for h, raw in data.raws.items():
        F = data.feats["full"][h]["F"]; names = data.feats["full"][h]["names"]; pid = data.feats["full"][h]["pid"]
        df = pd.DataFrame(F[:, [names.index(c) for c in cols]], columns=cols); df["pid"] = pid
        m = df.groupby("pid")[cols].mean().to_numpy()
        first = raw.offsets[:-1]
        stat = raw.S[first][:, :5]                                   # Age, Gender, Unit1, Unit2, HospAdmTime
        L = np.log(raw.lengths)[:, None]
        frac = np.array([np.isfinite(raw.X[raw.offsets[i]:raw.offsets[i + 1]]).mean() for i in range(raw.n_patients)])[:, None]
        out[h] = np.hstack([m, stat, L, frac]).astype(np.float64); allm.append(out[h])
    med = np.nanmedian(np.vstack(allm), axis=0); med = np.where(np.isfinite(med), med, 0.0)
    for h in out:
        out[h] = np.where(np.isnan(out[h]), med, out[h])
    return out


def unit_of(raw):
    """1 = Unit1 (MICU), 2 = Unit2 (SICU), 0 = other/unknown, from the first row of each stay."""
    s = raw.S[raw.offsets[:-1]]
    u = np.zeros(len(s), int)
    u[(s[:, 2] == 1) & ~(s[:, 3] == 1)] = 1
    u[(s[:, 3] == 1) & ~(s[:, 2] == 1)] = 2
    return u


def _boot(ps, tau, cfg, R):
    return boot_operating_point(ps, tau, cfg["n_boot"], R, seed=7)


def record(base, method, alpha, tau, test, cfg, calib_ms=np.nan, R=None, extra=None):
    R = R or cfg["cooldown_hours"]
    op = operating_point(test, tau, R)
    ci = _boot(test, tau, cfg, R)
    r = dict(base); r.update(method=method, alpha=alpha, calib_ms=calib_ms, cooldown=R, window=test.window)
    r.update(op)
    r.update(fai_lo=ci["fai_ci"][0], fai_hi=ci["fai_ci"][1], sens_lo=ci["sens_ci"][0], sens_hi=ci["sens_ci"][1],
             rate_lo=ci["rate_ci"][0], rate_hi=ci["rate_ci"][1])
    if extra: r.update(extra)
    return r


def _timed(fn, *a, **k):
    t0 = time.perf_counter(); v = fn(*a, **k); return v, (time.perf_counter() - t0) * 1000.0


# ------------------------------------------------------------------ E1/E2/E5(physio)/E7: operating points
def eval_combo(cfg, data, cov, fs, model, source, target, seed, exp="E1", scores=None, perturb="none", full_methods=True):
    cal, pool, test = sets_for(cfg, data, fs, model, source, target, seed, scores)
    base = dict(exp=exp, featureset=fs, model=model, source=source, target=target, seed=seed, perturb=perturb,
                n_pool=pool.N, n_test=test.N, prev_test=float(test.septic.mean()), prev_pool=float(pool.septic.mean()),
                prev_cal=float(cal.septic.mean()))
    rows = []
    pi_max, delta = cfg["pi_max"], cfg["delta"]
    eps = C.dkw_eps(pool.N, delta)
    # label-free IW weights need only source covariates and unlabeled target covariates
    w_all = None
    if full_methods:
        cs = cov[source][data.splits[seed][source]["cal"]]; ct = cov[target][data.splits[seed][target]["pool"]]
        w_all = C.density_ratio_weights(cs, ct, cfg["iw_clip"], seed)
    for alpha in cfg["alphas"]:
        tau_s = C.tau_src(cal, alpha); inc_s = C.src_incidence(cal, tau_s)
        taus = {}
        taus["SRC"] = (tau_s, 0.0)
        taus["UQ"] = _timed(C.tau_uq, pool.maxfull, inc_s)
        taus["PB"] = _timed(C.tau_pb, pool.maxfull, alpha, pi_max)
        taus["PB-DKW"] = _timed(C.tau_pb, pool.maxfull, alpha, pi_max, eps)
        taus["ORACLE"] = (C.tau_oracle(test, alpha), np.nan)
        if full_methods:
            fs_hour = float((cal.S[cal.mask] >= tau_s).mean())
            hourly = pool.S[pool.mask]
            taus["UQ-hour"] = _timed(lambda: float(np.quantile(hourly, 1.0 - fs_hour)) if fs_hour > 0 else np.inf)
            taus["UQ-rate"] = _timed(C.tau_uq_rate, pool, cal, tau_s, cfg["cooldown_hours"])
            neg_cal = ~cal.septic
            taus["IW"] = _timed(C.tau_iw, cal.maxfull[neg_cal], w_all[neg_cal], alpha)
            negp = pool.maxfull[~pool.septic]
            taus["LOCAL-plugin"] = _timed(C.tau_local, negp, alpha)
            taus["LOCAL-CP"] = _timed(C.tau_local, negp, alpha, delta)
        for method, (tau, ms) in taus.items():
            rows.append(record(base, method, alpha, tau, test, cfg, ms))
    # E7 sensitivity of policy parameters (primary alpha): cooldown R and detection window
    if exp == "E1" and full_methods:
        a = cfg["alpha_primary"]; tau_s = C.tau_src(cal, a)
        t_pb = C.tau_pb(pool.maxfull, a, pi_max, eps); t_or = C.tau_oracle(test, a)
        for R in cfg["cooldown_grid"]:
            for m, tau in (("SRC", tau_s), ("PB-DKW", t_pb), ("ORACLE", t_or)):
                rows.append(record(dict(base, exp="E7_cooldown"), m, a, tau, test, cfg, R=R))
        for w in cfg["detect_window_grid"]:
            test.set_window(w)
            for m, tau in (("SRC", tau_s), ("PB-DKW", t_pb), ("ORACLE", t_or)):
                rows.append(record(dict(base, exp="E7_window"), m, a, tau, test, cfg))
        test.set_window(cfg["detect_window"])
    return rows, (cal, pool, test)


def model_level_metrics(cfg, data, fs, model, source, target, seed, scores=None):
    _, _, test = sets_for(cfg, data, fs, model, source, target, seed, scores)
    s, y = test.S[test.mask], test.Y[test.mask]
    d = dict(featureset=fs, model=model, source=source, target=target, seed=seed, n_test=test.N)
    d.update(hour_level(s, y))
    if model != "sirs":
        p = 1.0 / (1.0 + np.exp(-s.astype(np.float64)))
        d["ece"] = ece(y, p); d["brier"] = float(np.mean((p - y) ** 2))
    return d


# ------------------------------------------------------------------ coverage engine (E3/E4/E7)
def mc_coverage(cfg, rng, cal, pool, test, alpha, n, pi_prime=None, pi_maxes=None, deltas=None, tag="E3"):
    pi_maxes = pi_maxes or [cfg["pi_max"]]; deltas = deltas or [cfg["delta"]]
    negs = np.sort(test.maxfull[~test.septic]); poss = np.sort(test.maxwin[test.septic])
    fai = lambda tau: (len(negs) - np.searchsorted(negs, tau, "left")) / len(negs) if np.isfinite(tau) else (0.0 if tau > 0 else 1.0)
    sens = lambda tau: (len(poss) - np.searchsorted(poss, tau, "left")) / len(poss) if np.isfinite(tau) else (0.0 if tau > 0 else 1.0)
    tau_s = C.tau_src(cal, alpha); inc_s = C.src_incidence(cal, tau_s)
    n_eff = pool.N if n == 0 else min(n, pool.N)
    pos_idx, neg_idx = np.where(pool.septic)[0], np.where(~pool.septic)[0]
    R = cfg["n_resamples"]
    single = (n == 0 and pi_prime is None)
    meth = {}
    def add(name, tau, ok_labeled=True):
        f, s = fai(tau), sens(tau)
        meth.setdefault(name, []).append((tau, f, s))
    for r in range(1 if single else R):
        if pi_prime is None:
            idx = np.arange(pool.N) if n == 0 else rng.choice(pool.N, n_eff, replace=False)
        else:
            npos = int(round(pi_prime * n_eff)); nneg = n_eff - npos
            idx = np.concatenate([rng.choice(pos_idx, npos, replace=npos > len(pos_idx)),
                                  rng.choice(neg_idx, nneg, replace=nneg > len(neg_idx))])
        pm, sp_ = pool.maxfull[idx], pool.septic[idx]
        for pmx in pi_maxes:
            add(f"PB|pi_max={pmx}", C.tau_pb(pm, alpha, pmx))
            for dl in deltas:
                add(f"PB-DKW|pi_max={pmx}|delta={dl}", C.tau_pb(pm, alpha, pmx, C.dkw_eps(len(idx), dl)))
        add("UQ", C.tau_uq(pm, inc_s))
        negp = pm[~sp_]
        add("LOCAL-plugin", C.tau_local(negp, alpha))
        for dl in deltas:
            add(f"LOCAL-CP|delta={dl}", C.tau_local(negp, alpha, dl))
    rows = []
    for k, v in meth.items():
        a = np.array(v, float); tau, f, s = a[:, 0], a[:, 1], a[:, 2]
        name = k.split("|")[0]; kv = dict(x.split("=") for x in k.split("|")[1:])
        pi_true = pi_prime if pi_prime is not None else float(pool.septic.mean())
        if name in ("PB", "PB-DKW"):                      # general guarantee for any true prevalence: FAI <= alpha (1-pi_max)/(1-pi)
            bound = alpha * (1.0 - float(kv["pi_max"])) / (1.0 - pi_true); cov_bound = float(np.mean(f <= bound + 1e-12))
        else:
            bound, cov_bound = np.nan, np.nan
        rows.append(dict(exp=tag, method=name, alpha=alpha, n_req=n, n=n_eff, pi_prime=pi_prime if pi_prime is not None else np.nan,
                         pi_max=float(kv.get("pi_max", np.nan)), delta=float(kv.get("delta", np.nan)), n_draws=len(v),
                         coverage=float(np.mean(f <= alpha + 1e-12)), bound=bound, coverage_bound=cov_bound, mean_fai=float(f.mean()), sd_fai=float(f.std()),
                         mean_sens=float(s.mean()), sd_sens=float(s.std()), p_no_alert=float(np.mean(~np.isfinite(tau) & (tau > 0)))))
    # SRC reference (no resampling)
    rows.append(dict(exp=tag, method="SRC", alpha=alpha, n_req=n, n=np.nan, pi_prime=np.nan, pi_max=np.nan, delta=np.nan, n_draws=1,
                     coverage=float(fai(tau_s) <= alpha + 1e-12), bound=np.nan, coverage_bound=np.nan, mean_fai=float(fai(tau_s)), sd_fai=0.0, mean_sens=float(sens(tau_s)),
                     sd_sens=0.0, p_no_alert=0.0))
    return rows


def run_coverage(cfg, data, fs, model, source, target, seed, cal, pool, test, cell_id):
    rows = []
    sizes = sorted(set(cfg["silent_sizes"]) | set(cfg["local_sizes"]))
    rng = np.random.RandomState(seed * 1000 + cell_id)
    base = dict(featureset=fs, model=model, source=source, target=target, seed=seed, prev_pool=float(pool.septic.mean()))
    for n in sizes:
        for alpha in cfg["alphas"]:
            big = alpha == cfg["alpha_primary"]
            pm = cfg["pi_max_grid"] if big and n in (0, 1000, 2000) else None
            dl = [0.01, 0.05, 0.10] if big and n in (0, 1000, 2000) else None
            for r in mc_coverage(cfg, rng, cal, pool, test, alpha, n, pi_maxes=pm, deltas=dl, tag="COV"):
                r.update(base); rows.append(r)
    # prevalence shift (E4a): pool resampled to prevalence pi' at n=1000 (n=500 in quick mode), primary alpha
    n_prev = 1000 if 1000 in sizes else max(sizes)
    for pp in cfg["prevalence_grid"]:
        for r in mc_coverage(cfg, rng, cal, pool, test, cfg["alpha_primary"], n_prev, pi_prime=pp, pi_maxes=cfg["pi_max_grid"],
                             deltas=[cfg["delta"]], tag="COV_prev"):
            r.update(base); rows.append(r)
    return rows


# ------------------------------------------------------------------ E4b/c perturbations of the target hospital
def perturb_raw(raw, kind, level, seed):
    from src.data.loader import Raw
    X = raw.X.copy(); rng = np.random.RandomState(seed)
    if kind == "thin":
        keep = rng.rand(*X[:, 8:].shape) < level
        sub = X[:, 8:]; sub[~keep] = np.nan; X[:, 8:] = sub
    elif kind == "noise":
        for j in range(8):
            v = X[:, j]; sd = np.nanstd(v)
            m = ~np.isnan(v); v[m] = v[m] + rng.normal(0, level * sd, m.sum())
            X[:, j] = v
    return Raw(X, raw.S, raw.y, raw.offsets, raw.pids)


def perturbed_target_features(data, target, kind, level, seed=12345):
    r = perturb_raw(data.raws[target], kind, level, seed)
    F, names, pid, _ = build_features(r, "full")
    return F, names


def run_perturbations(cfg, data, cov, log):
    rows = []
    for target in HOSPITALS:
        for kind, grid in (("thin", cfg["thin_grid"]), ("noise", cfg["noise_grid"])):
            for level in grid:
                if (kind == "thin" and level == 1.0) or (kind == "noise" and level == 0.0):
                    continue
                F, names = perturbed_target_features(data, target, kind, level)
                log.info(f"perturbation {kind}={level} target={target}")
                for model in cfg["models"]:
                    for source in HOSPITALS:
                        for seed in cfg["robustness_seeds"]:
                            m = pickle.load(open(score_path(cfg, "full", model, source, seed) + ".model.pkl", "rb"))
                            sc = load_scores(cfg, "full", model, source, seed)
                            sc = dict(sc); sc[target] = m.predict(F, data.raws[target].offsets, names)
                            r, _ = eval_combo(cfg, data, cov, "full", model, source, target, seed, exp="E4_" + kind, scores=sc,
                                              perturb=f"{kind}={level}", full_methods=False)
                            rows += r
    return rows


# ------------------------------------------------------------------ E5 within-hospital ICU-type shift
def run_subgroup(cfg, data, fs, model, seed):
    rows = []
    for h in HOSPITALS:
        cal, pool, test = sets_for(cfg, data, fs, model, h, h, seed)
        u = unit_of(data.raws[h])
        up, ut = u[pool.idx], u[test.idx]
        for a_unit, d_unit, name in ((1, 2, "MICU->SICU"), (2, 1, "SICU->MICU")):
            sc = load_scores(cfg, fs, model, h, seed)
            raw = data.raws[h]
            pool_c = PatientSet(sc[h], raw.offsets, raw.y, pool.idx[up == a_unit], cfg["detect_window"])
            pool_d = PatientSet(sc[h], raw.offsets, raw.y, pool.idx[up == d_unit], cfg["detect_window"])
            test_d = PatientSet(sc[h], raw.offsets, raw.y, test.idx[ut == d_unit], cfg["detect_window"])
            if test_d.n_neg < 50 or test_d.n_pos < 5 or pool_c.N < 50: continue
            a = cfg["alpha_primary"]
            base = dict(exp="E5_unit", featureset=fs, model=model, source=h, target=h, seed=seed, perturb=name,
                        n_pool=pool_c.N, n_test=test_d.N, prev_test=float(test_d.septic.mean()), prev_pool=float(pool_c.septic.mean()),
                        prev_cal=float(cal.septic.mean()))
            tau_s = C.tau_src(cal, a)
            cand = {"SRC": tau_s,
                    "PB-DKW(cal-unit pool)": C.tau_pb(pool_c.maxfull, a, cfg["pi_max"], C.dkw_eps(pool_c.N, cfg["delta"])),
                    "PB-DKW(deploy-unit pool)": C.tau_pb(pool_d.maxfull, a, cfg["pi_max"], C.dkw_eps(pool_d.N, cfg["delta"])),
                    "LOCAL-CP(cal-unit pool)": C.tau_local(pool_c.maxfull[~pool_c.septic], a, cfg["delta"]),
                    "ORACLE": C.tau_oracle(test_d, a)}
            for m, tau in cand.items():
                rows.append(record(base, m, a, tau, test_d, cfg))
    return rows


# ------------------------------------------------------------------ E8 error analysis (false alerts by stratum)
def error_analysis(cfg, data, fs, model, seed, source, target):
    cal, pool, test = sets_for(cfg, data, fs, model, source, target, seed)
    a = cfg["alpha_primary"]
    taus = {"SRC": C.tau_src(cal, a), "PB-DKW": C.tau_pb(pool.maxfull, a, cfg["pi_max"], C.dkw_eps(pool.N, cfg["delta"])),
            "ORACLE": C.tau_oracle(test, a)}
    raw = data.raws[target]; u = unit_of(raw)[test.idx]
    dens = np.array([np.isfinite(raw.X[raw.offsets[i]:raw.offsets[i + 1]]).mean() for i in test.idx])
    rows = []
    q = lambda x, k: np.digitize(x, np.quantile(x, np.linspace(0, 1, k + 1)[1:-1]))
    strata = {"unit": u, "length_tertile": q(test.lens, 3), "obs_density_tertile": q(dens, 3)}
    for m, tau in taus.items():
        al = test.maxfull >= tau
        first = np.where(al, (test.S >= tau).argmax(1), -1)
        for sname, lab in strata.items():
            for val in np.unique(lab):
                s = lab == val
                neg, pos = s & ~test.septic, s & test.septic
                rows.append(dict(featureset=fs, model=model, source=source, target=target, seed=seed, method=m, alpha=a, tau=float(tau),
                                 stratum=sname, level=int(val), n=int(s.sum()), n_neg=int(neg.sum()), n_pos=int(pos.sum()),
                                 fai=float(al[neg].mean()) if neg.any() else np.nan,
                                 sens=float((test.maxwin[pos] >= tau).mean()) if pos.any() else np.nan,
                                 first_alert_hour_med=float(np.median(first[al & s])) if (al & s).any() else np.nan))
        # 2x2 patient-level table (aggregated later)
        rows.append(dict(featureset=fs, model=model, source=source, target=target, seed=seed, method=m, alpha=a, tau=float(tau),
                         stratum="confusion", level=0, n=int(test.N), n_neg=int((~test.septic).sum()), n_pos=int(test.septic.sum()),
                         tp=int((al & test.septic).sum()), fp=int((al & ~test.septic).sum()),
                         fn=int((~al & test.septic).sum()), tn=int((~al & ~test.septic).sum())))
    return rows
