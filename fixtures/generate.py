"""Create a new synthetic library. Never merge into an existing directory."""
from pathlib import Path
import sys


def generate(root):
    root.mkdir()
    for i in range(30):
        key = f"probe-{i:02}"
        folder = root / key
        folder.mkdir()
        case = i % 10
        name = f"probe-{i-1:02}" if case == 1 else key
        desc = "Compare two sensor reports" if case in (2, 3) else f"Inspect {key} in one trial"
        body = "---\nname: " + name + "\ndescription: " + desc + "\n---\n"
        if case == 4:
            body += "[Guide](references/lost.md)"
        if case == 5:
            body += "[Asset](../other/data.txt)"
        if case == 6:
            (folder / "requirements.txt").write_text("synthetic-absent-417198\n")
        if case == 7:
            body += "[Script](C:/demo/check.py)"
        if case in (0, 8, 9):
            (folder / "scripts").mkdir()
            path = folder / "scripts/self_test.py"
            path.write_text("raise SystemExit(1)\n" if case == 8 else "assert 2 + 2 == 4\n")
        (folder / "SKILL.md").write_text(body, encoding="utf-8")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
