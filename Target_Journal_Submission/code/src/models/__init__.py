from src.models.sirs import SIRS
from src.models.linear import LR
from src.models.gbdt import GBDT
from src.models.gru import GRU

REGISTRY = {"sirs": SIRS, "lr": LR, "gbdt": GBDT, "gru": GRU}
