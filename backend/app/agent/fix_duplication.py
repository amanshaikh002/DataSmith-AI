#!/usr/bin/env python3
"""Remove duplicate code sections from nodes.py"""

# Read the file
with open("nodes.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Mark lines for deletion (0-indexed)
to_delete = set()

# First duplicate: lines 245-367 (Python 0-indexed: 244-366 inclusive)
for i in range(244, 367):
    to_delete.add(i)

# Second duplicate: lines 489-572 (Python 0-indexed: 488-571 inclusive)
for i in range(488, 572):
    to_delete.add(i)

# Keep only lines not marked for deletion
new_lines = [lines[i] for i in range(len(lines)) if i not in to_delete]

# Write back
with open("nodes.py", "w", encoding="utf-8") as f:
    f.writelines(new_lines)

print(f"Removed {len(to_delete)} lines")
print(f"Original: {len(lines)} lines, New: {len(new_lines)} lines")
