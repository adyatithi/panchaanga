#!/usr/bin/env python3
"""Compare two check_rules.py --dump files: what moving a jyotisha or adyatithi pin changes in the
festival rules, field by field.

  python3 tools/adyatithi_check/diff_rules.py OLD.json NEW.json [--show N] [--strict] [--markdown]

Text is compared with trailing whitespace and Unicode normalization (NFC) ignored, since the
TOML -> Markdown move changed both without changing any meaning.

Exits 1 with --strict when a rule disappeared, or changed repository or timing: the changes that
move or drop a festival in the app. Text changes (descriptions, shlokas, references, names) are
listed but do not fail: they are expected as adyatithi is edited, and are for a person to read.
"""
import argparse
import collections
import json
import sys
import unicodedata

STRUCTURAL = ("repo", "path", "rule.timing")


def _norm(v):
  if isinstance(v, str):
    v = unicodedata.normalize("NFC", v)
    return "\n".join(line.rstrip() for line in v.strip().splitlines())
  if isinstance(v, list):
    return [_norm(x) for x in v]
  if v == "":
    return None
  return v


def flat(d, pre=""):
  out = {}
  if isinstance(d, dict):
    for k, v in d.items():
      out.update(flat(v, f"{pre}.{k}" if pre else k))
  else:
    v = _norm(d)
    if v not in (None, [], ""):
      out[pre] = v
  return out


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("old")
  ap.add_argument("new")
  ap.add_argument("--show", type=int, default=3)
  ap.add_argument("--strict", action="store_true")
  ap.add_argument("--markdown", action="store_true", help="GitHub job-summary friendly output")
  args = ap.parse_args()
  a, b = (json.load(open(p, encoding="utf-8")) for p in (args.old, args.new))
  gone, added = sorted(set(a) - set(b)), sorted(set(b) - set(a))
  fields = collections.defaultdict(list)
  examples = collections.defaultdict(list)
  for fid in sorted(set(a) & set(b)):
    fa, fb = flat(a[fid]), flat(b[fid])
    for k in sorted(set(fa) | set(fb)):
      if fa.get(k) != fb.get(k):
        fields[k].append(fid)
        if len(examples[k]) < args.show:
          examples[k].append((fid, fa.get(k), fb.get(k)))
  structural = {k: v for k, v in fields.items() if k.startswith(STRUCTURAL)}

  p = print
  h = "### " if args.markdown else "== "
  p(f"{h}adyatithi rules: {len(a)} -> {len(b)}  (removed {len(gone)}, added {len(added)})")
  if gone:
    p(f"\nRemoved ({len(gone)}): " + ", ".join(gone[:60]) + (" ..." if len(gone) > 60 else ""))
  if added:
    p(f"\nAdded ({len(added)}): " + ", ".join(added[:60]) + (" ..." if len(added) > 60 else ""))
  p(f"\n{h}Changed fields (rules affected)")
  for k, ids in sorted(fields.items(), key=lambda kv: -len(kv[1])):
    mark = "  <-- moves festivals" if k in structural else ""
    p(f"- {len(ids):5d}  {k}{mark}")
  for k, ids in sorted(structural.items(), key=lambda kv: -len(kv[1])):
    p(f"\n{h}{k}: " + ", ".join(ids[:40]) + (" ..." if len(ids) > 40 else ""))
  if args.show:
    p(f"\n{h}Examples")
    for k, ids in sorted(fields.items(), key=lambda kv: -len(kv[1])):
      for fid, va, vb in examples[k]:
        p(f"- {k} [{fid}]\n    old: {str(va)[:200]!r}\n    new: {str(vb)[:200]!r}")
  bad = bool(gone or structural)
  if args.strict and bad:
    p(f"\nFAIL: {len(gone)} rule(s) removed, {sum(len(v) for v in structural.values())} repository/path/timing change(s).")
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main())
