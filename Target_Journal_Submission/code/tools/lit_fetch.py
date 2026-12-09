#!/usr/bin/env python3
"""Freeze OpenAlex metadata (authors, venue, DOI, abstract) for a curated DOI list into manuscript/literature_raw.json.
Records that cannot be resolved are written with resolved=false and are NOT cited in the manuscript."""
import json, sys, time, urllib.request, urllib.parse
sys.path.insert(0, "tools")
from oa_search import inv

DOIS = {
 "reyna2020": "10.1097/ccm.0000000000004145", "reyna2019cinc": "10.22489/cinc.2019.412", "singer2016": "10.1001/jama.2016.0287",
 "wong2021": "10.1001/jamainternmed.2021.2626", "moor2023": "10.1016/j.eclinm.2023.102124", "burger2024": "10.1097/ccm.0000000000006359",
 "shashikumar2021": "10.1038/s41746-021-00504-6", "npjdm2026_shift": "10.1038/s41746-026-02364-4",
 "medrxiv2026_obsproc": "10.64898/2026.04.05.26350209", "medrxiv2026_retrain": "10.64898/2026.08.18.26360666",
 "frontmed2026_alertburden": "10.3389/fmed.2026.1993720", "applsci2026_fixedalert": "10.3390/app16062735",
 "npjdm2025_srpm_review": "10.1038/s41746-025-01587-1", "naturehealth2026_silent": "10.1038/s44360-025-00048-z",
 "npjdm2025_sepsiswatch": "10.1038/s41746-025-01664-5", "jamano2026_esmv2": "10.1001/jamanetworkopen.2026.0181",
 "ejcm2026_alerts": "10.24018/clinicmed.2026.7.5.70709", "lipton2018": "10.48550/arxiv.1802.03916",
 "tibshirani2019": "10.48550/arxiv.1904.06019", "bates2021": "10.1145/3478535", "shimodaira2000": "10.1016/s0378-3758(00)00115-4",
 "watch2025": "10.48550/arxiv.2505.04608", "massart1990": "10.1214/aop/1176990746", "clopper1934": "10.1093/biomet/26.4.404",
 "tripodai2024": "10.1136/bmj-2023-078378", "uai2025_labelfree_sets": "10.48550/arxiv.2406.01416",
 "cho2014": "10.48550/arxiv.1406.1078", "saerens2002": "10.1162/089976602753284446", "ancker2017": "10.1186/s12911-017-0430-8",
 "ke2017_lgbm": None,
}
TITLE_Q = {"ke2017_lgbm": "LightGBM: A Highly Efficient Gradient Boosting Decision Tree"}
SEL = "id,doi,title,publication_year,primary_location,cited_by_count,abstract_inverted_index,type,authorships"

def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-fetch/1.0"}), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            time.sleep(2 + 2 * k)
    return None

def pack(w):
    loc = (w.get("primary_location") or {}).get("source") or {}
    au = [a["author"]["display_name"] for a in w.get("authorships", [])]
    return dict(resolved=True, openalex_id=w["id"], doi=w.get("doi"), title=w["title"], year=w["publication_year"], venue=loc.get("display_name"),
                type=w.get("type"), cited_by=w["cited_by_count"], authors=au, abstract=inv(w.get("abstract_inverted_index")))

out = {}
for key, doi in DOIS.items():
    if doi:
        w = get("https://api.openalex.org/works/" + urllib.parse.quote("https://doi.org/" + doi, safe=":/") + "?select=" + SEL)
    else:
        r = get("https://api.openalex.org/works?" + urllib.parse.urlencode({"search": TITLE_Q[key], "per-page": 3, "select": SEL}))
        w = r["results"][0] if r and r.get("results") else None
    out[key] = pack(w) if w and w.get("id") else dict(resolved=False, requested_doi=doi)
    print(key, "OK" if out[key]["resolved"] else "UNRESOLVED", (out[key].get("title") or "")[:80], "|", (out[key].get("authors") or [""])[:2], "| abs", len(out[key].get("abstract") or ""))
json.dump(out, open("../manuscript/literature_raw.json", "w"), indent=1)
