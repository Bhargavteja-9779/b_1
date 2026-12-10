# Review round 9 — ethics, declarations, AI-use disclosure and reporting-guideline compliance (adversarial research-integrity officer)

**Reviewer stance:** reads only for statements that are untrue, unverifiable, or that a human author would be signing without having done the thing.

**Checks run:** every statement in Declarations, the cover letter and Additional file 1 was compared with what actually exists in the repository; the PhysioNet data page was fetched on 2026-12-10 to confirm the licence and DOI (the page lists the Creative Commons Attribution 4.0 International Public License and DOI 10.13026/v64v-d857); the TRIPOD+AI crosswalk was compared with the manuscript sections; every `[Author action]` and `[Unverified]` tag was listed.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | **Major** | The cover letter said "The responsible human author(s) **have verified** the content and take responsibility for it." No human has verified anything yet; the sentence would have become a false assertion when signed. | Replaced by an explicit author action: the human author(s) must verify the content first and then confirm responsibility. The same condition already stands in the manuscript Declarations. |
| 2 | **Major** | "Patient and public involvement: None" appeared in the TRIPOD+AI crosswalk but not in the manuscript. | Added a "Patient and public involvement" paragraph to the Declarations. |
| 3 | Moderate | Ethics: the manuscript says "not applicable"; whether the home institution requires an exemption letter was not verified, and neither were the original collection approvals. | Both stated openly with an author-action tag; no ethics claim is made beyond "public, de-identified data, CC BY 4.0 (verified on the PhysioNet page)". |
| 4 | Moderate | "Pre-registered" could be read as an external registry entry. | All uses replaced by "pre-specified"; Declarations contains an explicit statement that this is an internal, time-stamped protocol (commit hash), not a registry entry; the protocol file name still contains "PREREGISTRATION" and is explained as such. |
| 5 | Moderate | AI-use: authorship, responsibility and policy compliance. The tool did the work under direction; an AI cannot be an author or take responsibility. | Disclosure appears in Methods (Implementation), Declarations and the cover letter; the Authors' contributions paragraph is a placeholder that says so. The tool name (not a model identifier) is given. The journal's AI policy could not be retrieved; flagged. |
| 6 | Moderate | TRIPOD+AI item numbers and wording were not retrieved; the crosswalk is by topic. | The crosswalk says so in bold-bracket form ("[Unverified: …]"); the human author must transcribe the official checklist. We do not claim full compliance. |
| 7 | Moderate | Data availability promises a public repository and DOI that do not yet exist. | Marked as author action; the code runs from the public data with one command (verified in a fresh clone). |
| 8 | Minor | Competing interests and funding are "None declared" with a confirm tag; only the human author can know. | Left as tagged placeholders. |
| 9 | Minor | The data-use statement does not mention the PhysioNet citation requirements. | The data set DOI and Challenge papers (refs 21–22) are cited in Methods; no further requirement was found on the data page. |
| 10 | Minor | Possible dual-use / harm considerations. | None identified: the work concerns threshold-setting for alerting models using public retrospective data; limitations state it is not clinically validated and must not be used for deployment decisions without prospective validation. |

**Items only the human author(s) can complete (cannot be done or verified here):** author names, affiliations, ORCID iDs and contributions; ethics/exemption wording at the home institution; funding and competing interests; repository URL and archival DOI; confirmation of the journal's current AI-use policy and article-type/word limits; official TRIPOD+AI item numbers; suggested/excluded reviewers; confirmation that the work is not under consideration elsewhere.

**Reviewer's decision:** no untrue statement remains; every statement that depends on a human is tagged. Next: hostile-editor round (round 10).
