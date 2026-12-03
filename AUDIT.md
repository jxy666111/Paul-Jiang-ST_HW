# Evidence for the extended test suite

The 17 baseline cases are from [repository snapshot be92ae3](https://github.com/jxy666111/Paul-Jiang-ST_HW/tree/be92ae358741dcdae78d68bbdb54713a3663278e). This December 2 extension adds 10 AI-assisted demonstration cases and records a separate independent Windows verification. The student can run the packaged code in their own kernel and cite their own observed results. The historical portfolio mentions 35 acceptance tests and a 64-check length study; neither number identifies a run in this package.

| Record | Tests or observations |
| --- | --- |
| `verification/baseline/` | Independent run of the 17 original cases with the test module in `tests/`. |
| `verification/expanded/` | Independent run of all 27 cases, including R03-I01/I02, R07-T01/T02, R08-T01–T03 and R09-T01–T03. |
| `verification/order-control/` | A deliberate change in an isolated copy of the library places truncation before normalization. The R03 results show which tests detect this change. This is a fault introduced for the experiment. |

The `cases.json` in each acceptance run is the snapshot used for that run. Match a case ID in that snapshot to the same ID in `test_results.json` for the expected value, observed value and verdict. Read `summary.json` for per-metric coverage and tool versions. In `coverage.json`, the per-file executed lines and branch edges can be compared between runs. CLI calls run as child processes; parent-only coverage can omit code exercised there.

To repeat the baseline with its saved input and the full suite with the current input:

```sh
python collect_evidence.py project --cases-file verification/baseline/cases.json --label baseline
python collect_evidence.py project --label expanded
```

For the focused integration run, open `run_integration.ipynb` in Jupyter or run `python run_integration.py`; the recorded seven-case results are in `verification/integration/`.
