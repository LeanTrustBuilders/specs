#!/usr/bin/env python3
"""Checks the conformance vectors: dataset structure (stdlib only), the datasets and records against
the JSON Schemas (with `jsonschema`, when installed), the records against evidence-core's
validation, and evidence-core's statuses against expected-status.json."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
V = root / "vectors"
errors = []


def lines(path: Path) -> list[str]:
    """A JSON-lines file's lines: split at "\n" only (`splitlines` also splits inside strings, at
    Unicode line separators)."""
    return [l for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]

for ds, spec in (("fixture-a", "ltb-dataset/2"), ("fixture-b", "ltb-dataset/2"),
                 ("fixture-b-partial", "ltb-dataset/2"), ("fixture-b-closure", "ltb-dataset/2"),
                 ("fixture-bridges", "ltb-dataset/2"), ("fixture-restored", "ltb-dataset/2"),
                 ("fixture-a2", "ltb-dataset/2"), ("fixture-restored-structure", "ltb-dataset/2"),
                 ("fixture-a3", "ltb-dataset/2"), ("fixture-characterized", "ltb-dataset/2")):
    meta = json.loads((V / ds / "meta.json").read_text())
    if meta.get("spec") != spec:
        errors.append(f"{ds}: spec")
    decls = [json.loads(l) for l in lines(V / ds / "decls.jsonl")]
    if [d["id"] for d in decls] != list(range(len(decls))):
        errors.append(f"{ds}: ids are not 0..n-1 in order")
    if meta["counts"]["nodes"] != len(decls):
        errors.append(f"{ds}: counts.nodes")
    seen_upstream = False
    for d in decls:
        if d["scope"] == "upstream":
            seen_upstream = True
        elif seen_upstream:
            errors.append(f"{ds}: project node {d['name']} after an upstream node")
    for e in meta["edges"]:
        data = (V / ds / e["file"]).read_bytes()
        if len(data) != 8 * e["count"]:
            errors.append(f"{ds}: {e['file']} size")
        for k in range(e["count"] if not e["name"].startswith("upstream-") else 0):
            s, t = struct.unpack_from("<ii", data, 8 * k)
            if decls[s]["scope"] != "project":
                errors.append(f"{ds}: edge from upstream node {decls[s]['name']}")
                break
    if set(meta["hasher"]) != {"meaning", "local", "defaults", "content", "property"}:
        errors.append(f"{ds}: hasher is not {{meaning, local, defaults, content, property}}")
    # S2: at most one line per declaration; lines about nodes first, in node order, then the others
    # by name
    ids = {d["name"]: d["id"] for d in decls}
    for f in meta["facets"]:
        rows = [json.loads(line)["decl"] for line in lines(V / ds / f["file"])]
        key = [(0, ids[n], "") if n in ids else (1, 0, n) for n in rows]
        if len(set(rows)) != len(rows):
            errors.append(f"{ds}: facet {f['name']} has two lines about one declaration")
        if key != sorted(key):
            errors.append(f"{ds}: facet {f['name']} is not in S2's order")
        if len(rows) != f["count"]:
            errors.append(f"{ds}: facet {f['name']} count")

try:
    import jsonschema
except ImportError:
    print("jsonschema not installed: skipping the schema check")
else:
    schema = lambda name: json.loads((root / "schemas" / name).read_text())
    for ds in ("fixture-a", "fixture-b", "fixture-b-partial", "fixture-b-closure", "fixture-bridges",
               "fixture-restored", "fixture-a2", "fixture-restored-structure", "fixture-a3", "fixture-characterized"):
        for e in jsonschema.Draft202012Validator(schema("dataset-meta.schema.json")).iter_errors(
                json.loads((V / ds / "meta.json").read_text())):
            errors.append(f"{ds}/meta.json: {e.message}")
        decl = jsonschema.Draft202012Validator(schema("decl.schema.json"))
        for line in lines(V / ds / "decls.jsonl"):
            for e in decl.iter_errors(json.loads(line)):
                errors.append(f"{ds}/decls.jsonl: {e.message}")
    record = jsonschema.Draft202012Validator(schema("evidence-record.schema.json"))
    for line in lines(V / "records.jsonl"):
        for e in record.iter_errors(json.loads(line)):
            errors.append(f"records.jsonl: {e.message}")

try:
    from evidence_core import Dataset, classify
    from evidence_core import bridges as br
    from evidence_core import records as rec
except ImportError:
    print("evidence_core not installed: skipping the status check")
else:
    A = Dataset.load(V / "fixture-a")
    records = rec.load(V / "records.jsonl")
    for r in records:
        for e in rec.validate(r):
            errors.append(f"record {r.get('id')}: {e}")
    # Statuses against version B, and against B extracted without `Fixture.Uses` (unavailable).
    for ds, file in (("fixture-b", "expected-status.json"), ("fixture-b-partial", "expected-status-partial.json")):
        now = Dataset.load(V / ds)
        expected = json.loads((V / file).read_text())
        for r in records:
            if r["kind"] in ("status", "carry"):
                continue
            s = classify(r["subject"], now, old=A)
            want = expected[r["id"]]
            got = {"subject": r["subject"]["name"], "status": s.state,
                   "now": s.decl.name if s.decl else None, "changed": s.changed,
                   "defaultsChanged": s.defaults_changed}
            if got != want:
                errors.append(f"{ds}, record {r['id']}: expected {want}, got {got}")

    # Carries against the bridges datasets at C: by the bridge of a goal on the declaration
    # (fixture-bridges: one valid, one citing `double`'s bridge for `triple`), and restored
    # (fixture-restored: `double_triple` carried through `double`'s bridge, `eq`; and of
    # test/fixture-structure, fixture-restored-structure: `dblTwice` through `Doubler`'s, `up-to`; of
    # test/fixture-characterized: by characterizations, one with a bridge, and one whose rewritten
    # definition is not characterized by the same property).
    bridges = Dataset.load(V / "fixture-bridges")
    restored = {"test/fixture": Dataset.load(V / "fixture-restored"),
                "test/fixture-structure": Dataset.load(V / "fixture-restored-structure"),
                "test/fixture-characterized": Dataset.load(V / "fixture-characterized")}
    expected = json.loads((V / "expected-carries.json").read_text())
    by_id = {r["id"]: r for r in records}
    for r in records:
        if r["kind"] == "carry":
            ds = bridges if "theorem" in r["via"] else restored[r["via"]["repo"]]
            valid = not br.verify_carry(r, by_id[r["target"]]["subject"], ds)
            if expected[r["id"]] != {"target": r["target"], "valid": valid}:
                errors.append(f"carry {r['id']}: expected {expected[r['id']]}, got valid={valid}")

    # What certifies a characterized definition is in the dataset of the earlier version: the property
    # hash, and the meaning hash the definition keeps.
    was = {(row["of"], row["meaning"], row["property"])
           for row in map(json.loads, lines(V / "fixture-a3" / "facets" / "characterization.property.jsonl"))}
    for row in map(json.loads, lines(V / "fixture-characterized" / "facets" / "bridge.restored.jsonl")):
        for c in row["characterizations"]:
            if (c["of"], c["oldHash"], c["property"]) not in was:
                errors.append(f"fixture-characterized: {c['theorem']} certifies nothing fixture-a3 characterizes")

for e in errors:
    print(f"FAIL: {e}")
print("ok" if not errors else f"{len(errors)} failures")
sys.exit(1 if errors else 0)
