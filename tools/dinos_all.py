"""PENTO DINOS — the 150 species, assembled from the two list modules."""
from dinos_list import PART1
from dinos_list2 import PART2

SPECS = PART1 + PART2

_ids = [s["id"] for s in SPECS]
assert len(_ids) == len(set(_ids)), "duplicate id: " + str([i for i in _ids if _ids.count(i) > 1])
