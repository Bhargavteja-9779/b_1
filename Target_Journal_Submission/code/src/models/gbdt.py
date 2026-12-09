"""LightGBM gradient boosting (strong tabular baseline); early stopping on source-validation log-loss."""
import os
import numpy as np
import lightgbm as lgb
from src.models.common import rows_of


class GBDT:
    name = "gbdt"

    def fit(self, F, y, offsets, tr_idx, va_idx, names, seed, cfg):
        g = cfg["gbdt"]
        tr, va = rows_of(offsets, tr_idx), rows_of(offsets, va_idx)
        params = dict(objective="binary", metric="binary_logloss", learning_rate=g["learning_rate"],
                      num_leaves=g["num_leaves"], min_data_in_leaf=g["min_child_samples"],
                      bagging_fraction=g["subsample"], bagging_freq=1, feature_fraction=g["colsample_bytree"],
                      num_threads=4, seed=seed, deterministic=True, force_row_wise=True, verbose=-1)
        dtr, dva = lgb.Dataset(F[tr], y[tr]), lgb.Dataset(F[va], y[va])
        self.b = lgb.train(params, dtr, num_boost_round=g["n_estimators"], valid_sets=[dva],
                           callbacks=[lgb.early_stopping(g["early_stopping"], verbose=False)])
        self.meta = dict(n_params=int(self.b.num_trees() * g["num_leaves"]), n_trees=int(self.b.best_iteration or self.b.num_trees()))
        return self

    def predict(self, F, offsets, names):
        # raw (log-odds) score, monotone in probability
        return self.b.predict(F, raw_score=True, num_iteration=self.b.best_iteration or None,
                              num_threads=int(os.environ.get("SMC_THREADS", "4"))).astype(np.float32)
