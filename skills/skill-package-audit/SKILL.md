---
name: skill-package-audit
description: Inspect a specified local skill library for broken references, portability, trigger overlap and changed files. Use before moving or upgrading skill packages.
---

Use Python 3.10+. From this directory run `python scripts/skill_lab.py audit LIBRARY --format json`. Inspect only a designated collection of public or synthetic packages. Keep results local until reviewed.

1. Report entry and metadata issues (L1), references and dependencies (L2) separately.
2. Compare two inventories with `compare BEFORE AFTER`. Review changes to customized files. Do not automatically replace packages or remove duplicates.
3. Run `verify SKILL` first. Only when authorized, after reviewing the code, add `--trusted-test` to run the copied self-test. A temporary directory is not a sandbox. Never run unknown code.
4. Keep actual agent selection (L4) untested unless a separate authorized evaluation has real evidence. Consult [levels](references/levels.md) before reporting success.
