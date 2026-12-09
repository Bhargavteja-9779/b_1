#!/usr/bin/env python3
"""Tiny OpenAlex search helper used for literature discovery (records are verifiable via DOI)."""
import sys, json, urllib.request, urllib.parse, time

def inv(abs_idx):
    if not abs_idx: return ""
    pos = {}
    for w, ps in abs_idx.items():
        for p in ps: pos[p] = w
    return " ".join(pos[i] for i in sorted(pos))

def search(q, n=12, frm="2015-01-01", sort="relevance_score:desc", show_abs=0):
    params = {"search": q, "per-page": n, "filter": f"from_publication_date:{frm}", "sort": sort,
              "select": "id,doi,title,publication_year,primary_location,cited_by_count,abstract_inverted_index,type"}
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-search/1.0"}), timeout=60) as r:
                res = json.loads(r.read())["results"]; break
        except Exception as e:
            time.sleep(2 + k * 2); res = []
    out = []
    for w in res:
        loc = (w.get("primary_location") or {}).get("source") or {}
        out.append(dict(year=w["publication_year"], venue=loc.get("display_name"), cites=w["cited_by_count"],
                        title=w["title"], doi=w.get("doi"), abstract=inv(w.get("abstract_inverted_index"))[:show_abs]))
    return out

if __name__ == "__main__":
    q = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    frm = sys.argv[3] if len(sys.argv) > 3 else "2015-01-01"; ab = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    for r in search(q, n, frm, show_abs=ab):
        print(f"{r['year']} | {str(r['venue'])[:38]:38s} | c={r['cites']:4d} | {r['title'][:130]} | {r['doi']}")
        if ab: print("     ", r["abstract"])
