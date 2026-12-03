"""Уведомление о результатах тестов: аннотации GitHub и сводка (Job Summary)."""
import os
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1] if len(sys.argv) > 1 else "reports/junit.xml").getroot()
suite = root if root.tag == "testsuite" else root.find("testsuite")
cases = suite.findall("testcase")
bad = [(c, c.find("failure") if c.find("failure") is not None else c.find("error")) for c in cases]
bad = [(c, f) for c, f in bad if f is not None]

for case, fail in bad:
    path = case.get("classname").replace(".", "/") + ".py"
    msg = (fail.get("message") or "").replace("\n", " ")[:300]
    print(f"::error file={path},line={case.get('line', 1)},title=FAILED {case.get('name')}::{msg}")

summary = [f"## Тесты: {len(cases) - len(bad)} из {len(cases)} пройдено " + ("✅" if not bad else "❌")]
summary += [f"- ❌ `{c.get('classname')}::{c.get('name')}` — {(f.get('message') or '')[:200]}" for c, f in bad]
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
        fh.write("\n".join(summary) + "\n")
print("\n".join(summary))
