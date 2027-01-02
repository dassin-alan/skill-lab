import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/skill-package-audit/scripts/skill_lab.py"


class Lab(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name) / "技能 lab"
        subprocess.run([sys.executable, ROOT / "fixtures/generate.py", self.root], check=True)

    def call(self, code, *args):
        proc = subprocess.run([sys.executable, "-X", "utf8", SCRIPT, *args, "--format", "json"],
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout[:100])
        return json.loads(proc.stdout)

    def test_scalar_metadata(self):
        import runpy
        api = runpy.run_path(str(SCRIPT))
        for typ in (">", "|"):
            for end in ("", "+", "-"):
                body = f"---\nname: demo\ndescription: {typ}{end} # block\n  first: one\n  two\n\n---"
                text = api["metadata"](body)["description"]
                self.assertEqual(text, ("first: one two" if typ == ">" else "first: one\ntwo")
                                 + {"": "\n", "-": "", "+": "\n\n"}[end])
        for bad in ("&alias", "[list]", "|-", ">2", '"broken', "ok\nname: again"):
            row = api["metadata"]("---\nname: demo\ndescription: " + bad + "\n---")
            self.assertFalse(row.get("description"))

    def test_two_distinct_folded_descriptions(self):
        folder = self.root.parent / "blocks"
        for key, desc in [("light", "Fit a spectrum"), ("cold", "Freeze a pipeline record")]:
            d = folder / key
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {key}\ndescription: >-\n  {desc}\n---")
        self.assertEqual(self.call(0, "overlap", folder)["pairs"], [])

    def test_matrix(self):
        report = self.call(2, "audit", self.root)
        self.assertEqual(len(report["skills"]), 30)
        self.assertEqual({p["reason"] for p in report["pairs"]},
                         {"duplicate_name", "similar_description"})
        for i, issue in [(4, "missing_reference"), (5, "nonportable_reference"),
                         (6, "missing_dependency"), (7, "absolute_path")]:
            self.assertIn(issue, report["skills"][i]["issues"])

    def test_levels_and_read_only(self):
        def tree():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = tree()
        for num, code, status in [(0, 0, "PASS"), (8, 2, "BLOCKED"), (3, 3, "UNKNOWN")]:
            folder = self.root / f"probe-{num:02}"
            item = self.call(code, "verify", folder, "--trusted-test")["skills"][0]
            self.assertEqual((item["L3"], item["L4"]), (status, "NOT_RUN"))
        self.call(3, "verify", self.root / "probe-08")
        self.assertEqual(tree(), before)

    def test_compare(self):
        other = self.root.parent / "new"
        shutil.copytree(self.root, other)
        (other / "probe-00/SKILL.md").write_text("modified")
        result = self.call(2, "compare", self.root, other)
        self.assertEqual(result["changes"]["modified"], ["probe-00/SKILL.md"])

    def test_missing_and_bad_case(self):
        folder = self.root / "probe-00"
        (folder / "SKILL.md").rename(folder / "entry.md")
        self.assertIn("missing_entry", self.call(2, "verify", folder)["skills"][0]["issues"])

    def test_valid_metadata_and_web_link(self):
        folder = self.root / "probe-00"
        with (folder / "SKILL.md").open("a") as f:
            f.write("[source](https://example.org/)")
        self.call(0, "verify", folder, "--trusted-test")
