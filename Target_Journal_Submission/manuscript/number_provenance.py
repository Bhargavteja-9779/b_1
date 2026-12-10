"""Number-provenance scan: every numeral in the manuscript text (Abstract to Conclusions, incl. captions) must be found in a
machine-generated result file or the configuration, either verbatim or as a rounded value (also x100 for percentages).
Unmatched numerals are listed with context for manual classification. Writes supplementary/number_provenance.csv.
"""
import glob, json, os, re, sys
import numpy as np, pandas as pd
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
RES = "../code/results"; OUT = "../supplementary/number_provenance.csv"

d = Document("out/manuscript.docx")
paras = [p for p in d.paragraphs]
start = next(i for i, p in enumerate(paras) if p.style.name.startswith("Heading 1") and p.text.strip() == "Abstract")
end = next(i for i, p in enumerate(paras) if p.style.name.startswith("Heading 1") and p.text.strip() == "References")
text = "\n".join(p.text for p in paras[start:end])
body = text[:text.index("\nDeclarations")] if "\nDeclarations" in text else text
# remove citation markers, figure/table numbers, hypothesis ids and subscripts that are labels, and the DOI
clean = re.sub(r"\[[\d,\s–\-]+\]", " ", body)
clean = re.sub(r"\b(Fig\.|Figs\.|Table|Tables|Additional file|file|RQ|H|E|D|P|S)\s?\d+[a-z]?(\s?[–,-]\s?\d+)*", " ", clean)
clean = re.sub(r"10\.13026/[\w-]+", " ", clean)
nums = re.findall(r"(?<![A-Za-z\d.\-])\d[\d,]*(?:\.\d+)?", clean)

rounded = {k: set() for k in range(0, 5)}; verbatim = set()
files = glob.glob(f"{RES}/*.csv") + glob.glob(f"{RES}/tables/*.csv") + glob.glob(f"{RES}/*.json") + ["../code/config/default.yaml"]
for f in files:
    if f.endswith(".csv"):
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        for c in df.columns:
            col = df[c].values
            v = pd.to_numeric(pd.Series(col), errors="coerce").dropna().values.astype(float)
            for k in rounded:
                rounded[k].update(np.round(v, k).tolist()); rounded[k].update(np.round(100 * v, k).tolist())
            verbatim.update(x.strip() for x in col[:200000] if len(x) < 40)
    else:
        s = open(f).read(); verbatim.update(re.findall(r"\d[\d.]*", s))
        for m in re.findall(r"-?\d+\.?\d*(?:[eE]-?\d+)?", s):
            try: v = float(m)
            except ValueError: continue
            for k in rounded: rounded[k].add(round(v, k)); rounded[k].add(round(100 * v, k))
# integers like 40,336 or 116 may be sums of file counts: allow a few derived totals explicitly
rows = []
for n in nums:
    raw = n.replace(",", "")
    try: v = float(raw)
    except ValueError: continue
    dec = len(raw.split(".")[1]) if "." in raw else 0
    ok = raw in verbatim or (dec <= 4 and (round(v, dec) in rounded[dec] or round(v, dec) in rounded.get(0, set()) and dec == 0))
    if not ok and dec == 0:
        ok = float(int(v)) in rounded[0]
    if not ok:
        i = clean.find(n); ctx = clean[max(0, i - 60):i + len(n) + 40].replace("\n", " ")
        rows.append((n, ctx))
df = pd.DataFrame(rows, columns=["numeral", "context"])
os.makedirs(os.path.dirname(OUT), exist_ok=True); df.to_csv(OUT, index=False)
print(f"numerals scanned: {len(nums)}; matched in result files/config: {len(nums) - len(df)}; unmatched: {len(df)}")
print(df.to_string(max_colwidth=110))
