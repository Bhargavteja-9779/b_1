"""Citation audit. For every reference actually cited in the manuscript (keys in the order of first citation) re-query the DOI registry
(Crossref; DataCite for arXiv DOIs; OpenAlex title search when no DOI exists) and compare title, first author and year with the reference list
as printed. Writes ../supplementary/reference_audit.csv and ../supplementary/citation_context.csv (each citing passage next to the abstract-level
fact it relies on). Live network access is required; failures are recorded as UNVERIFIED, never as OK."""
import difflib, glob, json, os, re, sys, time, urllib.parse, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "..", "supplementary"); os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "reference-audit/1.0"}


def get(url, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r: return json.loads(r.read())
        except Exception as e:
            err = str(e); time.sleep(3 * (k + 1))
    return {"_error": err}


def _c(s): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def norm(s): return re.sub(r"[^a-z0-9 ]", "", (s or "").lower().replace("–", " ").replace("-", " "))


def sim(a, b): return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def lookup(doi, title):
    if doi.startswith("10.48550/"):                                   # arXiv DOIs are registered with DataCite
        j = get("https://api.datacite.org/dois/" + urllib.parse.quote(doi))
        if "_error" in j: return None, j["_error"]
        a = j["data"]["attributes"]; cr = (a.get("creators") or [{}])[0]
        return dict(title=(a.get("titles") or [{}])[0].get("title"), year=a.get("publicationYear"), first_author=(cr.get("familyName") or cr.get("name")), registry="DataCite"), None
    j = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
    if "_error" in j: return None, j["_error"]
    m = j["message"]; aus = m.get("author") or [{}]; au = next((a for a in aus if a.get("given")), aus[0])   # skip collaborative-group names listed first
    y = ((m.get("issued") or m.get("published") or {}).get("date-parts") or [[None]])[0][0]
    return dict(title=(m.get("title") or [""])[0], year=y, first_author=au.get("family") or au.get("name"), registry="Crossref"), None


def main():
    from build_manuscript import ref_text
    keys = json.load(open("out/cite_order.json"))
    refs = ref_text(); ver = json.load(open("literature_verify.json")); mx = pd.read_csv("literature_matrix.csv").set_index("key")
    rows = []
    for i, k in enumerate(keys, 1):
        doi = (ver[k].get("doi") or "").replace("https://doi.org/", ""); row = mx.loc[k]; printed = refs[k]
        if doi:
            rec, err = lookup(doi, row.title)
        else:                                                         # no DOI: confirm the record exists in OpenAlex by title
            j = get("https://api.openalex.org/works?" + urllib.parse.urlencode({"search": row.title, "per-page": 3, "select": "title,publication_year,authorships"}))
            rec, err = None, j.get("_error")
            if not err and j["results"]:
                w = j["results"][0]; rec = dict(title=w["title"], year=w["publication_year"], first_author=(w["authorships"][0]["author"]["display_name"].split()[-1] if w["authorships"] else None), registry="OpenAlex (no DOI)")
        if rec is None:
            rows.append(dict(n=i, key=k, doi=doi, registry="", status="UNVERIFIED", note=f"lookup failed: {err}", printed=printed)); continue
        t = sim(_c(rec["title"]), row.title); fa_ok = (norm(rec["first_author"]).split()[-1:] == norm(printed.split(" ")[0]).split()[-1:] or norm(rec["first_author"]).split()[-1:] == norm(printed.split(" ")[0]).split()[-1:] or any(norm(rec["first_author"]).split()[-1:] == norm(a.split(" ")[0]).split()[-1:] for a in printed.split(". ")[0].replace(";", ",").split(", "))) if rec["first_author"] else False
        y_ok = str(rec["year"]) in printed or abs(int(rec["year"] or 0) - int(row.year_openalex)) <= 1
        ok = t >= 0.9 and fa_ok and y_ok
        rows.append(dict(n=i, key=k, doi=doi, registry=rec["registry"], registry_title=rec["title"], registry_year=rec["year"], registry_first_author=rec["first_author"],
                         title_similarity=round(t, 3), first_author_match=fa_ok, year_match=y_ok, status="OK" if ok else "CHECK", note="", printed=printed))
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/reference_audit.csv", index=False)
    print(df[["n", "key", "registry", "title_similarity", "first_author_match", "year_match", "status"]].to_string(index=False)); print(df.status.value_counts().to_string())
    # citing context
    ctx = []
    for f in sorted(glob.glob("sec_*.py")):
        t = open(f).read()
        for m in re.finditer(r"\[(@[^\]]+)\]", t):
            ks = [x.strip().lstrip("@") for x in m.group(1).split(";")]
            s0 = max(t.rfind(". ", 0, m.start()), t.rfind("\n", 0, m.start())) + 1; s1 = t.find(". ", m.end()); s1 = s1 if s1 > 0 else m.end() + 80
            sent = re.sub(r"\s+", " ", t[s0:s1 + 1]).replace('"', "").strip()
            for k in ks:
                if k in mx.index: ctx.append(dict(file=f, key=k, passage=sent[:420], fact_from_abstract=mx.loc[k].fact_from_abstract, relation_to_this_work=mx.loc[k].relation_to_this_work))
    pd.DataFrame(ctx).to_csv(f"{OUT}/citation_context.csv", index=False); print(len(ctx), "citation contexts written")
    return 0 if (df.status == "OK").all() else 1


if __name__ == "__main__":
    sys.exit(main())
