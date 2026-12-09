#!/usr/bin/env python3
"""Measure submission-to-acceptance times for candidate journals from PubMed History dates.

Primary-source measurement: PubMed records carry the publisher-deposited 'received' and
'accepted' dates. For each journal we draw a seeded random sample of recent research
articles (publication date window below) and compute accepted - received in days.
Journals/records lacking either date are counted but excluded from the statistics.
"""
import json, random, re, sys, time, csv, statistics as st
import urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from datetime import date

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
WINDOW = ("2025/07/01", "2026/11/30")   # publication-date window (PubMed [dp])
SAMPLE = 300
SEED = 20261209

def get(url, params):
    q = urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url + "?" + q, headers={"User-Agent": "journal-timeline-audit/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            time.sleep(2 + 2 * attempt)
    raise RuntimeError("failed " + url)

def pmids_for(ta):
    term = (f'"{ta}"[Journal] AND ("{WINDOW[0]}"[dp] : "{WINDOW[1]}"[dp]) AND journal article[pt] '
            'NOT (editorial[pt] OR comment[pt] OR letter[pt] OR "published erratum"[pt] OR "retraction of publication"[pt] OR review[pt])')
    j = json.loads(get(EU + "esearch.fcgi", dict(db="pubmed", term=term, retmax=10000, retmode="json")))
    return j["esearchresult"]["idlist"], int(j["esearchresult"]["count"])

def parse_dates(xml):
    out = []
    root = ET.fromstring(xml)
    for art in root.findall(".//PubmedArticle"):
        pmid = art.findtext(".//PMID")
        rec = acc = None
        for d in art.findall(".//PubmedData/History/PubMedPubDate"):
            s = d.get("PubStatus")
            try:
                dt = date(int(d.findtext("Year")), int(d.findtext("Month")), int(d.findtext("Day")))
            except Exception:
                continue
            if s == "received": rec = dt
            if s == "accepted": acc = dt
        out.append((pmid, rec, acc))
    return out

def main(journals):
    rows, summary = [], []
    rng = random.Random(SEED)
    for label, ta in journals:
        ids, count = pmids_for(ta)
        time.sleep(0.4)
        rng.shuffle(ids)
        samp = ids[:SAMPLE]
        recs = []
        for i in range(0, len(samp), 100):
            xml = get(EU + "efetch.fcgi", dict(db="pubmed", id=",".join(samp[i:i+100]), retmode="xml"))
            recs += parse_dates(xml)
            time.sleep(0.4)
        days = [(a - r).days for _, r, a in recs if r and a and (a - r).days >= 0]
        for pmid, r, a in recs:
            rows.append(dict(journal=label, pubmed_ta=ta, pmid=pmid, received=r, accepted=a,
                             days=(a - r).days if r and a else ""))
        if days:
            days_s = sorted(days)
            q = lambda p: days_s[min(len(days_s) - 1, int(p * len(days_s)))]
            s = dict(journal=label, pubmed_ta=ta, n_articles_window=count, n_sampled=len(samp), n_with_dates=len(days),
                     median=st.median(days), q1=q(0.25), q3=q(0.75), p90=q(0.90),
                     share_le72=round(sum(d <= 72 for d in days) / len(days), 3))
        else:
            s = dict(journal=label, pubmed_ta=ta, n_articles_window=count, n_sampled=len(samp), n_with_dates=0,
                     median="", q1="", q3="", p90="", share_le72="")
        summary.append(s)
        print(s, flush=True)
    with open("timeline_samples.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with open("timeline_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys())); w.writeheader(); w.writerows(summary)

if __name__ == "__main__":
    J = [l.strip().split("|") for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
    main(J)
