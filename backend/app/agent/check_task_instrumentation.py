#!/usr/bin/env python3
"""Check which task nodes have tracing instrumentation"""

import re

with open("task_nodes.py", "r", encoding="utf-8") as f:
    content = f.read()

# Find all async node functions
node_pattern = r"async def (\w+_node)\(state: AgentState\)"
nodes = re.findall(node_pattern, content)

print("Task nodes in file:", len(nodes))
print()

for node in nodes:
    # Check if the node function has log_node_started
    # Find the function body
    func_pattern = rf"async def {node}\(.*?\).*?:\n(.*?)(?=\nasync def |\Z)"
    match = re.search(func_pattern, content, re.DOTALL)
    if match:
        func_body = match.group(1)
        has_instrumentation = "log_node_started" in func_body
        status = "✓ INSTRUMENTED" if has_instrumentation else "✗ NEEDS INSTRUMENTATION"
        print(f"{node:35} {status}")
