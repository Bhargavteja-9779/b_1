def abbreviations(doc):
    doc.h("List of abbreviations", 1)
    doc.p("AUPRC: area under the precision–recall curve; AUROC: area under the receiver operating characteristic curve; CI: confidence interval; "
          "DKW: Dvoretzky–Kiefer–Wolfowitz; FAI: false-alert incidence (share of non-septic stays with at least one alert); GBDT: gradient-boosted decision trees; GRU: gated recurrent unit; "
          "ICU: intensive care unit; IW: importance weighting; LR: logistic regression; PB: prevalence-bounded rule; PB-DKW: prevalence-bounded rule with a DKW slack; "
          "PPV: positive predictive value; SD: standard deviation; SIRS: systemic inflammatory response syndrome; SRC: source-calibrated threshold; UQ: unlabeled quantile matching.")


def declarations(doc, cfg, prereg_commit):
    doc.h("Declarations", 1)
    doc.p("**Ethics approval and consent to participate.** Not applicable. This is a secondary analysis of a publicly released, de-identified data set (PhysioNet/Computing in Cardiology Challenge 2019, DOI 10.13026/v64v-d857). "
          "[Author action: confirm with the home institution whether a formal exemption statement is required; we did not verify the original data collection approvals beyond the data set documentation.]")
    doc.p("**Consent for publication.** Not applicable.")
    doc.p("**Availability of data and materials.** The data are available from PhysioNet (DOI 10.13026/v64v-d857; open access, CC BY 4.0). All code, configuration files, the frozen protocol, the deviations log, unit tests, raw per-run result files "
          "and the scripts that generate every table and figure are in the project repository (`run_all.py --mode full` reproduces all results from the public data). "
          "[Author action: insert the public repository URL and deposit a versioned archive with a DOI at acceptance; neither was available at the time of writing.]")
    doc.p(f"**Protocol and pre-specification.** The design, hypotheses, estimands and statistical plan were committed to the version-controlled repository (commit {prereg_commit}) before any model was trained. This is an internal, time-stamped specification, not a registration in an external registry; we therefore say \"pre-specified\" rather than \"pre-registered\". "
          "Pre-result clarifications (D1–D15) are listed in the deviations file; one full-data pilot configuration (LightGBM, A→B, seed 11) was inspected before the full run (deviation D14). One change was made after the full results were seen: an aggregation error in the unperturbed baseline of the robustness summary (feature sets were mixed) was found during the claim–evidence audit and corrected without retraining or re-running any experiment (post-result change P1 in the deviations file).")
    doc.p("**Patient and public involvement.** None. This is a secondary analysis of a public, de-identified data set; no patients or members of the public were involved in the design or conduct of the study.")
    doc.p("**Competing interests.** None declared. [Author action: confirm.]")
    doc.p("**Funding.** No specific funding was received. [Author action: confirm.]")
    doc.p("**Authors' contributions.** [Author action: complete using the CRediT roles. The study was designed, programmed, analysed and drafted with the assistance of an AI agent; see below.]")
    doc.p("**Use of generative AI.** An AI coding agent (Claude Code, Anthropic) was used under the author's direction to search the literature, write the analysis code, run the experiments and draft the manuscript. "
          "All numerical results in this paper were produced by the released code and are read from machine-generated result files; every reference was matched to a DOI record in OpenAlex and Crossref (reference audit in Additional file 3). "
          "[Author action: the human author(s) remain responsible for verifying the content and must confirm that this disclosure satisfies the journal's AI policy, which we could not retrieve.]")
    doc.p("**Acknowledgements.** We thank the organisers of the PhysioNet/Computing in Cardiology Challenge 2019 and the contributing hospitals for releasing the data.")
