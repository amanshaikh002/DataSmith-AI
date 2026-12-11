#!/usr/bin/env python3
"""Instrument remaining nodes in nodes.py and task_nodes.py"""

import re

def instrument_node_function(func_body: str, node_name: str) -> str:
    """
    Wraps a node function body with instrumentation.
    Expects the function signature and docstring to already exist.
    """
    # Indent the function body by 4 spaces (one more level)
    indented_body = "\n".join("    " + line for line in func_body.split("\n"))
    
    # Build the instrumented wrapper
    instrumentation = f'''    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("{node_name}")
    
    try:
{indented_body}
    except Exception as e:
        if logger:
            logger.log_node_failed("{node_name}", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise
'''
    return instrumentation


# Read nodes.py
with open("nodes.py", "r", encoding="utf-8") as f:
    nodes_content = f.read()

# Find and instrument fuse_modalities_node
# Pattern: def fuse_modalities_node(...):
#          """..."""
#          actual code here
# We need to extract the code, indent it, and wrap with try-except

fuse_pattern = r'(def fuse_modalities_node\(state: AgentState\) -> AgentState:\s+"""[^"]*"""\s+)(.*?)(\n(?=def \w+_node))'
fuse_match = re.search(fuse_pattern, nodes_content, re.DOTALL)

if fuse_match:
    fuse_header = fuse_match.group(1)
    fuse_body = fuse_match.group(2).rstrip()
    
    # Instrument
    instrumented_fuse = fuse_header + instrument_node_function(fuse_body, "fuse_modalities")
    
    # Replace
    nodes_content = nodes_content.replace(fuse_match.group(0), instrumented_fuse + "\n\n\ndef")
    print("✓ Instrumented fuse_modalities_node")
else:
    print("✗ Could not find fuse_modalities_node pattern")

# Find and instrument synthesize_node
syn_pattern = r'(def synthesize_node\(state: AgentState\) -> AgentState:\s+"""[^"]*"""\s+)(.*?)(\Z)'
syn_match = re.search(syn_pattern, nodes_content, re.DOTALL)

if syn_match:
    syn_header = syn_match.group(1)
    syn_body = syn_match.group(2).rstrip()
    
    # Instrument
    instrumented_syn = syn_header + instrument_node_function(syn_body, "synthesize")
    
    # Replace
    nodes_content = nodes_content.replace(syn_match.group(0), instrumented_syn)
    print("✓ Instrumented synthesize_node")
else:
    print("✗ Could not find synthesize_node pattern")

# Write back
with open("nodes.py", "w", encoding="utf-8") as f:
    f.write(nodes_content)

print("nodes.py instrumentation complete")

# Now handle task_nodes.py
with open("task_nodes.py", "r", encoding="utf-8") as f:
    task_content = f.read()

task_nodes = [
    ("plan_tasks_node", "plan_tasks"),
    ("validate_plan_node", "validate_plan"),
    ("execute_task_graph_node", "execute_task_graph"),
    ("aggregate_task_results_node", "aggregate_task_results"),
]

for func_name, node_name in task_nodes:
    # For async nodes, pattern is slightly different
    pattern = rf'(async def {func_name}\(state: AgentState\) -> AgentState:\s+"""[^"]*"""\s+)(.*?)(?=\nasync def |\Z)'
    match = re.search(pattern, task_content, re.DOTALL)
    
    if match:
        header = match.group(1)
        body = match.group(2).rstrip()
        
        # Instrument (noting async)
        instrumentation = f'''    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("{node_name}")
    
    try:
'''
        # Indent body
        indented_body = "\n".join("        " + line if line.strip() else "" for line in body.split("\n"))
        
        instrumentation += indented_body + f'''
    except Exception as e:
        if logger:
            logger.log_node_failed("{node_name}", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise
'''
        
        instrumented = header + instrumentation
        
        # Replace
        task_content = task_content.replace(match.group(0), instrumented)
        print(f"✓ Instrumented {func_name}")
    else:
        print(f"✗ Could not find {func_name} pattern")

# Write back
with open("task_nodes.py", "w", encoding="utf-8") as f:
    f.write(task_content)

print("task_nodes.py instrumentation complete")
