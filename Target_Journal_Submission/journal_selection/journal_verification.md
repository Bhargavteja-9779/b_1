# Journal verification log (what was verified, how, and what was not)

| Item | Status | Method / source |
|---|---|---|
| Submission-to-acceptance (Critical Care) | **Verified (own measurement)** — median 67 d, IQR 53–85, n = 299 | PubMed E-utilities History dates; `measure_timelines.py`; raw rows `timeline_samples_all.csv` |
| Same for 84 other journals | Verified (own measurement) | same |
| Publisher-stated review/decision timelines | **Not verified** | springer.com/biomedcentral.com/sciencedirect.com/academic.oup.com return a JavaScript or Cloudflare bot challenge to automated clients; no bypass attempted |
| Acceptance rate | **Not verified; no value quoted** | no reliable primary source found |
| JIF of Critical Care | Partially verified | Springer journal page snippet: 2024 JIF 9.3, 5-yr 10.4; aggregators 11.4 (2025) and 7.6 conflict |
| JCR quartile of Critical Care | Corroborated (Q1) by journalmetrics.org and consistently across search results; **not read from JCR** | web search |
| JCR category | Not independently verified | — |
| Frontiers journals' JIF/quartile | **Verified from publisher page** (Frontiers' impact page for JCR 2025, retrieved 2026-12-09, saved) | `frontiers_impact_page_2026-12-09.html` |
| Legitimacy of publisher | BMC/Springer Nature: established, COPE member, DOAJ-listed; Frontiers: established publisher, listed WoS/Scopus/PMC (not MDPI) | publisher pages; DOAJ |
| Scope fit | Verified from recent publications | PubMed query on Crit Care 2024–2026 (89 ML/prediction/AI-related items) |
| APC | Not exactly verified | DOAJ US$3,890 / Paperpal US$3,790 / journalmetrics US$2,931 conflict |
| Author guidelines (limits, TRIPOD requirement) | **Not verified** | official page not fetchable; manuscript follows generic BMC structure and TRIPOD+AI; flagged for manual re-check |
| Publication-integrity concerns | None found in the searches performed (no systematic retraction audit done) | — |

Method notes for the timeline measurement: sampling window by PubMed publication date 2025-07-01…2026-11-30; research articles only (editorials, letters, comments, errata, retractions and reviews excluded by PubMed publication type); random sample (seed 20261209) of up to 300; days = accepted − received. Limitations: survivorship; deposit practice differs by publisher; the `received` date can be a revised-submission date for some journals; the number is a *typical* value, not a guarantee.
