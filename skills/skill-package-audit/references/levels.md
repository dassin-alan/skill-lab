# Scope

L1 checks a simple UTF-8 front matter subset with a single-line name and plain, quoted or uniformly indented block description. Folded and literal blocks support strip, clip and keep chomping. Duplicate keys, explicit tags, aliases and unsupported block indentation in these fields block inspection. L2 checks inline Markdown links, backticked package paths, absolute paths and installed distribution names from simple requirements.txt lines. It does not resolve version ranges or analyze imports. Duplicate names and description similarity at 85% are independent findings.

L3 runs only scripts/self_test.py on a temporary package copy with isolated Python, a small environment and a ten-second limit. The process retains user privileges. Decline untrusted tests. L4 requires independent evidence that an agent selected and applied the skill.

Exit codes are 0 for passed checks, 1 for review, 2 for blocked and 3 for unknown. A directory inventory cannot establish runtime success. Reports include names, descriptions and file digests.
