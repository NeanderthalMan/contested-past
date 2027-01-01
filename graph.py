#!/usr/bin/env python3
"""Query the claims graph. Standard library only.

  graph.py check                     validate the data files
  graph.py show P-ID [--as-of YEAR]  what a proposition rests on
  graph.py todo                      claims whose evidence is still to be filled in
  graph.py fragile P-ID [--as-of YEAR]  what is left after removing each piece of evidence
Add --data DIR to read another data directory.
"""
import argparse
import json
import pathlib
import sys

KINDS = ("sources", "evidence", "propositions", "claims")
STANCES = ("supports", "disputes")
BASES = ("title", "abstract", "editor", "full")


def load(directory):
    directory = pathlib.Path(directory)
    g = {k: json.loads((directory / f"{k}.json").read_text()) for k in KINDS}
    for extra in ("questions", "topics"):
        path = directory / f"{extra}.json"
        g[extra] = json.loads(path.read_text()) if path.exists() else []
    return g


def check(g):
    errors, ids = [], {}
    for kind in (*KINDS, "questions", "topics"):
        for row in g.get(kind, []):
            if row["id"] in ids:
                errors.append(f"{row['id']}: duplicate id")
            ids[row["id"]] = kind

    def need(owner, ref, *kinds):
        if ids.get(ref) not in kinds:
            errors.append(f"{owner}: {ref!r} is not a known id in {' or '.join(kinds)}")

    for s in g["sources"]:
        if not isinstance(s.get("year"), int):
            errors.append(f"{s['id']}: year must be a whole number")
    for e in g["evidence"]:
        if not e.get("lineage"):
            errors.append(f"{e['id']}: lineage is missing")
        for d in e.get("depends_on", []):
            need(e["id"], d, "evidence")
        for q in e.get("bears_on", []):
            need(e["id"], q, "propositions")
    for p in g["propositions"]:
        for q in p.get("implies", []):
            need(p["id"], q, "propositions")
    for c in g["claims"]:
        need(c["id"], c.get("source"), "sources")
        if c.get("basis") not in BASES:
            errors.append(f"{c['id']}: basis must be one of {BASES}")
        elif c["basis"] != "full" and not c.get("evidence_needed"):
            errors.append(f"{c['id']}: a summary claim must say what evidence_needed is")
        need(c["id"], c.get("target"), "propositions", "evidence")
        if c.get("stance") not in STANCES:
            errors.append(f"{c['id']}: stance must be one of {STANCES}")
        for field in ("quote", "locator"):
            if not c.get(field):
                errors.append(f"{c['id']}: {field} is missing")
        for e in c.get("using", []):
            need(c["id"], e, "evidence")
    for t in g.get("topics", []):
        need(t["id"], t.get("main"), "propositions")
    for p in g["propositions"]:
        if g.get("topics"):
            need(p["id"], p.get("topic"), "topics")
    for q in g.get("questions", []):
        need(q["id"], q.get("about"), "propositions")
        for c in q.get("claims", []):
            need(q["id"], c, "claims")
    for p in g["propositions"]:
        for age in (p.get("age"), p.get("rival_age")):
            if age:
                need(p["id"], age.get("claim"), "claims")
    return errors


def visible(g, as_of):
    years = {s["id"]: s["year"] for s in g["sources"]}
    return [c for c in g["claims"] if as_of is None or years[c["source"]] <= as_of]


def fallen(g, removed):
    """The removed evidence plus everything that depends on it, directly or not."""
    gone = {removed} if removed else set()
    while True:
        more = {e["id"] for e in g["evidence"]
                if e["id"] not in gone and gone & set(e.get("depends_on", []))}
        if not more:
            return gone
        gone |= more


def targets(g, prop, stance):
    """Propositions whose claims bear on prop.

    Support for one early site supports the general case. Doubt about one site
    only removes support, so it is not evidence against the general case.
    """
    found = {prop}
    while stance == "supports":
        more = {p["id"] for p in g["propositions"]
                if p["id"] not in found and found & set(p.get("implies", []))}
        if not more:
            break
        found |= more
    return found


def pending(g, as_of=None):
    """Claims known only from a summary, or with evidence still to be filled in."""
    return [c for c in visible(g, as_of) if c.get("evidence_needed")]


def challenges(g, prop, as_of=None):
    """Disputes aimed at evidence that bears on prop, counted as a line or not."""
    aims = targets(g, prop, "supports")
    near = {e["id"] for e in g["evidence"] if aims & set(e.get("bears_on", []))}
    return [c for c in visible(g, as_of)
            if c["target"] in near and c["stance"] == "disputes"]


def lines(g, prop, stance, as_of=None, removed=None):
    """Independent lines of evidence on one side: {lineage: [evidence ids]}."""
    gone = fallen(g, removed)
    lineage = {e["id"]: e["lineage"] for e in g["evidence"]}
    out = {}
    aims = targets(g, prop, stance)
    for c in visible(g, as_of):
        if c["target"] in aims and c["stance"] == stance:
            for e in c.get("using", []):
                if e not in gone:
                    out.setdefault(lineage[e], set()).add(e)
    return {k: sorted(v) for k, v in sorted(out.items())}


def disputes(g, evidence, as_of=None):
    return [c for c in visible(g, as_of)
            if c["target"] == evidence and c["stance"] == "disputes"]


def fragile(g, prop, as_of=None):
    """(evidence removed, lines left for, lines left against), most damaging first."""
    base = [lines(g, prop, s, as_of) for s in STANCES]
    used = {e for side in base for ids in side.values() for e in ids}
    used |= {d for e in g["evidence"] for d in e.get("depends_on", [])
             if fallen(g, d) & used}
    rows = [(e, *(len(lines(g, prop, s, as_of, e)) for s in STANCES)) for e in used]
    total = sum(map(len, base))
    return sorted(rows, key=lambda r: (-(total - r[1] - r[2]), r[0]))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("check", "show", "fragile", "todo"))
    p.add_argument("proposition", nargs="?")
    p.add_argument("--as-of", type=int)
    p.add_argument("--data", default=pathlib.Path(__file__).parent / "data")
    a = p.parse_args(argv)
    g = load(a.data)
    errors = check(g)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if a.command == "check":
        print("ok: " + ", ".join(f"{len(g[k])} {k}" for k in KINDS))
        return 0
    if a.command == "todo":
        for c in pending(g, a.as_of):
            print(f"{c['id']} ({c['basis']}): {c['evidence_needed']}")
        return 0
    if a.proposition not in {r["id"] for r in g["propositions"]}:
        p.error("give a known proposition id")
    if a.command == "show":
        for s in STANCES:
            print(s)
            for name, ids in lines(g, a.proposition, s, a.as_of).items():
                print(f"  {name}")
                for e in ids:
                    against = [c["source"] for c in disputes(g, e, a.as_of)]
                    print(f"    {e}" + (f"  disputed by {', '.join(against)}" if against else ""))
        print("challenges to particular evidence")
        for c in challenges(g, a.proposition, a.as_of):
            print(f"  {c['source']} disputes {c['target']}")
        print("not counted above: evidence still to be filled in")
        for c in pending(g, a.as_of):
            if c["target"] in targets(g, a.proposition, "supports"):
                print(f"  {c['source']} ({c['basis']}) {c['stance']} {c['target']}")
    else:
        print("removed  lines left supporting  lines left disputing")
        for e, yes, no in fragile(g, a.proposition, a.as_of):
            print(f"{e}  {yes}  {no}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
