"""Run the five R03 tests against a temporary copy with an intentionally moved call."""
import difflib
import json
import os
from datetime import datetime, timezone
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

def main():
    repo = Path(__file__).resolve().parents[2]
    if version("python-slugify") != "8.0.4":
        raise RuntimeError("The order control requires python-slugify 8.0.4.")
    original = Path(find_spec("slugify").origin).parent
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = repo / "evidence" / ("order-control-" + stamp)
    output.mkdir(parents=True)
    rows = json.loads((repo / "cases.json").read_text(encoding="utf-8"))
    group = [r for r in rows if r["requirement_id"] == "R03"]
    snapshot = output / "cases.json"
    snapshot.write_text(json.dumps(group, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="slugify-order-") as tmp:
        package = Path(tmp) / "slugify"
        shutil.copytree(original, package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        source = package / "slugify.py"
        before = source.read_text(encoding="utf-8")
        block = (
            "    # smart truncate if requested\n"
            "    if max_length > 0:\n"
            "        text = smart_truncate(text, max_length, word_boundary, DEFAULT_SEPARATOR, save_order)\n\n"
        )
        anchor = "    # user-specific replacements\n"
        if before.count(block) != 1 or before.count(anchor) != 1:
            raise RuntimeError("The pinned source does not match the control edit.")
        after = before.replace(block, "").replace(anchor, block + anchor)
        source.write_text(after, encoding="utf-8")
        (output / "change.diff").write_text("".join(difflib.unified_diff(
            before.splitlines(keepends=True), after.splitlines(keepends=True),
            fromfile="release/slugify/slugify.py", tofile="control/slugify/slugify.py",
        )), encoding="utf-8")
        env = os.environ.copy()
        env["PYTHONPATH"] = tmp + os.pathsep + env.get("PYTHONPATH", "")
        env["ST_CASES_FILE"] = str(snapshot)
        env["PYTHONIOENCODING"] = "utf-8"
        probe = subprocess.check_output(
            [sys.executable, "-c", "import slugify; print(slugify.__file__)"],
            cwd=repo, env=env, encoding="utf-8",
        )
        if Path(probe.strip()).resolve().parent != package.resolve():
            raise RuntimeError("Could not activate the isolated package copy.")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests", "-q", "--tb=short",
             "-o", "junit_family=xunit1", "--junitxml=" + str(output / "pytest.xml")],
            cwd=repo, env=env, capture_output=True, encoding="utf-8", errors="replace",
        )
    (output / "pytest.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    records = []
    for case in ElementTree.parse(output / "pytest.xml").getroot().iter("testcase"):
        props = {p.get("name"): p.get("value") for p in case.findall("./properties/property")}
        record = {"case_id": props.get("case_id", case.get("name")),
                  "outcome": "failed" if case.find("failure") is not None else "passed"}
        for k in ("actual","expected"):
            if k in props:
                record[k] = json.loads(props[k])
        records.append(record)
    failed = [r["case_id"] for r in records if r["outcome"] == "failed"]
    (output / "outcomes.json").write_text(json.dumps(
        {"python_slugify": version("python-slugify"), "pytest_exit_code": result.returncode,
         "failed_cases": failed, "results":records}, indent=2) + "\n", encoding="utf-8")
    print(f"Controlled order change: {len(records)} evaluated, failed IDs = {failed}.")
    print(f"Evidence saved to {output}")
    if result.returncode != 1 or len(records) != len(group) or failed != ["R03-I02"]:
        raise RuntimeError("The order control did not produce the reference result.")

if __name__ == "__main__":
    main()

