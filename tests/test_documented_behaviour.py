"""Execute the configured tests for the Python API and CLI."""

import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest
from slugify import slugify, smart_truncate


DEFAULT_CASE_FILE = Path(__file__).resolve().parents[1] / "cases.json"
CASE_FILE = Path(os.environ.get("ST_CASES_FILE", str(DEFAULT_CASE_FILE)))
REQUIRED_KEYS = {"id", "requirement_id", "technique", "expected", "reason"}
FUNCTIONS = {"slugify": slugify, "smart_truncate": smart_truncate}


def validate_input(row, index):
    interface = row.get("interface", "slugify")
    if interface == "cli":
        args = row.get("args")
        expected = row["expected"]
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            raise ValueError(f"Case {index}: CLI args must be a list of strings")
        if not isinstance(expected, dict):
            raise ValueError(f"Case {index}: CLI expected must be an object")
        if type(expected.get("exit_code")) is not int or not isinstance(expected.get("stdout"), str):
            raise ValueError(f"Case {index}: supply an integer exit_code and string stdout")
        if "stderr_contains" in expected and not isinstance(expected["stderr_contains"], str):
            raise ValueError(f"Case {index}: stderr_contains must be a string")
    elif interface in FUNCTIONS or interface == "traced_slugify":
        if not isinstance(row.get("text"), str):
            raise ValueError(f"Case {index}: text must be a string")
        options = row.get("options", {})
        if not isinstance(options, dict) or {"text", "string"} & options.keys():
            raise ValueError(f"Case {index}: options must be an object without the main input")
        expected = row["expected"]
        if interface == "traced_slugify":
            if not isinstance(expected, dict) or set(expected) != {"slug", "helper_inputs"}:
                raise ValueError(f"Case {index}: expected must contain slug and helper_inputs")
            inputs = expected["helper_inputs"]
            if not isinstance(expected["slug"], str):
                raise ValueError(f"Case {index}: expected slug must be a string")
            if not isinstance(inputs, list) or not all(isinstance(value, str) for value in inputs):
                raise ValueError(f"Case {index}: helper_inputs must be a list of strings")
        elif not isinstance(expected, str):
            raise ValueError(f"Case {index}: expected must be a string")
    else:
        raise ValueError(f"Case {index}: unknown interface {interface!r}")


def load_cases():
    rows = json.loads(CASE_FILE.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{CASE_FILE} must contain a nonempty JSON array of test cases.")
    cases = []
    used_ids = set()
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or not REQUIRED_KEYS.issubset(row):
            raise ValueError(f"Case {index} needs these fields: {sorted(REQUIRED_KEYS)}")
        for field in ("id", "requirement_id", "technique", "reason"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(f"Case {index}: {field} must be a nonempty string")
        if row["id"] in used_ids:
            raise ValueError(f"Duplicate case ID: {row['id']}")
        validate_input(row, index)
        used_ids.add(row["id"])
        cases.append(pytest.param(row, id=row["id"]))
    return cases


def run_cli(args):
    result = subprocess.run(
        [sys.executable, "-m", "slugify", *args],
        capture_output=True, text=True, encoding="utf-8", timeout=15, check=False,
    )
    return {"exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}


def run_with_truncation_trace(text, options):
    helper_inputs = []

    def observe_truncation(string, *args, **kwargs):
        helper_inputs.append(string)
        return smart_truncate(string, *args, **kwargs)

    # Patch the name used by slugify while retaining the real helper above.
    module = sys.modules[slugify.__module__]
    with patch.object(module, "smart_truncate", observe_truncation):
        slug = slugify(text, **options)
    return {"slug": slug, "helper_inputs": helper_inputs}


@pytest.mark.parametrize("case", load_cases())
def test_documented_behaviour(case, record_property):
    interface = case.get("interface", "slugify")
    expected = case["expected"]
    record_property("case_id", case["id"])
    record_property("requirement_id", case["requirement_id"])
    record_property("technique", case["technique"])
    record_property("interface", interface)
    record_property("expected", json.dumps(expected, ensure_ascii=True))

    if interface == "cli":
        actual = run_cli(case["args"])
    elif interface == "traced_slugify":
        actual = run_with_truncation_trace(case["text"], case.get("options", {}))
    else:
        actual = FUNCTIONS[interface](case["text"], **case.get("options", {}))
    record_property("actual", json.dumps(actual, ensure_ascii=True))

    if interface == "cli":
        assert actual["exit_code"] == expected["exit_code"]
        assert actual["stdout"] == expected["stdout"]
        if "stderr_contains" in expected:
            assert expected["stderr_contains"] in actual["stderr"]
    else:
        assert actual == expected
