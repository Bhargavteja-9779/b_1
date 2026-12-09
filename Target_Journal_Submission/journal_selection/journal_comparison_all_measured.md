# Journal comparison (measured submission-to-acceptance, PubMed History dates)

All medians below were **computed by us** from PubMed `PubMedPubDate` *received* and *accepted* dates of a seeded random sample (max 300) of research articles published 2025-07-01 to 2026-11-30 (script `measure_timelines.py`, raw rows in `timeline_samples_all.csv`). This is *submission-to-acceptance* (includes author revision time), not first-decision time.
Caveats: PubMed-indexed journals only (IEEE, most Elsevier CS/engineering journals and many T&F/Wiley journals do not deposit these dates); survivorship (only accepted+published papers); the *received* date may be the original or a re-submission date for some publishers; sample medians have sampling error (see IQR).

JIF / JCR quartile are available from the publisher only for Frontiers journals (Frontiers' own impact page, JCR 2025 release, saved as `frontiers_impact_page_2026-12-09.html`, parsed in `frontiers_impact_table_parsed.csv`); for other journals see `journal_verification.md` (aggregator-level evidence, not JCR itself). 'n/c' = not collected.

| Journal | n with dates | Median days | IQR | P90 | Share ≤ 72 d | Frontiers-reported JIF | JIF quartile | Meets ≤72-day median? |
|---|---|---|---|---|---|---|---|---|
| Frontiers in Synaptic Neuroscience | 22 | 58.0 | 40–95 | 126 | 0.545 | 6.9 | Q1 | **yes** |
| Frontiers in Microbiology | 300 | 61.0 | 43–91 | 119 | 0.633 | 5.8 | Q1 | **yes** |
| Frontiers in Molecular Biosciences | 300 | 61.5 | 41–97 | 133 | 0.61 | 4.4 | Q2 | **yes** |
| Frontiers in Plant Science | 300 | 62.0 | 41–89 | 112 | 0.637 | 5.9 | Q1 | **yes** |
| Cardiovascular Diabetology (BMC) | 300 | 63.0 | 48–86 | 127 | 0.617 | n/c | n/c | **yes** |
| Frontiers in Cell and Developmental Biology | 300 | 65.5 | 47–93 | 144 | 0.58 | 5.3 | Q1 | **yes** |
| Frontiers in Veterinary Science | 300 | 66.0 | 48–93 | 133 | 0.597 | 3.1 | Q1 | **yes** |
| Critical Care (BMC) | 299 | 67 | 53–85 | 111 | 0.619 | n/c | n/c | **yes** |
| Frontiers in Physiology | 300 | 67.5 | 44–97 | 132 | 0.543 | 4.3 | Q1 | **yes** |
| Frontiers in Bioinformatics | 300 | 69.0 | 49–103 | 141 | 0.533 | 3.6 | Q1 | **yes** |
| Frontiers in Neuroscience | 300 | 70.0 | 48–103 | 146 | 0.533 | 4.0 | Q2 | **yes** |
| Frontiers in Endocrinology | 300 | 70.0 | 44–101 | 155 | 0.533 | 5.7 | Q1 | **yes** |
| Frontiers in Public Health | 300 | 71.0 | 48–104 | 142 | 0.51 | 4.1 | Q1 | **yes** |
| Frontiers in Nutrition | 300 | 71.0 | 50–106 | 147 | 0.513 | 5.5 | Q1 | **yes** |
| Frontiers in Neurorobotics | 104 | 72.5 | 44–101 | 129 | 0.5 | 3.5 | Q2 | no |
| Frontiers in Bioengineering and Biotechnology | 300 | 73.0 | 52–106 | 152 | 0.497 | 5.8 | Q1 | no |
| Frontiers in Toxicology | 259 | 73 | 48–101 | 132 | 0.498 | 5.1 | Q1 | no |
| Frontiers in Behavioral Neuroscience | 220 | 73.5 | 51–115 | 161 | 0.486 | 3.4 | Q1 | no |
| Frontiers in Pharmacology | 300 | 74.5 | 49–111 | 148 | 0.493 | 5.4 | Q1 | no |
| Frontiers in Genetics | 300 | 75.0 | 53–119 | 173 | 0.47 | 3.0 | Q2 | no |
| Frontiers in Radiology | 150 | 75.5 | 56–103 | 136 | 0.48 | 4.0 | Q1 | no |
| Frontiers in Robotics and AI | 300 | 75.5 | 54–105 | 158 | 0.47 | 3.7 | Q2 | no |
| Frontiers in Immunology | 300 | 76.0 | 52–115 | 166 | 0.453 | 7.0 | Q1 | no |
| Frontiers in Medicine | 300 | 76.0 | 52–105 | 154 | 0.48 | 3.6 | Q1 | no |
| Frontiers in Big Data | 140 | 76.0 | 52–115 | 164 | 0.471 | 3.8 | Q1 | no |
| Frontiers in Computational Neuroscience | 179 | 77 | 52–111 | 174 | 0.458 | 3.3 | Q1 | no |
| Journal of Intensive Care (BMC) | 100 | 77.0 | 56–107 | 138 | 0.43 | n/c | n/c | no |
| Frontiers in Cellular and Infection Microbiology | 300 | 77.5 | 50–112 | 157 | 0.457 | 5.5 | Q1 | no |
| Frontiers in Human Neuroscience | 300 | 79.0 | 58–113 | 158 | 0.453 | 3.6 | Q1 | no |
| Frontiers in Artificial Intelligence | 300 | 80.0 | 56–116 | 169 | 0.417 | 6.7 | Q1 | no |
| Frontiers in Aging Neuroscience | 300 | 82.5 | 57–120 | 168 | 0.417 | 5.2 | Q1 | no |
| Frontiers in Psychiatry | 300 | 83.0 | 56–130 | 182 | 0.397 | 3.8 | Q2 | no |
| Frontiers in Psychology | 300 | 83.0 | 55–126 | 179 | 0.427 | 3.8 | Q1 | no |
| Frontiers in Oncology | 300 | 84.0 | 53–129 | 178 | 0.41 | 3.4 | Q2 | no |
| Journal of Hematology and Oncology (BMC) | 53 | 87 | 59–107 | 143 | 0.415 | n/c | n/c | no |
| Frontiers in Neuroinformatics | 63 | 88 | 65–116 | 169 | 0.333 | 2.9 | Q2 | no |
| Frontiers in Digital Health | 300 | 88.0 | 56–131 | 174 | 0.407 | 5.2 | Q1 | no |
| Frontiers in Cardiovascular Medicine | 300 | 89.5 | 63–144 | 200 | 0.357 | 3.0 | Q2 | no |
| Computational and Structural Biotechnology Journal (Elsevier) | 298 | 90.0 | 66–117 | 142 | 0.352 | n/c | n/c | no |
| Frontiers in Neurology | 300 | 93.0 | 65–126 | 171 | 0.333 | 3.3 | Q2 | no |
| Journal of Neuroinflammation (BMC) | 297 | 106 | 73–145 | 193 | 0.249 | n/c | n/c | no |
| Intensive Care Medicine Experimental (Springer Nature) | 163 | 108 | 81–149 | 196 | 0.178 | n/c | n/c | no |
| Respiratory Research (BMC) | 300 | 109.0 | 83–156 | 214 | 0.167 | n/c | n/c | no |
| Science of the Total Environment (Elsevier) | 279 | 110 | 84–158 | 231 | 0.133 | n/c | n/c | no |
| Journal of Translational Medicine (BMC) | 300 | 113.0 | 78–158 | 212 | 0.217 | n/c | n/c | no |
| Environment International (Elsevier) | 300 | 113.0 | 93–149 | 196 | 0.1 | n/c | n/c | no |
| Annals of Intensive Care (Springer Nature) | 140 | 115.0 | 87–164 | 203 | 0.129 | n/c | n/c | no |
| Biomarker Research (BMC) | 81 | 115 | 76–152 | 210 | 0.21 | n/c | n/c | no |
| Alzheimers Research and Therapy (BMC) | 300 | 115.5 | 89–168 | 239 | 0.137 | n/c | n/c | no |
| European Heart Journal Digital Health (OUP) | 247 | 118 | 89–157 | 208 | 0.109 | n/c | n/c | no |
| JAMIA (OUP) | 293 | 123 | 88–166 | 220 | 0.15 | n/c | n/c | no |
| Briefings in Bioinformatics (OUP) | 299 | 125 | 89–161 | 218 | 0.154 | n/c | n/c | no |
| Bioinformatics Advances (OUP) | 293 | 126 | 95–160 | 200 | 0.14 | n/c | n/c | no |
| Molecular Cancer (BMC) | 170 | 127.0 | 90–168 | 222 | 0.135 | n/c | n/c | no |
| Scientific Reports (Springer Nature) | 297 | 128 | 79–187 | 292 | 0.205 | n/c | n/c | no |
| Journal of Cheminformatics (BMC) | 260 | 133.0 | 107–173 | 241 | 0.046 | n/c | n/c | no |
| BMC Bioinformatics (BMC) | 300 | 140.0 | 97–222 | 337 | 0.107 | n/c | n/c | no |
| Journal of Medical Internet Research (JMIR) | 299 | 142 | 98–203 | 272 | 0.161 | n/c | n/c | no |
| Journal of Biomedical Informatics (Elsevier) | 238 | 148.0 | 113–186 | 233 | 0.029 | n/c | n/c | no |
| JAMIA Open (OUP) | 295 | 150 | 84–239 | 322 | 0.18 | n/c | n/c | no |
| NAR Genomics and Bioinformatics (OUP) | 256 | 152.0 | 115–202 | 251 | 0.059 | n/c | n/c | no |
| Bioinformatics (OUP) | 265 | 156 | 111–209 | 261 | 0.068 | n/c | n/c | no |
| Computers in Biology and Medicine (Elsevier) | 295 | 158 | 93–239 | 333 | 0.146 | n/c | n/c | no |
| Journal of NeuroEngineering and Rehabilitation (BMC) | 300 | 163.0 | 111–240 | 352 | 0.063 | n/c | n/c | no |
| npj Digital Medicine (Springer Nature) | 300 | 164.0 | 116–234 | 313 | 0.073 | n/c | n/c | no |
| JMIR AI (JMIR) | 222 | 166.0 | 118–240 | 362 | 0.104 | n/c | n/c | no |
| Patterns (Cell Press) | 118 | 166.5 | 127–209 | 280 | 0.025 | n/c | n/c | no |
| Database (OUP) | 76 | 168.5 | 132–232 | 318 | 0.013 | n/c | n/c | no |
| BMC Medical Research Methodology (BMC) | 300 | 169.0 | 119–272 | 413 | 0.063 | n/c | n/c | no |
| BMC Medicine (BMC) | 299 | 172 | 135–216 | 290 | 0.017 | n/c | n/c | no |
| Scientific Data (Springer Nature) | 300 | 174.5 | 132–227 | 293 | 0.023 | n/c | n/c | no |
| Computer Methods and Programs in Biomedicine (Elsevier) | 300 | 175.0 | 128–230 | 305 | 0.03 | n/c | n/c | no |
| JMIR Medical Informatics (JMIR) | 299 | 176 | 138–231 | 287 | 0.087 | n/c | n/c | no |
| BMC Medical Informatics and Decision Making (BMC) | 299 | 177 | 99–351 | 606 | 0.1 | n/c | n/c | no |
| PLOS ONE | 286 | 178.5 | 119–250 | 318 | 0.08 | n/c | n/c | no |
| PLOS Computational Biology | 274 | 180.5 | 139–246 | 332 | 0.018 | n/c | n/c | no |
| iScience (Cell Press) | 299 | 188 | 143–253 | 336 | 0.037 | n/c | n/c | no |
| GigaScience (OUP) | 107 | 198 | 136–252 | 318 | 0.121 | n/c | n/c | no |
| Neural Networks (Elsevier) | 300 | 202.0 | 142–293 | 392 | 0.007 | n/c | n/c | no |
| Communications Biology (Springer Nature) | 298 | 233.5 | 177–314 | 398 | 0.02 | n/c | n/c | no |
| Medical Image Analysis (Elsevier) | 300 | 240.0 | 166–324 | 458 | 0.007 | n/c | n/c | no |
| Communications Medicine (Springer Nature) | 300 | 267.0 | 206–359 | 473 | 0.02 | n/c | n/c | no |
| JMIR mHealth and uHealth (JMIR) | 299 | 271 | 187–369 | 460 | 0.04 | n/c | n/c | no |
| Artificial Intelligence in Medicine (Elsevier) | 229 | 278 | 169–383 | 464 | 0.004 | n/c | n/c | no |
| Genome Biology (BMC) | 300 | 278.5 | 205–382 | 530 | 0.003 | n/c | n/c | no |

Journals for which PubMed holds no received/accepted dates (timeline **not verifiable** this way): IEEE Journal of Biomedical and Health Informatics, IEEE Transactions on Neural Systems and Rehabilitation Engineering, IEEE Transactions on Biomedical Engineering, IEEE Transactions on Neural Networks and Learning Systems, Frontiers in Drug Discovery, Frontiers in Agronomy, Frontiers in Marine Science, Critical Care Explorations (SCCM), Frontiers in Environmental Science, Frontiers in Earth Science.