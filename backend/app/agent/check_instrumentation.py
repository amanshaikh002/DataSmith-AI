#!/usr/bin/env python3
"""Check which nodes in nodes.py have tracing instrumentation"""

import re

with open("nodes.py", "r", encoding="utf-8") as f:
    content = f.read()

# Find all node functions
node_pattern = r"def (\w+_node)\(state: AgentState\)"
nodes = re.findall(node_pattern, content)

print("Nodes in file:", len(nodes))
print()

for node in nodes:
    # Check if the node function has log_node_started
    # Find the function body
    func_pattern = rf"def {node}\(.*?\).*?:\n(.*?)(?=\ndef |\Z)"
    match = re.search(func_pattern, content, re.DOTALL)
    if match:
        func_body = match.group(1)
        has_instrumentation = "log_node_started" in func_body
        status = "✓ INSTRUMENTED" if has_instrumentation else "✗ NEEDS INSTRUMENTATION"
        print(f"{node:30} {status}")
