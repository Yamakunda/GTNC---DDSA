from .kdtree import KDTree
from .bruteforce import BruteForceNN


def make_nn(kind: str, d: int):
    if kind == "kdtree":
        return KDTree(d)
    if kind == "brute":
        return BruteForceNN(d)
    raise ValueError(kind)


__all__ = ["KDTree", "BruteForceNN", "make_nn"]
