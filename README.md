# Record Merge Preview

Compare three JSON exports of a catalog or configuration table and see what merges cleanly before changing anything. The command reads files and prints a deterministic report; it does not write back or connect to a service.

## Run

Python 3.8+, standard library only.

```sh
python3 merge_preview.py examples/base.json examples/left.json examples/right.json
python3 -m unittest
```

The demo combines a price correction and a shelf move for the binder. It also shows a delete-versus-stock-update conflict for the pen and divergent price edits for the pad. Because it finds conflicts, the demo intentionally exits 1.

## Input and decisions

Each UTF-8 file is a JSON object with nonempty string record IDs as keys and record objects as values. Duplicate keys are rejected. Independent changes to top-level fields merge. Identical changes converge and a single-side deletion wins over an unchanged record. Different edits to one field, and a deletion against an edit, produce conflicts. Array and nested object values are compared as units; changed nested objects are not recursively merged. A missing value is explicitly distinguishable from JSON null.

Exit 0 means complete; 1 means conflicts and the disputed records are omitted from `records`; 2 means invalid or unreadable input, with no report. Conflict entries include the three values for review, so treat reports as sensitively as the input snapshots. This is a preview, not a database migration or schema validator.
