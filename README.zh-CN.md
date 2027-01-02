# Skill Lab · 技能包检查

[安装和五组命令](README.md) · [独立技能](skills/skill-package-audit/SKILL.md)

用 Python 3.10+ 运行 `python fixtures/generate.py demo`，在新目录生成 30 个合成包。执行 `python skills/skill-package-audit/scripts/skill_lab.py audit demo`，故障样例预期退出 2。

- L1 核对单行名称、单行或多行描述、名称与目录。
- L2 核对引用、依赖名称和跨系统路径。报告重名及描述相似，不自动删除。
- L3 先阅读合成测试，再执行 `skill-lab verify demo/probe-00 --trusted-test`。00 通过，08 失败。临时副本不隔离系统权限，禁止运行不可信脚本。
- L4 需要真实模型选择与应用记录，默认不运行。

用 `compare` 比较改动，`--format json` 输出摘要清单，`--format html` 输出离线报告。只指定专用技能库，不传入用户配置目录。检查不自动覆盖安装。相似描述需要人工判断。
