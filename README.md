# python-slugify integration and feature tests

This project tests `python-slugify` 8.0.4 with `text-unidecode` 1.3. It includes the 17 cases from repository snapshot `be92ae3` and 10 demonstration cases. The new cases exercise the handoff from normalization to truncation, HTML entity decoding, Unicode normalization and the order of replacements and stopword filtering. All expectations are specified in `cases.json` before the test runs.

## Run in Jupyter

Extract the full folder. Open `run_local_tests.ipynb` in that folder with a Python kernel. Run the setup cells and the selected requirement cell. Change `requirement = "R03"` to another ID from R01 to R09 to run that group. The final cell runs all 27 cases and prints the path to the evidence directory.

To change an example, edit its entry in `cases.json`. Set the input and options, write the expected result according to the behavior you want to check, save the file, and rerun the selected requirement cell. The input, expected output and actual output are printed in English. The R03 trace cases also show `helper_inputs`, the strings observed at the input of `smart_truncate`. An empty list means no call was observed.

## Run in a terminal

From the project directory, with a clean Python environment active:

```sh
python -m pip install -r requirements.txt
python run_requirement.py --list
python run_requirement.py R03
python run_requirement.py R09
python collect_evidence.py project --label expanded
```

`python -m pytest -q` also runs the complete test suite. For each collector run, `evidence/` contains the exact input snapshot, `test_results.json`, `pytest.xml`, `coverage.json`, the pytest log and a summary. `AUDIT.md` indexes the independent verification included with this package.

## What the additional cases check

| Requirement | Input and comparison | What a failure can show |
| --- | --- | --- |
| R03, I01/I02 | `A!!! B C`, unlimited vs. cap 3 | The unlimited path should produce `a-b-c` without calling the truncation helper in 8.0.4. At cap 3 the real helper should receive `a-b-c` and the public API should return `a-b`. Truncating the raw title first would give `a`. The helper trace is specific to this version's implementation. |
| R07, T01/T02 | `Rock &amp; Roll`, entity decoding on vs. off | HTML decoding changes what the subsequent punctuation cleanup sees. The word `amp` survives only when decoding is off. |
| R08, T01–T03 | `Café déjà`, ASCII vs. Unicode output, precomposed vs. decomposed accent marks | Accents should disappear in the ASCII case and survive in the Unicode cases; two canonically equivalent spellings should converge on `café-déjà`. |
| R09, T01–T03 | `VIP Fox Run`, cap 3, vary `VIP` → `THE` and the stopword `the` | The three expected slugs are `vip`, `the` and `fox`. The last case distinguishes filtering the replacement before truncation from spending the length budget on the removed token. |

Case reasons document the basis for each expectation. The options and public examples are described in the [8.0.4 release documentation](https://pypi.org/project/python-slugify/8.0.4/).

For the focused integration run, open `run_integration.ipynb` in Jupyter or run `python run_integration.py`; the recorded seven-case results are in `verification/integration/`.
