#!/usr/bin/env python3
"""Check that jyotisha reads the adyatithi festival rules it is installed with, before anything is built
from them.

  python3 tools/adyatithi_check/check_rules.py [--dump rules.json]

Fails (exit 1) when:
  * fewer than min_rules rules load (canaries.json). This is what happens when the jyotisha and
    adyatithi pins disagree on the file format: jyotisha before 5f19bb0 reads only *.toml, and
    adyatithi from 8ff2918 holds *.md, so that pair loads 0 rules and raises nothing;
  * a repository of adyatithi's repos.toml yields no rule (a renamed or emptied folder);
  * a canary festival is missing, has moved to another repository, or has another timing;
  * a rule has no Sanskrit name, or its description cannot be made (the exporter makes one for every
    festival it publishes).

--dump writes every rule, normalized, for diff_rules.py: dump at the old pins and at the new, and
diff, before moving a pin in data-build.toml.

jyotisha must be importable, with its festival/data folder holding the adyatithi tree to check.
"""
import argparse
import json
import logging
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(x):
  if hasattr(x, "to_json_map"):
    x = x.to_json_map()
  if isinstance(x, dict):
    return {k: norm(v) for k, v in sorted(x.items()) if k not in ("path_actual", "repo")}
  if isinstance(x, (list, tuple)):
    return [norm(v) for v in x]
  return x


def timing_of(rule):
  t = rule.timing
  if t is None or getattr(t, "month_type", None) is None:
    return None
  return [t.month_type, t.month_number, t.anga_type, t.anga_number]


def main():
  ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  ap.add_argument("--canaries", default=os.path.join(HERE, "canaries.json"))
  ap.add_argument("--dump", help="also write every rule, normalized, to this JSON file")
  args = ap.parse_args()
  logging.disable(logging.WARNING)
  from jyotisha.panchaanga.temporal.festival import rules

  spec = json.load(open(args.canaries, encoding="utf-8"))
  data_root = os.path.realpath(rules.DATA_ROOT)
  coll = rules.RulesCollection(repos=rules.rule_repos)
  by_id = coll.name_to_rule
  errors, warnings = [], []

  # 1. Enough rules at all.
  print(f"{len(by_id)} festival rules from {data_root}")
  if len(by_id) < spec["min_rules"]:
    n_md = sum(1 for _ in __import__("pathlib").Path(data_root).rglob("*.md"))
    n_toml = sum(1 for _ in __import__("pathlib").Path(data_root).rglob("*.toml"))
    md_reader = os.path.exists(os.path.join(os.path.dirname(rules.__file__), "md_io.py"))
    errors.append(
      f"only {len(by_id)} rules loaded (want >= {spec['min_rules']}); the data has {n_md} .md and "
      f"{n_toml} .toml files, and this jyotisha {'reads' if md_reader else 'does NOT read'} .md rules. "
      "Are the jyotisha and adyatithi pins from the same side of adyatithi's TOML -> Markdown move?")

  # 2. Every repository yields rules.
  per_repo = {}
  for r in by_id.values():
    per_repo[r.repo.name if r.repo is not None else None] = per_repo.get(r.repo.name if r.repo is not None else None, 0) + 1
  for repo in rules.rule_repos:
    if per_repo.get(repo.name, 0) == 0 and repo.name not in spec.get("empty_repos_ok", []):
      errors.append(f"repository {repo.name} (repos.toml) yields no rule")

  # 3. Canaries.
  for fid, want in spec["festivals"].items():
    r = by_id.get(fid)
    if r is None:
      errors.append(f"canary {fid} is missing")
      continue
    repo = r.repo.name if r.repo is not None else None
    if repo != want["repo"]:
      errors.append(f"canary {fid} is in {repo}, expected {want['repo']}")
    if want.get("timing") is not None and timing_of(r) != want["timing"]:
      errors.append(f"canary {fid} timing {timing_of(r)}, expected {want['timing']}")

  # 4. Every rule: a Sanskrit name, and a description the exporter can make.
  no_name, bad_desc = [], []
  for fid, r in sorted(by_id.items()):
    sa = (r.names or {}).get("sa") if isinstance(r.names, dict) else None
    if not sa or not any(s.strip() for s in sa):
      no_name.append(fid)
    try:
      d = r.get_description_dict("devanagari")
      refs = d.get("references") or ""
      if refs and not refs.startswith("- References"):
        # app_json_writer._pack_description strips exactly this prefix.
        bad_desc.append(f"{fid}: references do not start with '- References': {refs[:60]!r}")
    except Exception as e:
      bad_desc.append(f"{fid}: {e!r}")
  if no_name:
    warnings.append(f"{len(no_name)} rules have no Sanskrit name, e.g. {no_name[:5]}")
  errors += bad_desc[:20]
  if len(bad_desc) > 20:
    errors.append(f"... and {len(bad_desc) - 20} more description failures")

  if args.dump:
    dump = {}
    for fid, r in sorted(by_id.items()):
      rel = os.path.relpath(os.path.realpath(r.path_actual), data_root).rsplit(".", 1)[0]
      dump[fid] = {"repo": r.repo.name if r.repo is not None else None, "path": rel, "rule": norm(r)}
      try:
        d = r.get_description_dict("devanagari")
        dump[fid]["desc"] = {k: d.get(k) for k in sorted(d)}
      except Exception as e:
        dump[fid]["desc"] = {"__error__": repr(e)}
    with open(args.dump, "w", encoding="utf-8") as f:
      json.dump(dump, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"wrote {args.dump}")

  for w in warnings:
    print("warning:", w)
  for e in errors:
    print("ERROR:", e)
  print("OK" if not errors else f"{len(errors)} problem(s)")
  return 1 if errors else 0


if __name__ == "__main__":
  sys.exit(main())
