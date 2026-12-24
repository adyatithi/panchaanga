#!/usr/bin/env python3
"""Gate a data build: compare freshly built app data with the data now published, and refuse a
build that has lost festivals.

  python3 tools/adyatithi_check/check_data.py --old data --new "$RUNNER_TEMP/data"

Standard library only. For every city and Kali year in both, it counts the festival occurrences per
adyatithi repository (from repos.json; festivals jyotisha makes itself count as "(generated)") and
fails (exit 1) when:
  * the total for a city-year falls by more than --max-total-drop (default 3%);
  * a repository with at least --min-repo occurrences falls by more than --max-repo-drop (20%);
  * a repository the old data had is gone from repos.json, or repos.json's festival map shrinks by
    more than --max-total-drop;
  * a canary festival marked "year" in canaries.json (or a variant of it) does not fall in a Kali
    year of a city. A canary of lunar month m may be missing from a city-year that has an adhika
    month m: the nija month then begins on or after mesha sankranti, in the next Kali year (in 2029
    the nija Caitra begins on 14 April, so Kali 5130 has no Caitra zukla at all).

This is the last line of defence: it catches every way of losing festivals (a pin mismatch, a
folder rename, a parser change) whatever caused it. Year-on-year the counts barely move, since the
three years built are the same three until mesha sankranti; on the April roll-over the oldest year
drops out and the new one is compared with nothing (only the canaries apply to it).
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
  with open(path, encoding="utf-8") as f:
    return json.load(f)


def counts(root, city, kali, fest_repo):
  meta = load(os.path.join(root, "c", city, str(kali), "meta.json"))
  by_repo = collections.Counter()
  ids = set()
  months = set()
  for ym in meta["months"]:
    for day in load(os.path.join(root, "c", city, str(kali), ym + ".json")):
      if not (meta["start"] <= day["date"] < meta["end"]):
        continue
      if day.get("chandra") is not None:
        months.add(day["chandra"])
      for e in day.get("fest", []):
        key = e.get("k", e["id"])
        by_repo[fest_repo.get(key) or fest_repo.get(e["id"]) or "(generated)"] += 1
        ids.add(e["id"])
  return by_repo, ids, months


def adhika_excuses(canary, months):
  """Whether a missing canary is explained by an adhika month: its lunar month m has an adhika month
  (numbered m - 0.5) in this city-year."""
  timing = canary.get("timing")
  return bool(timing) and timing[0] == "lunar_month" and (timing[1] - 0.5) in months


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--old", required=True, help="the published data/ folder")
  ap.add_argument("--new", required=True, help="the freshly built data folder")
  ap.add_argument("--canaries", default=os.path.join(HERE, "canaries.json"))
  ap.add_argument("--max-total-drop", type=float, default=0.03)
  ap.add_argument("--max-repo-drop", type=float, default=0.20)
  ap.add_argument("--min-repo", type=int, default=10)
  args = ap.parse_args()
  canaries = {k: v for k, v in load(args.canaries)["festivals"].items() if v.get("year")}
  errors = []

  new_index = load(os.path.join(args.new, "index.json"))
  old_index = load(os.path.join(args.old, "index.json")) if os.path.exists(os.path.join(args.old, "index.json")) else {"cities": []}
  new_repos = load(os.path.join(args.new, "repos.json"))
  old_repos = load(os.path.join(args.old, "repos.json")) if os.path.exists(os.path.join(args.old, "repos.json")) else {"repos": [], "fest": {}}

  old_ids = {r["id"] for r in old_repos["repos"]}
  new_ids = {r["id"] for r in new_repos["repos"]}
  for repo in sorted(old_ids - new_ids):
    errors.append(f"repos.json: repository {repo} is gone")
  nf, of = len(new_repos["fest"]), len(old_repos["fest"])
  print(f"repos.json: {len(old_ids)} -> {len(new_ids)} repositories, {of} -> {nf} festivals")
  if of and nf < of * (1 - args.max_total_drop):
    errors.append(f"repos.json: festival map shrank {of} -> {nf}")

  old_years = {(c["id"], y["kali"]) for c in old_index["cities"] for y in c["years"]}
  for c in new_index["cities"]:
    for y in c["years"]:
      city, kali = c["id"], y["kali"]
      new_by_repo, new_fest, new_months = counts(args.new, city, kali, new_repos["fest"])
      # A canary must fall in every Kali year of every city: as itself or as a variant jyotisha
      # names for a special day (ravivAra-mahAzivarAtriH, akSaya-tRtIyA~(alabhyam–budha-rOhiNI)).
      missing = [k for k, v in canaries.items()
                 if not any(k in f for f in new_fest) and not adhika_excuses(v, new_months)]
      if missing:
        errors.append(f"{city} {kali}: canary festival(s) missing: {', '.join(missing)}")
      if (city, kali) not in old_years:
        continue
      old_by_repo, _, _ = counts(args.old, city, kali, old_repos["fest"])
      ot, nt = sum(old_by_repo.values()), sum(new_by_repo.values())
      if ot and nt < ot * (1 - args.max_total_drop):
        errors.append(f"{city} {kali}: festival occurrences {ot} -> {nt} ({(nt - ot) / ot:+.1%})")
      for repo, o in old_by_repo.items():
        n = new_by_repo.get(repo, 0)
        if o >= args.min_repo and n < o * (1 - args.max_repo_drop):
          errors.append(f"{city} {kali}: {repo} {o} -> {n}")

  for e in errors[:60]:
    print("ERROR:", e)
  if len(errors) > 60:
    print(f"... and {len(errors) - 60} more")
  print("OK" if not errors else f"{len(errors)} problem(s): not publishing this build")
  return 1 if errors else 0


if __name__ == "__main__":
  sys.exit(main())
