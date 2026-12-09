"""L2 logistic regression; C selected on source-validation AUROC (hour level)."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from src.models.common import MedianScaler, rows_of


class LR:
    name = "lr"

    def fit(self, F, y, offsets, tr_idx, va_idx, names, seed, cfg):
        tr, va = rows_of(offsets, tr_idx), rows_of(offsets, va_idx)
        self.sc = MedianScaler().fit(F[tr])
        Xtr, Xva = self.sc.transform(F[tr]), self.sc.transform(F[va])
        best = (-1, None, None)
        for C in cfg["lr"]["C_grid"]:
            m = LogisticRegression(C=C, max_iter=cfg["lr"]["max_iter"], solver="lbfgs", random_state=seed)
            m.fit(Xtr, y[tr])
            auc = roc_auc_score(y[va], m.decision_function(Xva))
            if auc > best[0]:
                best = (auc, C, m)
        self.val_auc, self.C, self.m = best
        self.meta = dict(n_params=int(self.m.coef_.size + 1), C=self.C, val_auc=float(self.val_auc))
        return self

    def predict(self, F, offsets, names):
        return self.m.decision_function(self.sc.transform(F)).astype(np.float32)
