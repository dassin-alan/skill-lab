# Skill Lab

[简体中文](README.zh-CN.md) · [Standalone skill](skills/skill-package-audit/SKILL.md)

Will an update replace your customization? Compare the bytes of two skill directories, separate duplicate names from similar triggers and test a reviewed copy. Python 3.10+, standard library at runtime.

~~~sh
python -m pip install .
python fixtures/generate.py demo
skill-lab inventory demo --format json
skill-lab audit demo --format html > audit.html
skill-lab overlap demo
skill-lab compare demo demo
skill-lab verify demo/probe-00 --trusted-test
python -m unittest discover -s tests -v
~~~

The generator creates 30 synthetic packages in a new directory. The first four library commands deliberately return 2 for malformed packages. Probe 00 passes its copied test. Probe 08 fails it. Without explicit execution, verification returns 3 for a structurally clean package. Default output is Markdown. JSON includes per-file SHA-256 values.

Use dedicated skill folders only. The inventory covers SKILL.md, LICENSE, requirements.txt and visible files in scripts, references, assets and agents. A test copy is **not a security sandbox**. Never run a self-test from an untrusted package. [Verification limits](skills/skill-package-audit/references/levels.md).

Folded and literal description blocks support strip, clip and keep endings. The parser accepts a conservative subset. Unsupported descriptions receive no similarity credit.
