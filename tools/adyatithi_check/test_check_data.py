#!/usr/bin/env python3
"""Self-test for check_data.py on a tiny synthetic data folder: an unchanged build passes, and builds
that lost a repository's festivals, most festivals, or a canary fail; a canary of a lunar month
may be missing from a year with that month adhika.

  python3 tools/adyatithi_check/test_check_data.py
"""
import copy
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CANARIES = {"min_rules": 1, "festivals": {
  "devi-parva-1": {"repo": "devatA/devIparva", "timing": None, "year": True},
  "vasantanavarAtra-ArambhaH": {"repo": "general", "timing": ["lunar_month", 1, "tithi", 1], "year": True}}}


def make(root, days):
  os.makedirs(os.path.join(root, "c", "X", "5128"), exist_ok=True)
  fest = {"devi-parva-1": "devatA/devIparva", "vasantanavarAtra-ArambhaH": "general"}
  fest.update({f"g{i}": "general" for i in range(40)})
  json.dump({"schema": 1, "cities": [{"id": "X", "years": [{"kali": 5128}]}]}, open(os.path.join(root, "index.json"), "w"))
  json.dump({"repos": [{"id": "devatA/devIparva"}, {"id": "general"}], "fest": fest}, open(os.path.join(root, "repos.json"), "w"))
  json.dump({"start": "2026-04-14", "end": "2027-04-14", "months": ["2026-05"]}, open(os.path.join(root, "c", "X", "5128", "meta.json"), "w"))
  json.dump(days, open(os.path.join(root, "c", "X", "5128", "2026-05.json"), "w"))


BASE = [{"date": f"2026-05-{d:02d}", "fest": [{"id": f"g{i % 40}"} for i in range(d, d + 4)]} for d in range(1, 32)]
BASE[0]["fest"] += [{"id": "devi-parva-1"}] + [{"id": "EkAdazI"}] * 3
for d in BASE[1:]:
  d["fest"].append({"id": "devi-parva-1"})
BASE[2]["fest"].append({"id": "vasantanavarAtra-ArambhaH"})


def run(old_days, new_days):
  with tempfile.TemporaryDirectory() as t:
    make(os.path.join(t, "old"), old_days)
    make(os.path.join(t, "new"), new_days)
    json.dump(CANARIES, open(os.path.join(t, "c.json"), "w"))
    return subprocess.run([sys.executable, os.path.join(HERE, "check_data.py"), "--old", os.path.join(t, "old"),
                           "--new", os.path.join(t, "new"), "--canaries", os.path.join(t, "c.json")],
                          capture_output=True, text=True)


def drop(pred):
  days = copy.deepcopy(BASE)
  for d in days:
    d["fest"] = [e for e in d["fest"] if not pred(e["id"])]
  return days


def with_month(days, chandra):
  days = copy.deepcopy(days)
  for d in days:
    d["chandra"] = chandra
  return days


def main():
  no_vasanta = drop(lambda i: i == "vasantanavarAtra-ArambhaH")
  # (name, old, new, fails): with no old data for the year, only the canaries apply.
  cases = [
    ("unchanged", BASE, BASE, 0),
    ("a repository's festivals gone (and the canary)", BASE, drop(lambda i: i == "devi-parva-1"), 1),
    ("only generated festivals left (a 0-rule load)", BASE, drop(lambda i: i != "EkAdazI"), 1),
    ("one ordinary festival fewer", BASE, drop(lambda i: i == "g5"), 0),
    ("a new year without a Caitra canary", [], with_month(no_vasanta, 12), 1),
    ("a new year without a Caitra canary, with adhika Caitra", [], with_month(no_vasanta, 0.5), 0),
    ("a new year without a Caitra canary, with another adhika month", [], with_month(no_vasanta, 2.5), 1),
  ]
  bad = 0
  for name, old, days, want in cases:
    r = run(old, days)
    ok = (r.returncode != 0) == bool(want)
    bad += not ok
    print(("ok  " if ok else "FAIL") + f"  {name}: exit {r.returncode}")
    if not ok:
      print(r.stdout, r.stderr)
  return 1 if bad else 0


if __name__ == "__main__":
  sys.exit(main())
