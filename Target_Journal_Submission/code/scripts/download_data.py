#!/usr/bin/env python3
"""Download PhysioNet/CinC Challenge 2019 training sets A and B (open access, CC BY 4.0).

Source: https://physionet.org/content/challenge-2019/1.0.0/  (DOI 10.13026/v64v-d857)
Files are fetched from the public PhysioNet open-data S3 bucket that physionet.org redirects to.
Usage: python scripts/download_data.py [--out data/raw/physionet2019] [--workers 16]
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, sys, time
import urllib.parse, urllib.request

BUCKET = "https://physionet-open.s3.amazonaws.com/"
PREFIX = "challenge-2019/1.0.0/training/"

def list_keys(prefix):
    keys, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix}
        if token: q["continuation-token"] = token
        with urllib.request.urlopen(BUCKET + "?" + urllib.parse.urlencode(q), timeout=60) as r:
            t = r.read().decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", t)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", t)
        token = m.group(1) if m else None
        if not token: return keys

def fetch(key, out):
    dst = os.path.join(out, key[len(PREFIX):])
    if os.path.exists(dst) and os.path.getsize(dst) > 0: return dst, False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for k in range(6):
        try:
            with urllib.request.urlopen(BUCKET + urllib.parse.quote(key), timeout=60) as r:
                data = r.read()
            with open(dst + ".tmp", "wb") as f: f.write(data)
            os.replace(dst + ".tmp", dst); return dst, True
        except Exception:
            time.sleep(1 + 2 * k)
    raise RuntimeError("failed " + key)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="data/raw/physionet2019"); ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    keys = [k for k in list_keys(PREFIX) if k.endswith(".psv")]
    print(f"{len(keys)} files listed", flush=True)
    n = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for dst, new in ex.map(lambda k: fetch(k, a.out), keys):
            n += 1
            if n % 2000 == 0: print(n, flush=True)
    # manifest with per-file sha256 for provenance
    man = {}
    for k in keys:
        p = os.path.join(a.out, k[len(PREFIX):]); man[k[len(PREFIX):]] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    json.dump(man, open(os.path.join(a.out, "MANIFEST_sha256.json"), "w"), indent=0)
    print("done", len(man))
