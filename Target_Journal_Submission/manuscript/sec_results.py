"""Results section: every number comes from R (results/*.csv, statistics.json)."""
import numpy as np


def _first_ok(r, cfg):
    d = r.cov[(r.cov.featureset == "full") & (r.cov.model == "gbdt") & (r.cov.kind == "cross") & (r.cov.method == "PB") & (r.cov.exp == "COV") & np.isclose(r.cov.alpha, r.alpha)
              & np.isclose(r.cov.pi_max, cfg["pi_max"]) & (r.cov.n_req > 0)].sort_values("n_req")
    ok = d.coverage_mean >= 0.95
    for i in range(len(d)):
        if ok.iloc[i:].all(): return int(d.n_req.iloc[i])
    return "NA"


def _win(r):
    s = r.sens[(r.sens.model == "gbdt") & (r.sens.kind == "cross") & (r.sens.featureset == "full") & (r.sens.exp == "E7_window")]
    dd = {m: float(s[(s.method == m) & (s.key == 24)].sens_mean.iloc[0] - s[(s.method == m) & (s.key == 12)].sens_mean.iloc[0]) for m in ("SRC", "PB-DKW", "ORACLE")}
    return f"{min(dd.values()):.3f}–{max(dd.values()):.3f} (SRC, PB-DKW, ORACLE)"


def _seed_view(r, cfg):
    """Seeds in which PB-DKW met coverage >= 0.95 in every (direction, n >= 1000) cell, and the one-sided exact 95 % lower bound for the proportion of seeds."""
    from scipy.stats import beta
    c = r.covcells
    c = c[(c.exp == "COV") & (c.method == "PB-DKW") & (c.model == "gbdt") & (c.featureset == "full") & np.isclose(c.alpha, r.alpha) & np.isclose(c.pi_max, cfg["pi_max"])
          & np.isclose(c.delta, cfg["delta"]) & ((c.n_req >= 1000) | (c.n_req == 0))]
    ok = c.groupby("seed").cell_ok.min(); k, n = int((ok == 1).sum()), int(len(ok))
    return k, n, (float(beta.ppf(0.05, k, n - k + 1)) if k > 0 else 0.0)


def results(doc, r, cfg, fig, tab, place=lambda *k: None):
    f, pc = r.f, r.pct
    a = r.alpha; D = r.ds.set_index("hospital")
    doc.h("Results", 1)
    # ------------------------------------------------------------------ cohort and score generators
    doc.h("Cohort and score generators", 2)
    doc.p(f"Hospital A contributed {int(D.loc['A','patients']):,} stays ({int(D.loc['A','hourly_rows']):,} hourly rows; {int(D.loc['A','septic']):,} septic, {f(D.loc['A','septic_pct'],1)} %) and hospital B {int(D.loc['B','patients']):,} stays "
          f"({int(D.loc['B','hourly_rows']):,} rows; {int(D.loc['B','septic']):,} septic, {f(D.loc['B','septic_pct'],1)} %; Table {tab['t1']}, Fig. {fig['dataset']}). "
          f"Observation density differed between hospitals for several variables (Fig. {fig['dataset']}b). The leakage audit found no duplicated patient series within or across hospitals and no overlap between splits.")
    g = lambda mo, s, t: r.mm[(r.mm.featureset == "full") & (r.mm.model == mo) & (r.mm.source == s) & (r.mm.target == t)].iloc[0]
    doc.p(f"Hour-level discrimination fell when scores were transported (Table {tab['t2']}, Fig. {fig['roc']}). For LightGBM, AUROC was {f(g('gbdt','A','A').auroc_mean)} (A→A) and {f(g('gbdt','B','B').auroc_mean)} (B→B) within hospital, "
          f"and {f(g('gbdt','A','B').auroc_mean)} (A→B) and {f(g('gbdt','B','A').auroc_mean)} (B→A) across hospitals; for logistic regression {f(g('lr','A','B').auroc_mean)} and {f(g('lr','B','A').auroc_mean)}, and for the GRU {f(g('gru','A','B').auroc_mean)} and {f(g('gru','B','A').auroc_mean)} across hospitals. "
          f"The SIRS rule reached {f(g('sirs','A','A').auroc_mean)}–{f(g('sirs','B','B').auroc_mean)}. LightGBM was the strongest score generator in every direction and is the reference model below.")
    place("dataset","t1","roc","t2")
    # ------------------------------------------------------------------ RQ1
    doc.h("RQ1: a source-calibrated threshold does not transport", 2)
    gb = lambda kind, meth, col, al=None, d=3: r.ms("gbdt", kind, meth, col, al, d)
    doc.p(f"With the threshold chosen on the source-calibration split to give FAI = {a:.2f}, within-hospital deployment reproduced the target (LightGBM: FAI {gb('within','SRC','fai')}), "
          f"whereas cross-hospital deployment did not (FAI {gb('cross','SRC','fai')}; Table {tab['t3']}, Fig. {fig['gap']}a). The deviation depended on direction: for LightGBM, A→B gave FAI {f(r.d('gbdt','A','B','SRC','fai')[0])} (below nominal) and B→A gave {f(r.d('gbdt','B','A','SRC','fai')[0])}. "
          f"Logistic regression ({r.ms('lr','cross','SRC','fai')}) and the GRU ({r.ms('gru','cross','SRC','fai')}) deviated more. Alert burden followed: {f(r.m('gbdt','cross','SRC','rate')[0],1)} versus {f(r.m('gbdt','within','SRC','rate')[0],1)} alerts per 100 patient-days (LightGBM, 12-h cooldown), "
          f"and normalized utility fell from {f(r.m('gbdt','within','SRC','util')[0])} to {f(r.m('gbdt','cross','SRC','util')[0])}. Timely sensitivity did not fall ({f(r.m('gbdt','cross','SRC','sens')[0])} vs {f(r.m('gbdt','within','SRC','sens')[0])}), "
          "so the extra alerts bought no additional detection at the same threshold, only more burden when moving between hospitals. "
          f"The SIRS rule needs no training and the same integer threshold was selected from either source, so its FAI depended on the target hospital (A: {f(r.d('sirs','A','A','SRC','fai')[0])}, B: {f(r.d('sirs','B','B','SRC','fai')[0])}) rather than on the direction of transport; "
          f"the mean was {f(r.m('sirs','cross','SRC','fai')[0])} in both settings, below nominal because the discrete score cannot reach {a:.2f}.")
    h = {m: r.t(f"H1_{m}") for m in ("gbdt", "lr", "gru")}
    doc.p(f"Confirmatory test H1 was met for all three trainable models: |FAI − α| was larger under cross-hospital than within-hospital deployment in every one of the {h['gbdt']['n']} seeds "
          f"(mean paired difference {f(h['gbdt']['effect'])} [95 % CI {f(h['gbdt']['ci'][0])}–{f(h['gbdt']['ci'][1])}] for LightGBM, {f(h['lr']['effect'])} for logistic regression and {f(h['gru']['effect'])} for the GRU; "
          f"Holm-adjusted p = {r.p(h['gbdt']['p_holm'])} for each, the smallest value attainable with {h['gbdt']['n']} paired seeds in an exact test; Table {tab['t10']}).")
    place("gap","t3","t10")
    # ------------------------------------------------------------------ RQ2
    doc.h("RQ2: what unlabeled thresholds achieve", 2)
    meet = lambda mth: pc(r.m("gbdt", "cross", mth, "meets")[0], 0)
    doc.p(f"Table {tab['t4']} and Fig. {fig['methods']} compare the threshold rules for LightGBM under cross-hospital deployment (α = {a:.2f}). "
          f"**Unlabeled quantile matching (UQ)** landed close to the nominal incidence on average (FAI {gb('cross','UQ','fai')}) with timely sensitivity {gb('cross','UQ','sens')}, close to the target oracle ({gb('cross','ORACLE','sens')}), "
          f"but it has no guarantee: FAI was at or below α in only {meet('UQ')} % of seed × direction runs, and across silent-pool resamples coverage P(FAI ≤ α) was {f(r.c('gbdt','cross','UQ',0)[0],2)} when the whole pool was used (Table {tab['t5']}, Fig. {fig['cov']}a). "
          f"**Importance weighting (IW)** removed only a small part of the transport gap (FAI {gb('cross','IW','fai')}; reduction in |FAI − α| relative to SRC, exploratory comparison {f(r.pair[(r.pair.model=='gbdt')&(r.pair.featureset=='full')&(r.pair.method=='IW')].absdev_gain_vs_SRC.iloc[0])}). "
          f"**The prevalence-bounded rules** were conservative by construction: PB gave FAI {gb('cross','PB','fai')} and PB-DKW {gb('cross','PB-DKW','fai')} against the nominal {a:.2f}, and they were the only label-free rules whose FAI was at or below α in {meet('PB')} % (PB) and {meet('PB-DKW')} % (PB-DKW) of seed × direction runs. "
          f"Coverage of PB-DKW was {f(r.c('gbdt','cross','PB-DKW',0,pi_max=cfg['pi_max'],delta=cfg['delta'])[0],2)} at every silent-pool size (Fig. {fig['cov']}), trivially so below the minimum size at which it issues any alert; with π~max~ = {cfg['pi_max']:.2f} and δ = {cfg['delta']:.2f} it cannot issue any alert for n < {int(np.ceil(np.log(1/cfg['delta'])/(2*(a*(1-cfg['pi_max']))**2)))} stays "
          f"(the slack ε~n~ then exceeds α(1 − π~max~)), and its sensitivity rose from {f(r.c('gbdt','cross','PB-DKW',500,pi_max=cfg['pi_max'],delta=cfg['delta'],col='mean_sens')[0],2)} at n = 500 to {f(r.c('gbdt','cross','PB-DKW',0,pi_max=cfg['pi_max'],delta=cfg['delta'],col='mean_sens')[0],2)} with the whole pool. "
          f"Patient-level positive predictive value (share of alerted stays that were septic) was {gb('cross','SRC','ppv')} for SRC, {gb('cross','UQ','ppv')} for UQ, {gb('cross','PB-DKW','ppv')} for PB-DKW and {gb('cross','ORACLE','ppv')} for the oracle, because the conservative rules alert fewer non-septic stays. "
          f"PB without the DKW slack reached coverage {f(r.c('gbdt','cross','PB',100,pi_max=cfg['pi_max'])[0],2)} at n = 100 and ≥ 0.95 from n = {_first_ok(r, cfg)} onward.")
    t2b, t2c = r.t("H2b_gbdt"), r.t("H2c_gbdt")
    o05 = r.m("gbdt", "cross", "ORACLE", "sens", 0.05); o05f = r.m("gbdt", "cross", "ORACLE", "fai", 0.05)
    doc.p(f"Confirmatory test H2b was met: PB-DKW attained coverage ≥ 0.95 in {t2b['k']} of {t2b['n']} (direction × seed × n ≥ 1,000) cells (proportion {f(t2b['frac_cells'],2)}, exact 95 % CI {f(t2b['ci'][0],3)}–{f(t2b['ci'][1],3)}; Holm-adjusted p = {r.p(t2b['p_holm'])}); "
          f"the test treats the cells as independent, which they are not (they share seeds, test patients and nested pools), and with coverage 1.00 in every cell it can hardly fail to reject. We therefore also counted seeds, the independent replication units: "
          f"PB-DKW met coverage ≥ 0.95 in every cell in {_seed_view(r, cfg)[0]} of {_seed_view(r, cfg)[1]} seeds (one-sided exact 95 % lower confidence bound for the proportion of seeds {f(_seed_view(r, cfg)[2], 2)}). Mean FAI in these cells was far below α. "
          f"H2c (cost) was also met: averaged over the four directions, timely sensitivity was {f(t2c['pbdkw_mean'])} for PB-DKW against {f(t2c['oracle_mean'])} for the target oracle, a difference of {f(t2c['effect'])} (95 % CI {f(t2c['ci'][0])}–{f(t2c['ci'][1])}; Holm-adjusted p = {r.p(t2c['p_holm'])}). "
          f"The cost is largely slack rather than a worse ranking of patients: PB-DKW's operating point lies on the same sensitivity–FAI curve as the oracle thresholds (Fig. {fig['frontier']}a). "
          f"The oracle for α = 0.05 reaches FAI {f(o05f[0])} with timely sensitivity {f(o05[0])}, close to PB-DKW at α = {a:.2f} (FAI {f(r.m('gbdt','cross','PB-DKW','fai')[0])}, sensitivity {f(r.m('gbdt','cross','PB-DKW','sens')[0])}).")
    place("methods","t4","cov","t5","frontier")
    # ------------------------------------------------------------------ RQ3
    le = r.le[(r.le.model == "gbdt") & (r.le.n_req > 0)].sort_values("n_req")
    pbs = float(le.pbdkw_sens.iloc[0]); above = le[le.sens >= pbs]; below = le[le.sens < pbs]
    doc.h("RQ3: label efficiency", 2)
    doc.p(f"Labeled local calibration with the exact one-sided Clopper–Pearson bound (LOCAL-CP) had coverage {f(r.c('gbdt','cross','LOCAL-CP',100,delta=cfg['delta'])[0],2)} at n = 100 labeled pool patients and {f(r.c('gbdt','cross','LOCAL-CP',0,delta=cfg['delta'])[0],2)} with the whole pool (cross-hospital), "
          f"while the plug-in version covered about half of the time ({f(r.c('gbdt','cross','LOCAL-plugin',1000)[0],2)} at n = 1,000). Averaged over all four directions, LOCAL-CP overtook the sensitivity of PB-DKW with the whole unlabeled pool ({f(pbs)}) between n = {int(below.n_req.iloc[-1])} ({f(below.sens.iloc[-1])}) and "
          f"n = {int(above.n_req.iloc[0])} ({f(above.sens.iloc[0])}) labeled patients (Fig. {fig['frontier']}b), so H3 (a break-even labeled sample exists in the tested range) was supported. "
          "The break-even is small because FAI only needs the whole-stay outcome status of non-septic patients, which are the majority. This does not make PB-DKW redundant: it needs no labels and can be applied on the first day of silent mode, but it is not the efficient choice once the outcome status of about a hundred patients is available.")
    # ------------------------------------------------------------------ ablation
    doc.h("Ablation and alert policies", 2)
    doc.p(f"Each component of PB-DKW changed the result as designed (Fig. {fig['ablation']}a,b; LightGBM, cross-hospital): hour-level quantile matching (UQ-hour) overshot more than patient-level matching (FAI {gb('cross','UQ-hour','fai')} vs {gb('cross','UQ','fai')}); "
          f"adding the prevalence bound moved FAI to {gb('cross','PB','fai')} and adding the DKW slack to {gb('cross','PB-DKW','fai')}, each at a cost in sensitivity ({gb('cross','UQ','sens')} → {gb('cross','PB','sens')} → {gb('cross','PB-DKW','sens')}). "
          f"Replaying the first-alert thresholds under the cooldown policy P2 gave {f(r.m('gbdt','cross','SRC','rate')[0],1)} (SRC), {f(r.m('gbdt','cross','PB-DKW','rate')[0],1)} (PB-DKW) and {f(r.m('gbdt','cross','ORACLE','rate')[0],1)} (oracle) alerts per 100 patient-days at R = 12 h; shortening the cooldown to 6 h or lengthening it to 24 h scaled all rates without changing their order (Fig. {fig['ablation']}c). "
          f"Matching the alert rate of the cooldown policy directly (UQ-rate) gave FAI {gb('cross','UQ-rate','fai')} in the first-alert metric, i.e. matching one policy's burden does not transfer to the other policy's FAI. Narrowing the detection window from 24 h to 12 h lowered timely sensitivity by {_win(r)} without changing the ordering of the methods (Additional file 2).")
    place("ablation")
    # ------------------------------------------------------------------ RQ4
    doc.h("RQ4: robustness", 2)
    pv = lambda meth, pp, col="mean_fai": r.c("gbdt", "cross", meth, 1000 if (r.cov[(r.cov.exp == "COV_prev")].n_req.eq(1000).any()) else 0, col=col, pi_max=(None if meth == "UQ" else cfg["pi_max"]), delta=(cfg["delta"] if meth == "PB-DKW" else None), exp="COV_prev", pi_prime=pp)[0]
    t4 = r.t("H4_gbdt")
    doc.p(f"*Prevalence mis-specification (a).* The pre-registered prediction H4, that PB-DKW coverage would fall when the true prevalence of the pool exceeds π~max~ = {cfg['pi_max']:.2f}, was **not supported**: coverage was {f(t4['cov_06'],2)} at π′ = 6 % and {f(t4['cov_25'],2)} at π′ = 25 % "
          f"(Wilcoxon p = {r.p(t4['p'])}, Holm-adjusted p = {r.p(t4['p_holm'])}; Fig. {fig['rob']}a, Table {tab['t6']}). The identity explains why: a higher prevalence of septic stays raises the pool's alert incidence, which pushes τ upwards, so mean FAI fell from {f(pv('PB-DKW',0.06,'mean_fai'))} (π′ = 6 %) to {f(pv('PB-DKW',0.25,'mean_fai'))} (π′ = 25 %), "
          f"and the general bound α(1 − π~max~)/(1 − π′) held in all cells. The bound is sufficient, not necessary; a violation requires septic stays that rarely alert, which we demonstrated only on synthetic data (unit test). "
          f"UQ, by contrast, was prevalence-sensitive: its mean FAI was {f(pv('UQ',0.03,'mean_fai'))} at π′ = 3 % and {f(pv('UQ',0.25,'mean_fai'))} at π′ = 25 %, with coverage {f(pv('UQ',0.03,'coverage'),2)} and {f(pv('UQ',0.25,'coverage'),2)}.")
    rb = lambda perturb, meth: r.rob[(r.rob.model == "gbdt") & (r.rob.kind == "cross") & (r.rob.perturb == perturb) & (r.rob.method == meth)].fai_mean.iloc[0]
    doc.p(f"*Measurement-intensity and sensor-noise shift (b, c).* With the target-hospital laboratory observations thinned to 25 % (LightGBM, five seeds), SRC's FAI changed from {f(rb('none','SRC'))} to {f(rb('thin=0.25','SRC'))}, and with Gaussian noise of 0.5 SD on the vital signs to {f(rb('noise=0.5','SRC'))}; "
          f"the direction of the change was not predictable, while UQ stayed at {f(rb('thin=0.25','UQ'))}/{f(rb('noise=0.5','UQ'))} and PB-DKW at {f(rb('thin=0.25','PB-DKW'))}/{f(rb('noise=0.5','PB-DKW'))}, below α throughout (Fig. {fig['rob']}b,c). "
          "This is consistent with the label-free rules being re-estimated from the target's own scores, which the source-calibrated threshold cannot do; we did not test this explanation directly.")
    sgv = lambda pert, meth, col="fai": r.sg[(r.sg.model == "gbdt") & (r.sg.perturb == pert) & (r.sg.method == meth)][col + "_mean"].iloc[0]
    doc.p(f"*ICU-type shift (d).* Calibrating on SICU patients and deploying on MICU patients (LightGBM within hospital) gave SRC FAI {f(sgv('SICU->MICU','SRC'))}. PB-DKW with a silent pool from the deployment unit gave {f(sgv('SICU->MICU','PB-DKW(deploy-unit pool)'))}, whereas using a pool from the calibration unit — a violation of the exchangeability that the guarantee requires — gave {f(sgv('SICU->MICU','PB-DKW(cal-unit pool)'))} (above α), "
          f"and labeled local calibration on the wrong unit (LOCAL-CP) gave {f(sgv('SICU->MICU','LOCAL-CP(cal-unit pool)'))} (Fig. {fig['sub']}). In the MICU→SICU direction all rules stayed below α (SRC {f(sgv('MICU->SICU','SRC'))}). "
          "The silent pool must come from the population in which the model will be deployed.")
    place("rob","t6","sub")
    # ------------------------------------------------------------------ RQ5
    doc.h("RQ5: model dependence and feature set", 2)
    ph = lambda mo, meth, col="fai": r.m(mo, "cross", meth, col, fs="physio")[0]
    doc.p(f"The qualitative picture was the same for logistic regression and the GRU (Tables S1–S3 in Additional file 2): SRC FAI under cross-hospital deployment was {r.ms('lr','cross','SRC','fai')} and {r.ms('gru','cross','SRC','fai')}, UQ {f(r.m('lr','cross','UQ','fai')[0])} and {f(r.m('gru','cross','UQ','fai')[0])}, and PB-DKW had coverage {f(r.c('lr','cross','PB-DKW',0,pi_max=cfg['pi_max'],delta=cfg['delta'])[0],2)} and {f(r.c('gru','cross','PB-DKW',0,pi_max=cfg['pi_max'],delta=cfg['delta'])[0],2)} with whole-pool sensitivity "
          f"{f(r.m('lr','cross','PB-DKW','sens')[0])} and {f(r.m('gru','cross','PB-DKW','sens')[0])} (oracle {f(r.m('lr','cross','ORACLE','sens')[0])} and {f(r.m('gru','cross','ORACLE','sens')[0])}). The SIRS rule had very low sensitivity ({f(r.m('sirs','cross','SRC','sens')[0])}) and no transport gap in the score itself. "
          f"Dropping the measurement-process features (feature set *physio*, five seeds) reduced the cross-hospital SRC deviation for LightGBM (FAI {f(ph('gbdt','SRC'))} vs {f(r.m5('gbdt','cross','SRC','fai', cfg['physio_seeds']))} with the full set on the same five seeds) and lowered discrimination "
          f"(AUROC {f(r.mm[(r.mm.featureset=='physio')&(r.mm.model=='gbdt')&(r.mm.source=='A')&(r.mm.target=='B')].auroc_mean.iloc[0])} A→B), but did not remove the gap (the FAI deviation remained for all three models; UQ {f(ph('gbdt','UQ'))}, PB-DKW {f(ph('gbdt','PB-DKW'))}).")
    # ------------------------------------------------------------------ efficiency + error analysis
    doc.h("Computational cost and error analysis", 2)
    ef = r.eff[r.eff.featureset == "full"].set_index("model")
    cal = r.raw[(r.raw.exp == "E1") & r.raw.calib_ms.notna()].groupby("method").calib_ms.median()
    doc.p(f"On four CPU cores, training took {f(ef.loc['gbdt','train_s_mean'],1)} s (LightGBM), {f(ef.loc['lr','train_s_mean'],1)} s (logistic regression) and {f(ef.loc['gru','train_s_mean'],1)} s (GRU) per source hospital and seed, and scoring took {f(1000*ef.loc['gbdt','infer_s_per_1k'],2)}–{f(1000*ef.loc['gru','infer_s_per_1k'],2)} ms per 1,000 patient-hours (Table {tab['t8']}, Fig. {fig['eff']}). "
          f"Choosing a threshold from the silent pool took a median of {f(cal['PB-DKW'],3)} ms (PB-DKW) and {f(cal['UQ'],3)} ms (UQ); matching the cooldown-policy rate (UQ-rate) was the only rule that needed a numerical search ({f(cal['UQ-rate'],0)} ms).")
    es = r.err[(r.err.model == "gbdt") & (r.err.kind == "cross") & (r.err.stratum == "length_tertile")]
    ev = lambda meth, lv: es[(es.method == meth) & (es.level == lv)].fai.iloc[0]
    cf = r.M["confusion_counts"]; cfg_ = {x["method"]: x for x in cf if x["model"] == "gbdt" and x["kind"] == "cross"}
    doc.p(f"False alerts under the first-alert policy concentrated in long stays (Fig. {fig['err']}): at the oracle threshold, FAI was {f(ev('ORACLE',0))} for the shortest tertile of stays and {f(ev('ORACLE',2))} for the longest; with PB-DKW the corresponding values were {f(ev('PB-DKW',0))} and {f(ev('PB-DKW',2))}, "
          "because the maximum score over a longer stay is larger. This follows from the definition of patient-level incidence and is an argument for reporting FAI together with stay length. "
          f"Aggregated over ten seeds and both transport directions (Table {tab['t9']}), SRC alerted {int(cfg_['SRC']['fp']):,} non-septic stays against {int(cfg_['ORACLE']['fp']):,} for the oracle and {int(cfg_['PB-DKW']['fp']):,} for PB-DKW, "
          f"which alerted {int(cfg_['PB-DKW']['tp']):,} septic stays (oracle {int(cfg_['ORACLE']['tp']):,}) at any time before or after onset (these counts use any alert during the stay, not the timely window).")
    place("eff", "t8", "err", "t9")
