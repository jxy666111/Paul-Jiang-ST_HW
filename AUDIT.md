# Portfolio evidence index

**System under test:** `python-slugify` 8.0.4, using `text-unidecode` 1.3.  
**Repository snapshot checked:** `94210e16c0dcd797fd2427268162ee889cbd24d9`.

## Repository baseline

The root `cases.json` contains 17 cases for R01–R06. These are the baseline cases referenced in the Portfolio. `requirement_menu.json` identifies the requirement groups, and `requirements.txt` specifies the runtime and test dependencies.

| Portfolio topic | Case IDs in `cases.json` | What to inspect |
| --- | --- | --- |
| LO1–LO3: Default normalisation and option combinations | R01-T01 to R01-T04, R02-T01 to R02-T04 | Input classes, the four case/separator combinations, and the expected strings |
| LO1–LO4: Length and whole-word boundaries | R03-T01 to R03-T03, R04-T01 to R04-T03 | The R03 baseline at limits 6, 7 and 8, and the direct helper checks for whole-word truncation |
| LO2–LO3: CLI and stopwords | R05-T01 to R05-T02, R06-T01 | CLI exit status and streams, and the stopword removal result |

## Reproduce the baseline

Run the following from the repository root in a clean Python environment. The runner expects the test module at `tests/test_documented_behaviour.py`. If it is still at the repository root, move that same file into `tests/` first.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python collect_evidence.py project --label audit-baseline
python run_requirement.py R03 --verbose
```

The layout-only correction was checked on Windows. The full baseline run passed 17 cases. The evidence collector prints the run location under `evidence/project-audit-baseline-*/`. The requirement runner saves a separate R03 run under `evidence/project-R03-preset-*/`.

| Run artifact | Use |
| --- | --- |
| `cases.json` | Input and expected-output snapshot for that run |
| `test_results.json` | Case IDs, expected and actual outputs, and test outcomes |
| `pytest.xml`, `pytest.log` | Test runner records and diagnostics |
| `coverage.json`, `summary.json` | Statement and branch measurements, package versions, test counts and exit codes |

## Companion evidence referenced in the Portfolio

The 35-case suite and the length study require their own recorded runs. The following items are referenced in the Portfolio and were absent from the repository snapshot checked above.

| Portfolio reference | Supporting records to supply |
| --- | --- |
| LO3, Table 3a and acceptance summary | `portfolio_results.csv`, the 35-case input snapshot and run artifacts, and the separate failed-control record for R03-T05 |
| LO3, Table 3b and LO4.1 | `max_length_demo.ipynb` and its saved output for the 64 checks across 16 limits, including the adjacent-cap comparisons |
| LO4, Table 4 | `portfolio_r03_comparison.csv` plus the baseline and follow-up case snapshots and their respective `coverage.json` files |
| LO5.1 | `portfolio/review.md` and the inspected release sources under `portfolio/release/` |
| LO5.2–LO5.4 | `.github/workflows/portfolio.yml` or the proposed workflow file, plus the local pass and failure records cited in LO5.4 |

Keep the run records for the baseline, the full acceptance suite and the failed control in their own directories so each reported result can be matched to the input snapshot used in that run.
