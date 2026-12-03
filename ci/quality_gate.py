"""Quality Gate: проверка результатов конвейера по критериям качества.

Критерии:
  QG1 — все тесты пройдены (failures = 0, errors = 0);
  QG2 — покрытие кода тестами не ниже 80 %;
  QG3 — flake8: 0 замечаний;
  QG4 — оценка pylint не ниже 8.0 из 10.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

R = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
MIN_COVERAGE, MIN_PYLINT = 80.0, 8.0

suite = ET.parse(R / "junit.xml").getroot()
suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
tests, failed = int(suite.get("tests")), int(suite.get("failures")) + int(suite.get("errors"))
coverage = float(ET.parse(R / "coverage.xml").getroot().get("line-rate")) * 100
flake = [line for line in (R / "flake8.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
score = float(re.search(r"rated at ([\d.]+)/10", (R / "pylint.txt").read_text(encoding="utf-8")).group(1))

checks = [
    ("QG1 Тесты пройдены", f"{tests - failed}/{tests}", "100 %", failed == 0),
    ("QG2 Покрытие кода", f"{coverage:.1f} %", f">= {MIN_COVERAGE:.0f} %", coverage >= MIN_COVERAGE),
    ("QG3 flake8", f"{len(flake)} замечаний", "0", not flake),
    ("QG4 pylint", f"{score:.2f}/10", f">= {MIN_PYLINT}", score >= MIN_PYLINT),
]
ok = all(c[3] for c in checks)
lines = ["## Quality Gate: " + ("PASSED ✅" if ok else "FAILED ❌"), "",
         "| Критерий | Факт | Порог | Статус |", "|---|---|---|---|"]
lines += [f"| {n} | {v} | {t} | {'✅' if s else '❌'} |" for n, v, t, s in checks]
report = "\n".join(lines)
print(report)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(report + "\n")
sys.exit(0 if ok else 1)
