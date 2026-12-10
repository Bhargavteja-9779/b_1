#!/usr/bin/env python3
"""Append additional references found during the review rounds to the frozen literature files (raw OpenAlex record, Crossref verification, matrix row).
Usage: python3 tools/lit_add.py  (edit NEW below). Facts are restricted to the retrieved abstract."""
import csv, json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oa_search import inv
MS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "manuscript")
SEL = "id,doi,title,publication_year,publication_date,primary_location,cited_by_count,abstract_inverted_index,type,authorships,biblio"
NEW = {
 "pac_labelshift2024": ("10.48550/arxiv.2310.12964", "method: label shift",
    "Prediction sets with PAC guarantees under label shift: estimates target class probabilities and the confusion matrix from unlabeled target data and propagates their uncertainty into confidence intervals for importance weights; evaluated on image, tabular and text data.",
    "Closest label-shift relative with finite-sample guarantees from unlabeled target data; guarantees concern prediction sets, not an alert threshold or false-alert incidence."),
 "epr2026": ("10.1007/s41060-026-01359-4", "method: prevalence",
    "Exact prevalence regions: finite-sample valid confidence regions for class prevalence of an unlabeled batch under prior probability shift, obtained by inverting exact Monte Carlo tests against held-out class-conditional calibration pools.",
    "A way to replace the fixed prevalence bound pi_max by an interval with finite-sample validity; not applied here (future work)."),
}
def get(url):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-add/1.0"}), timeout=60) as r: return json.loads(r.read())
        except Exception: time.sleep(3 * (k + 1))
    return None
raw = json.load(open(f"{MS}/literature_raw.json")); ver = json.load(open(f"{MS}/literature_verify.json")); rows = list(csv.DictReader(open(f"{MS}/literature_matrix.csv"))); fields = list(rows[0].keys())
for key, (doi, cat, fact, rel) in NEW.items():
    w = get("https://api.openalex.org/works/" + urllib.parse.quote("https://doi.org/" + doi, safe=":/") + "?select=" + SEL); assert w and w.get("id"), key
    loc = (w.get("primary_location") or {}).get("source") or {}; au = [a["author"]["display_name"] for a in w.get("authorships", [])]
    raw[key] = dict(resolved=True, openalex_id=w["id"], doi=w.get("doi"), title=w["title"], year=w["publication_year"], venue=loc.get("display_name"), type=w.get("type"), cited_by=w["cited_by_count"], authors=au, abstract=inv(w.get("abstract_inverted_index")))
    v = dict(doi=doi, biblio={k: (w.get("biblio") or {}).get(k) for k in ("volume", "issue", "first_page", "last_page")}, pubdate=w.get("publication_date"))
    c = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
    if c and "message" in c:
        m = c["message"]; y = ((m.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        v["crossref"] = dict(title=(m.get("title") or [""])[0], container=((m.get("container-title") or [""])[0]), year=y, volume=m.get("volume"), issue=m.get("issue"), page=m.get("page"),
                             authors=[[a.get("family") or a.get("name"), a.get("given")] for a in (m.get("author") or [])[:6]], n_authors=len(m.get("author") or []))
    ver[key] = v
    rows = [r for r in rows if r["key"] != key]
    rows.append({"key": key, "first_author": au[0] if au else "", "year_openalex": w["publication_year"], "title": w["title"], "venue": loc.get("display_name"), "doi": w.get("doi"), "openalex_id": w["id"],
                 "cited_by_openalex_2026-12-09": w["cited_by_count"], "category": cat, "abstract_retrieved": bool(raw[key]["abstract"]), "fact_from_abstract": fact, "relation_to_this_work": rel})
    print(key, "OK", w["title"][:70], "| crossref", "crossref" in v)
json.dump(raw, open(f"{MS}/literature_raw.json", "w"), indent=1); json.dump(ver, open(f"{MS}/literature_verify.json", "w"), indent=1)
with open(f"{MS}/literature_matrix.csv", "w", newline="") as f:
    w_ = csv.DictWriter(f, fieldnames=fields); w_.writeheader(); [w_.writerow({k: r.get(k, "") for k in fields}) for r in rows]
