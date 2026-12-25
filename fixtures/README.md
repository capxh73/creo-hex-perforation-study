# Synthetic test fixtures

| Fixture | New holes | Files |
|---|---:|---|
| [F01-small](F01-small/) | 39 | Before STEP, expected STEP, hole plan and manifest |
| [F02-medium-offset](F02-medium-offset/) | 310 | Before STEP, expected STEP, hole plan and manifest |

Both are independently generated. The fixed STEP/CSV byte hashes are recorded in each manifest. Use [generate.py](generate.py) to recreate the design in a separate directory (the regenerated STEP headers may differ). The exact published files are provided here and in the release bundle.
