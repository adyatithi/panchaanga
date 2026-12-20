#!/usr/bin/env python3
"""Compare two app-data builds in full: what a reader of the app would see change.

  python3 tools/adyatithi_check/compare_data.py OLD_DATA NEW_DATA [--explained rules.json ...]
        [--scripts devanagari,tamil,...] [--show 3] [--ignore-url]

For every city and Kali year in both, day by day:
  * festivals added or removed on a date, and festivals whose entry changed (its group, icon,
    number, time, ...);
  * for each festival shown, its name and its description (blurb, details, shlokas, references,
    link) in every script, compared after Unicode normalization (NFC) and trailing whitespace.

--explained takes diff_rules.py-style dumps or a JSON list of festival ids: differences for those
ids are counted apart as explained (e.g. ids whose adyatithi file a content commit touched), so that
what remains is what nobody meant to change. Exits 1 when an unexplained difference remains.
Standard library only.
"""
import argparse
import collections
import glob
import json
import os
import sys
import unicodedata


def load(path):
  with open(path, encoding="utf-8") as f:
    return json.load(f)


def norm(v):
  if isinstance(v, str):
    return "\n".join(line.rstrip() for line in unicodedata.normalize("NFC", v).strip().splitlines())
  if isinstance(v, dict):
    return {k: norm(x) for k, x in v.items()}
  if isinstance(v, list):
    return [norm(x) for x in v]
  return v


class Data:
  def __init__(self, root):
    self.root = root
    self.index = load(os.path.join(root, "index.json"))
    self._desc, self._names = {}, {}

  def years(self):
    return {(c["id"], y["kali"]) for c in self.index["cities"] for y in c["years"]}

  def days(self, city, kali):
    meta = load(os.path.join(self.root, "c", city, str(kali), "meta.json"))
    out = {}
    for ym in meta["months"]:
      for d in load(os.path.join(self.root, "c", city, str(kali), ym + ".json")):
        if meta["start"] <= d["date"] < meta["end"]:
          out[d["date"]] = d.get("fest", [])
    return out

  def desc(self, script, x):
    if script not in self._desc:
      t = {}
      for p in glob.glob(os.path.join(self.root, "text", script, "desc-*.json")):
        t.update(load(p))
      self._desc[script] = t
    return self._desc[script].get(x) if x else None

  def name(self, script, fid):
    if script not in self._names:
      p = os.path.join(self.root, "text", script, "fest.json")
      self._names[script] = load(p) if os.path.exists(p) else {}
    return self._names[script].get(fid)


def explained_ids(paths):
  ids = set()
  for p in paths or []:
    d = load(p)
    ids |= set(d) if isinstance(d, (dict, list)) else set()
  return ids


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("old")
  ap.add_argument("new")
  ap.add_argument("--explained", nargs="*")
  ap.add_argument("--scripts", default="devanagari,tamil,telugu,kannada,grantha,iso")
  ap.add_argument("--show", type=int, default=3)
  ap.add_argument("--ignore-url", action="store_true", help="do not count changed festival links")
  args = ap.parse_args()
  old, new = Data(args.old), Data(args.new)
  scripts = args.scripts.split(",")
  explained = explained_ids(args.explained)
  counts = collections.Counter()
  examples = collections.defaultdict(list)
  unexplained_ids = collections.defaultdict(set)

  def is_explained(fid):
    """fid, or a festival jyotisha composes from one: aGgArakI~X or ravivAra-X is X on a Tuesday or
    Sunday and carries X's verses, so a content change to X shows up in it too."""
    base = fid.split("#")[0]
    return base in explained or any(base.endswith(sep + e) for e in explained for sep in "~-")

  def note(kind, fid, detail, because=None):
    key = ("explained " if because or is_explained(fid) else "") + kind
    counts[key] += 1
    if not key.startswith("explained"):
      unexplained_ids[kind].add(fid)
    if len(examples[key]) < args.show:
      examples[key].append(f"{fid}: {detail}")

  common = sorted(old.years() & new.years())
  for city, kali in common:
    od, nd = old.days(city, kali), new.days(city, kali)
    for date in sorted(set(od) | set(nd)):
      o = {e.get("k", e["id"]): e for e in od.get(date, [])}
      n = {e.get("k", e["id"]): e for e in nd.get(date, [])}
      counts["festival-days compared"] += len(set(o) & set(n))
      for k in sorted(set(o) - set(n)):
        note("festival removed from a day", k, f"{city} {date}")
      for k in sorted(set(n) - set(o)):
        note("festival added to a day", k, f"{city} {date}")
      for k in sorted(set(o) & set(n)):
        eo, en = dict(o[k]), dict(n[k])
        xo, xn = eo.pop("x", None), en.pop("x", None)
        if eo != en:
          only_n = {f for f in set(eo) | set(en) if eo.get(f) != en.get(f)} == {"n"}
          # 'n' is the festival's place in the day's list: it moves when another festival joins or
          # leaves the day, which is reported (and judged) on its own.
          note("festival entry changed", k, f"{city} {date}: {eo} -> {en}",
               because=only_n and set(o) != set(n))
        fid = n[k]["id"]
        for s in scripts:
          if norm(old.name(s, fid)) != norm(new.name(s, fid)):
            note(f"name changed ({s})", fid, f"{old.name(s, fid)!r} -> {new.name(s, fid)!r}")
          do, dn = norm(old.desc(s, xo) or {}), norm(new.desc(s, xn) or {})
          for field in sorted(set(do) | set(dn)):
            if field == "u" and args.ignore_url:
              continue
            if do.get(field) != dn.get(field):
              note(f"description '{field}' changed ({s})", fid, f"{str(do.get(field))[:120]!r} -> {str(dn.get(field))[:120]!r}")

  print(f"compared {len(common)} city-years: {', '.join(f'{c} {k}' for c, k in common)}")
  for k, v in sorted(counts.items(), key=lambda kv: (kv[0].startswith("explained"), kv[0])):
    ids = len(unexplained_ids[k]) if k in unexplained_ids else None
    print(f"  {v:7d}  {k}" + (f"  ({ids} festivals)" if ids else ""))
  for k, ex in examples.items():
    print(f"\n== {k}")
    for e in ex:
      print("   ", e[:400])
  bad = sum(v for k, v in counts.items() if not k.startswith("explained") and k != "festival-days compared")
  print("\nNO UNEXPLAINED DIFFERENCE" if not bad else f"\n{bad} unexplained difference(s)")
  return 1 if bad else 0


if __name__ == "__main__":
  sys.exit(main())
