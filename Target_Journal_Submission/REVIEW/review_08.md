# Review round 8 — figures, tables and reference formatting (adversarial production editor)

**Reviewer stance:** looks only at what a reader sees: every figure at print size, every table, every reference line, and whether captions say what the panels show.

**Checks run:** all 12 main-text figures and the 2 supplementary figures were rendered and looked at (PNG at full resolution; the 25-page PDF as a contact sheet); every caption was compared with the panels and with the plotting code; all 9 tables were dumped from the built DOCX; the reference list was read line by line against the stored OpenAlex/Crossref records; claim audit (33 claims) and citation audit (31 references) were rerun after the changes.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | Fig. 2 panel b: 40 variable labels overlapped each other and were unreadable. | Figure height raised from 2.6 to 4.1 inches; labels now separate. |
| 2 | **Major** | Fig. 2 caption described "(a) cohorts and event rates, (b) observation density" while the panels are (a) stay length, (b) observation density, (c) septic-stay share. | Caption rewritten panel by panel. |
| 3 | **Major** | Fig. 3 caption said "mean over seeds" but the curves are for the first seed (11); legends overlapped the curves; x-labels ran into each other. | Caption states seed 11 and refers to Table 2 for ten-seed means; legend shortened (SIRS, LR, LightGBM, GRU) and moved clear of the curves; axis labels shortened. |
| 4 | Moderate | Fig. 11 panel b: y-axis label clipped at the figure edge. | Two-line label. |
| 5 | Moderate | Supplementary forest plot: raw identifiers (`H1 lr`, `p_Holm`), caption claimed it showed "the confirmatory tests" although H2b and H4 are not mean differences and are not shown. | Labels renamed (H1 LR/GBDT/GRU, H2c GBDT; "Holm p = …"); caption says which tests are shown and where the other two are reported; panel b labeled as exploratory. GRU-training caption now states seed 11. |
| 6 | Moderate | Table 4 (confirmatory tests) showed raw codes (`H1_lr`, `alpha`, `pi'`, `>=`); Table 7 values `1.0` and no unit; Table 8 raw 4-decimal inference times and unformatted parameter counts; Table 9 counts as `2089.0`. | All tables reformatted (symbols, thousands separators, two decimals); numbers unchanged. |
| 7 | Moderate | Reference 13 printed "Wenwen S" (an inverted "Family, Given" record parsed wrongly), and references 12, 13, 15, 16, 18, 24, 25 showed only the first author plus "et al." although they have 3–5 authors; reference 22 had a lower-case author ("nemati s"); reference 27 had an all-capital title and authors. | Full author lists (up to six, then "et al") were retrieved from OpenAlex (stored in `manuscript/openalex_authors.json`) and used; name parsing handles "Family, Given" and particles; case normalisation added. The reference audit still passes for 31 of 31. |
| 8 | Minor | Reference 22 keeps Crossref's author string "Reyna M, Prajwal Shashikumar S"; the registry record splits the name differently from the author's own spelling. | Left as the registry gives it (we do not invent corrections); the DOI resolves to the right paper. |
| 9 | Minor | Several arXiv-only DOIs (10.48550/…) are given for conference papers, which also have proceedings. | Kept: the DOI is what the audit verified; the venue is named in the line. |
| 10 | Minor | Fig. 10 legend entries lack a space before the parenthesis ("LOCAL-CP(cal-unit pool)"). | Cosmetic, left. |

**Remaining not-fixable-here items:** the journal's own figure specifications (resolution, file type, width) and reference style could not be retrieved; figures are provided as PNG at 300 dpi and PDF; the reference style is Vancouver numeric, which the BMC family uses.

**Reviewer's decision:** after the fixes all figures are legible at print size and tables match the text. Next: ethics, declarations and reporting-guideline compliance (round 9).
