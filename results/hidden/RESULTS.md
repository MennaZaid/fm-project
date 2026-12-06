# Hidden test results (run Dec 6, 2026)

Command: `python grade.py fm --sub fm-project --tests <hidden tests>` → **9 / 9 passed, 50 / 50**.

| Case | Cells | Our cut | Reference | Bound (ref + max(1, ⌊0.15·ref⌋)) | Sides | Time |
|---|---|---|---|---|---|---|
| part16 | 16 | **3** | 3 (optimum) | 4 | 8 / 8 | 0.4 s |
| skew55 | 55 | **17** | 17 | 19 | 33 / 22 (band 22–33) | 1.0 s |
| part200 | 200 | **18** | 20 | 23 | 100 / 100 | 3.4 s |
| part16 draw | 16 | valid SVG, all 16 names | | | | |

Public cases in the same run: pass1, pass2 exact; part12 cut 2 (ref 2); part40 cut 5 (ref 5); part12 draw valid.

- skew55: the natural split is unbalanced; the result sits at the band edge (33 / 22) and matches the reference cut.
- part200: 2 cut nets better than the reference.

Files here: `<case>.txt` (input), `<case>.out` (output of `run.py part`), `<case>.svg` (output of `run.py draw`).
Machine: Intel Core i5-1235U, 16 GB, Windows 11, Python 3.13. Times are wall-clock including Python start-up.
