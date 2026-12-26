import json

from voltiq.snapshot import BUNDLE


def test_snapshot_split_mass_balance_and_ordering():
    data = json.loads(BUNDLE.read_text(encoding="utf-8"))
    assert len(data["frames"]) == len(data["trips"]) == 70
    assert sum(t["samples"] for t in data["trips"] + data["excluded"]) == 1094793
    assert len(set(data["metrics"]["test_trips"])) == 14
    for frames in data["frames"].values():
        assert all(len(f) == len(data["columns"]) for f in frames)
        assert all(x[0] < y[0] for x, y in zip(frames, frames[1:]))
    for e in data["events"]:
        assert e["sec"] in {f[0] for f in data["frames"][e["trip"]]}
