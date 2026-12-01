# python-slugify tests

This project tests the Python API and command-line interface of `python-slugify` 8.0.4. The suite covers normalisation, case and separators, truncation, CLI argument handling, and stopword removal.

## Setup

From the repository root, use a clean Python environment and install the dependencies.

```sh
python -m pip install -r requirements.txt
```

## Run the tests

```sh
python -m pytest -q
python run_requirement.py --list
python run_requirement.py R05
python collect_evidence.py project
```

The first command runs the full suite. The requirement runner runs one group from R01 to R06. Add `--verbose` to display the full pytest and coverage output for that group.

To run in Jupyter, open `run_local_tests.ipynb` from the repository root, select a kernel with the project dependencies installed, and run the notebook.

The requirement runner and evidence collector save a separate directory under `evidence/` for each run. It contains the inputs, expected and actual results, pytest logs, JUnit XML, and coverage data. The case definitions are in `cases.json`.
