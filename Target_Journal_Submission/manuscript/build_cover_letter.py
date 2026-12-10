"""Cover letter (DOCX). Numbers are read from the machine-generated results."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import yaml
from docx_builder import Doc
from ms_numbers import R
from sec_discussion import _be

r = R("../code/results"); cfg = yaml.safe_load(open("../code/config/default.yaml")); f = r.f; a = r.alpha
t2b, t2c = r.t("H2b_gbdt"), r.t("H2c_gbdt"); lo, hi, pbs = _be(r)
TITLE = "Silent-mode threshold calibration for sepsis early-warning scores moved between hospitals: a pre-specified two-hospital evaluation of a finite-sample false-alert bound"
d = Doc(line_numbers=False, spacing=1.15, size=11)
d.p("[Author action: date, author names, affiliations and corresponding-author address.]", italic=True, size=10)
d.p("To the Editor-in-Chief, *Critical Care*")
d.p(f"**Re: submission of a research article — “{TITLE}”**")
d.p("Dear Editor,")
d.p("Hospitals increasingly deploy machine-learning sepsis early-warning scores that were developed elsewhere. Their discrimination is known to fall when they move between hospitals, but the question that a sepsis committee has to answer before go-live is operational: "
    "at which threshold will the score generate an acceptable number of alerts in non-septic patients, when no outcome labels exist yet and only a silent (shadow) run of the model is available? "
    "We studied this question in a pre-specified, fully reproducible simulation of silent-mode deployment on the two public hospital systems of the PhysioNet/Computing in Cardiology Challenge 2019 (40,336 ICU stays), with four score generators (a SIRS rule, logistic regression, gradient boosting and a recurrent network).")
d.p("The main findings are: ")
d.bullets([f"A threshold calibrated to a false-alert incidence of {a:.2f} at the source hospital gave {r.ms('gbdt','cross','SRC','fai')} at the other hospital for gradient boosting (within-hospital control {r.ms('gbdt','within','SRC','fai')}); the gap was confirmed for all three trainable models in every seed.",
           f"A rule that uses only unlabeled silent-mode scores and an upper bound on the share of septic stays kept the false-alert incidence below the nominal level in {t2b['k']} of {t2b['n']} coverage cells (finite-sample guarantee), at a cost of {f(t2c['effect'])} in timely sensitivity relative to an oracle threshold.",
           f"The same data also give negative or sobering results that we report in full: the pre-specified prediction about prevalence mis-specification was not supported, importance weighting removed only a small part of the gap, the guaranteed rule is conservative, and labeled local calibration with about {lo}–{hi} labeled patients overtakes it."])
d.p("We believe the paper is relevant to *Critical Care* because it addresses how intensive-care clinicians and hospital committees should set and audit sepsis-alert thresholds for scores they did not develop, and it supplies a concrete, checkable procedure for the silent phase. "
    "[Unverified: the journal's aims and scope and article-type requirements could not be retrieved from the publisher site at the time of writing; the editor may judge fit better than we can.]")
d.p("**Transparency.** The protocol, hypotheses and statistical plan were committed to a version-controlled repository before any model was trained (an internal time-stamped specification, not an external registry); deviations and one post-result correction of an aggregation error are logged. "
    "All code, configuration, raw per-run results and the scripts generating every table, figure and number in the manuscript will be made public at acceptance [Author action: insert repository URL and archive DOI]. The study uses public, de-identified data and no new patient data were collected.")
d.p("**Limitations we state in the paper.** Two US hospital systems; rule-derived Sepsis-3 labels; retrospective, completed-stay simulation without calendar time; modest absolute sensitivity of the score generators, which we do not present as clinically validated; no prospective evaluation.")
d.p("**Use of generative AI.** An AI coding agent (Claude Code, Anthropic) was used under the author's direction to search the literature, write and run the analysis code and draft the manuscript. [Author action: the human author(s) must verify the content before submission and then confirm here that they take responsibility for it; adapt this paragraph to the journal's AI policy, which we could not retrieve.]")
d.p("**Declarations.** This work has not been published and is not under consideration elsewhere [Author action: confirm]. The authors declare no competing interests [Author action: confirm]. [Author action: suggested and excluded reviewers.]")
d.p("Thank you for considering our manuscript.")
d.p("Sincerely,")
d.p("[Author action: corresponding author name, institution, e-mail]")
d.save("../supplementary/Cover_letter.docx"); print("cover letter saved")
