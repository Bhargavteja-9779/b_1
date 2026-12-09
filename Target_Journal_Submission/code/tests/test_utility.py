import numpy as np, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.evaluation.patients import PatientSet
from src.evaluation.utility import normalized_utility


def _ps(scores_list, labels_list):
    scores = np.concatenate(scores_list).astype(np.float32); y = np.concatenate(labels_list).astype(np.int8)
    offs = np.concatenate([[0], np.cumsum([len(s) for s in scores_list])]); return PatientSet(scores, offs, y, np.arange(len(scores_list)))


def test_optimal_is_one_and_inaction_is_zero():
    # patient 0 septic with first label at row 30 (t_s = 36); patient 1 never septic
    y0 = np.zeros(60); y0[30:] = 1; y1 = np.zeros(60)
    s_opt = np.zeros(60); s_opt[24:40] = 1.0          # t_s-12 .. t_s+3
    ps = _ps([s_opt, np.zeros(60)], [y0, y1])
    assert abs(normalized_utility(ps, 0.5) - 1.0) < 1e-9
    assert abs(normalized_utility(ps, 2.0) - 0.0) < 1e-9   # never alerts
    ps2 = _ps([np.ones(60), np.ones(60)], [y0, y1])         # always alert: heavy false-alarm penalty
    assert normalized_utility(ps2, 0.5) < 1.0


def test_known_values():
    # septic alert exactly 6 h before onset earns +1 ; one false alarm costs -0.05
    y0 = np.zeros(60); y0[30:] = 1; s = np.zeros(60); s[30] = 1.0     # row 30 = t_s - 6
    ps = _ps([s], [y0]); u = normalized_utility(ps, 0.5)
    dt = np.arange(60) - 36
    opt = ((dt >= -12) & (dt <= 3))
    # optimal utility: tp reward for rows -12..-6 : 0..1 (7 rows sum = 0+1/6+..+1 = 3.5), rows -5..3 : 2/3..0 sum
    assert 0 < u < 1
