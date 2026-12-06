#!/usr/bin/env python3
"""Produce an offline three-way merge preview for keyed JSON records."""
import argparse
import json
from pathlib import Path
import sys

MISSING = object()


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key: {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def load(path):
    with Path(path).open(encoding="utf-8") as stream:
        collection = json.load(stream, object_pairs_hook=object_pairs,
                               parse_constant=reject_constant)
    if not isinstance(collection, dict) or any(
        not key or not isinstance(record, dict) for key, record in collection.items()
    ):
        raise ValueError(f"{path}: expected an object mapping nonempty IDs to record objects")
    return collection


def equal(a, b):
    if a is MISSING or b is MISSING:
        return a is b
    # Compare JSON, not Python's loose bool/number equality.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(
        b, sort_keys=True, allow_nan=False
    )


def choose(base, left, right):
    if equal(left, right):
        return left, False
    if equal(base, left):
        return right, False
    if equal(base, right):
        return left, False
    return MISSING, True


def display(value):
    return {"present": False} if value is MISSING else {"present": True, "value": value}


def conflict(reason, ident, base, left, right, field=None):
    return {"reason": reason, "id": ident, "field": field,
            **{side: display(value) for side, value in
               (("base", base), ("left", left), ("right", right))}}


def merge(base, left, right):
    records = {}
    problems = []
    for ident in sorted(base.keys() | left.keys() | right.keys()):
        b, l, r = (side.get(ident, MISSING) for side in (base, left, right))
        value, disputed = choose(b, l, r)
        if disputed:
            if l is MISSING or r is MISSING:
                problems.append(conflict("delete-edit", ident, b, l, r))
                continue
            result, start = {}, len(problems)
            original = {} if b is MISSING else b
            for field in sorted(original.keys() | l.keys() | r.keys()):
                bf, lf, rf = (obj.get(field, MISSING) for obj in (original, l, r))
                entry, unresolved = choose(bf, lf, rf)
                if unresolved:
                    problems.append(conflict("field-conflict", ident, bf, lf, rf, field))
                elif entry is not MISSING:
                    result[field] = entry
            if len(problems) != start:
                continue
            value = result
        if value is not MISSING:
            records[ident] = value
    return {"records": records, "conflicts": problems, "complete": not problems}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("base", "left", "right"):
        parser.add_argument(arg, help=f"{arg} snapshot JSON")
    args = parser.parse_args()
    try:
        result = merge(*map(load, (args.base, args.left, args.right)))
        output = json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False)
    except (OSError, ValueError, RecursionError) as ex:
        print(f"record-merge-preview: {ex}", file=sys.stderr)
        return 2
    print(output)
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
