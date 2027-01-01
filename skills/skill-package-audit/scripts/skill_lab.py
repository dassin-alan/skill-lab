"""Inventory a selected skills directory. Only an explicit trusted test can run code."""
import argparse
from difflib import SequenceMatcher
import hashlib
import html
from itertools import combinations
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote

SAFE_DIRS = {"scripts", "references", "assets", "agents"}
EXIT = {"PASS": 0, "REVIEW": 1, "UNKNOWN": 3, "BLOCKED": 2}


def level(values):
    return max(values, key=list(EXIT).index, default="PASS")


def link(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def files(folder, root, problems):
    for f in sorted(folder.iterdir()):
        if f.name.startswith(".") or f.name in ("__pycache__", "node_modules"):
            continue
        if link(f):
            problems.add("linked_path")
        elif f.is_dir():
            if folder != root or f.name in SAFE_DIRS:
                yield from files(f, root, problems)
        elif f.is_file() and f.name.lower() not in {"credentials.json", "secrets.json"}:
            if folder == root and f.name not in {"SKILL.md", "requirements.txt", "LICENSE"}:
                continue
            if f.stat().st_size > 8_000_000:
                problems.add("oversize")
            else:
                yield f


def metadata(body):
    lines = body.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return {}
    info = {}
    for line in lines[1:lines.index("---", 1)]:
        key, _, val = line.partition(":")
        if key in ("name", "description"):
            if key in info:
                return {}
            info[key] = val.strip().strip("'\"")
    return info


def portable(path, available, problems):
    path = unquote(path.partition("#")[0])
    if not path or path.startswith(("https://", "http://", "mailto:")):
        return
    if path.startswith(("/", "~")) or "\\" in path or ":" in path or ".." in path.split("/"):
        problems.add("nonportable_reference")
    elif path.removeprefix("./") not in available:
        problems.add("missing_reference")


def inspect(root):
    errors = set()
    if link(root) or not root.is_dir():
        raise ValueError("Choose an ordinary skill directory")
    index = {f.relative_to(root).as_posix(): f for f in files(root, root, errors)}
    paths = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in index.items()}
    body = index["SKILL.md"].read_text("utf-8-sig") if "SKILL.md" in index else ""
    fm = metadata(body)
    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not body:
        errors.add("missing_entry")
    if name != root.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.add("name_mismatch")
    if not desc or desc in ("|", ">"):
        errors.add("missing_or_multiline_description")
    l1 = "BLOCKED" if errors else "PASS"
    if re.search(r"(?:(?<![A-Za-z])[A-Za-z]:[/\\]|/(?:home|Users|opt)/|~[/\\])", body):
        errors.add("absolute_path")
    for ref in re.findall(r"\]\(([^)]+)\)", body):
        portable(ref, paths, errors)
    for ref in re.findall(r"`((?:scripts|assets|references)/[^`\n ]+)`", body):
        portable(ref, paths, errors)
    if "requirements.txt" in index:
        for line in index["requirements.txt"].read_text("utf-8").splitlines():
            pkg = re.split("[<>=!~; ]", line.strip())[0]
            if not pkg or pkg.startswith("#"):
                continue
            from importlib.metadata import version, PackageNotFoundError
            try:
                version(pkg)
            except PackageNotFoundError:
                errors.add("missing_dependency")
    return dict(folder=root.name, name=name, description=desc, files=paths,
                issues=sorted(errors), L1=l1, L2="BLOCKED" if errors else "PASS",
                L3="NOT_RUN", L4="NOT_RUN")


def verify(root, row, trusted):
    if row["issues"]:
        return
    if not trusted or "scripts/self_test.py" not in row["files"]:
        row["L3"] = "UNKNOWN"
        return
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / root.name
        for rel, expected in row["files"].items():
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, dst)
            if hashlib.sha256(dst.read_bytes()).hexdigest() != expected:
                raise ValueError("File changed during copy")
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        env.update(HOME=tmp, USERPROFILE=tmp, TEMP=tmp, TMP=tmp)
        try:
            proc = subprocess.run([sys.executable, "-I", "-B", "scripts/self_test.py"],
                                  cwd=target, env=env, timeout=10, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            row["L3"] = "PASS" if proc.returncode == 0 else "BLOCKED"
        except subprocess.TimeoutExpired:
            row["L3"] = "UNKNOWN"


def catalog(root):
    if link(root) or not root.is_dir():
        raise ValueError("Invalid library")
    items = [inspect(p) for p in sorted(root.iterdir()) if not p.name.startswith(".")
             and (p.is_dir() or link(p))]
    if not items:
        raise ValueError("Empty library")
    return items


def overlap(items):
    pairs = []
    for a, b in combinations(items, 2):
        left, right = [re.sub(r"\s+", " ", r["description"].casefold()) for r in (a, b)]
        same = a["name"] and a["name"] == b["name"]
        score = SequenceMatcher(None, left, right).ratio() if left and right else 0
        if same or score >= .85:
            pairs.append(dict(a=a["folder"], b=b["folder"], score=round(score, 3),
                              reason="duplicate_name" if same else "similar_description"))
    return pairs


def compare(old, new):
    a, b = [{(r["folder"] + "/" + k): v for r in group for k, v in r["files"].items()}
            for group in (old, new)]
    return {"added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()),
            "modified": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inventory", "audit", "overlap", "compare", "verify"])
    parser.add_argument("root", type=Path)
    parser.add_argument("after", nargs="?", type=Path)
    parser.add_argument("--trusted-test", action="store_true", help="Run a reviewed self_test.py copy")
    parser.add_argument("--format", choices=["md", "json", "html"], default="md")
    args = parser.parse_args(argv)
    if bool(args.after) != (args.command == "compare"):
        parser.error("Only compare takes a second directory")
    try:
        if args.command == "verify":
            items = [inspect(args.root)]
            verify(args.root, items[0], args.trusted_test)
        else:
            items = catalog(args.root)
        flags = [r["L2"] for r in items] + [r["L3"] for r in items if r["L3"] != "NOT_RUN"]
        details = {}
        if args.command in ("audit", "overlap"):
            details["pairs"] = overlap(items)
            if details["pairs"]:
                flags.append("REVIEW")
        if args.after:
            updated = catalog(args.after)
            flags.extend(r["L2"] for r in updated)
            details["changes"] = compare(items, updated)
            if any(details["changes"].values()):
                flags.append("REVIEW")
        report = dict(status=level(flags), skills=items, **details)
    except (ValueError, OSError) as exc:
        report = dict(status="BLOCKED", skills=[], error=type(exc).__name__)
    if args.format == "json":
        print(json.dumps(report, sort_keys=True))
    else:
        lines = ["# Skill Lab · " + report["status"]]
        for row in report["skills"]:
            stages = " ".join(k + "=" + row[k] for k in ("L1", "L2", "L3", "L4"))
            lines.append("- " + row["folder"] + " " + stages + " " + ", ".join(row["issues"]))
        for k in ("changes", "pairs", "error"):
            if k in report:
                lines.append(k + " " + json.dumps(report[k]))
        text = "\n".join(lines)
        print("<!doctype html><meta charset=utf-8><title>Skill Lab</title><pre>" +
              html.escape(text) + "</pre>" if args.format == "html" else text)
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
