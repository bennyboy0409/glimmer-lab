"""Recompute the reported rates and paired intervals using Python 3.10+."""
import csv
import hashlib
import json
from pathlib import Path
import random

DATA = Path(__file__).resolve().parent / "data"

def read():
    with (DATA / "measurements.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ref = json.loads((DATA / "reference.json").read_text())
    inputs = json.loads((DATA / "prompts.json").read_text(encoding="utf-8"))
    assert len(rows) == 100 and len(inputs) == len(ref) == 26
    assert {x["id"] for x in inputs} == set(ref)
    assert len({(x["id"], x["arm"]) for x in rows}) == len(rows)
    for k, ids in ref.items():
        group = [x for x in rows if x["id"] == k]
        assert len(group) == (4 if k.startswith("V") else 2)
        assert len({(x["ids_sha256"], x["bytes_sha256"], x["stop"], x["regular"], x["block"]) for x in group}) == 1
        assert hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest() == group[0]["ids_sha256"]
        assert all(int(x["visible"]) == len(ids) - int(x["stop"] == "eog") for x in group)
    return rows

def metrics(rows):
    elapsed = sum(float(x["total"]) for x in rows)
    decode = sum(float(x["total"]) - float(x["first"]) for x in rows)
    return elapsed, sum(int(x["visible"]) - 1 for x in rows) / decode

def paired(rows, candidate, baseline):
    by_id = lambda arm: {x["id"]: x for x in rows if x["arm"] == arm}
    a, b = by_id(candidate), by_id(baseline)
    assert a.keys() == b.keys()
    blocks = sorted({x["block"] for x in a.values()})
    def total(arm, block):
        return sum(float(x["total"]) for x in arm.values() if x["block"] == block)
    pairs = [(total(a, k), total(b, k)) for k in blocks]
    def saving(ps):
        return 100 * (1 - sum(x for x, _ in ps) / sum(y for _, y in ps))
    rng = random.Random(2226)
    boot = sorted(saving(rng.choices(pairs, k=len(pairs))) for _ in range(20000))
    return saving(pairs), boot[499], boot[19499]

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so validation is enabled")
    data = read()
    for label, rows in [
        ("JSON", [x for x in data if x["id"].startswith("R")]),
        ("regular", [x for x in data if x["id"].startswith("V") and x["regular"] == "1"]),
        ("all prose", [x for x in data if x["id"].startswith("V")]),
    ]:
        for arm in sorted({x["arm"] for x in rows}):
            subset = [x for x in rows if x["arm"] == arm]
            seconds, rate = metrics(subset)
            print(f"{label:10s} {arm:10s} n={len(subset):2d} {seconds:.3f} s  {rate:.3f} tok/s")
        if label == "regular":
            for arm, base in [("big_pair", "big_q8"), ("big_now", "original")]:
                delta, lo, hi = paired(rows, arm, base)
                print(f"{arm} vs {base}: {delta:.2f}% time saved, 95% block interval [{lo:.2f}, {hi:.2f}]")
