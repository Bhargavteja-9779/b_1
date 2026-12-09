"""Shared utilities: config loading, seeding, device detection, logging."""
import logging, os, random, sys, time
import numpy as np
import yaml


def load_config(path):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg["_path"] = path
    return cfg


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32 - 1))
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass


def get_device():
    """Detect the best available accelerator: CUDA > Apple-Silicon MPS > CPU."""
    try:
        import torch
        if torch.cuda.is_available():
            return torch.device("cuda")
        if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
            return torch.device("mps")
        return torch.device("cpu")
    except Exception:
        return "cpu"


def describe_hardware():
    info = {"cpu_count": os.cpu_count(), "device": str(get_device()), "python": sys.version.split()[0]}
    try:
        import torch, lightgbm, sklearn
        info.update(torch=torch.__version__, lightgbm=lightgbm.__version__, sklearn=sklearn.__version__)
    except Exception:
        pass
    return info


def get_logger(name, logfile=None):
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S")
    h = logging.StreamHandler(sys.stdout); h.setFormatter(fmt); log.addHandler(h)
    if logfile:
        os.makedirs(os.path.dirname(logfile), exist_ok=True)
        fh = logging.FileHandler(logfile); fh.setFormatter(fmt); log.addHandler(fh)
    return log


class Timer:
    def __enter__(self):
        self.t0 = time.perf_counter(); return self
    def __exit__(self, *a):
        self.dt = time.perf_counter() - self.t0
