#!/usr/bin/env python
"""Verification script for Tool implementation"""
from hello_agents.tools.base import Tool
import sys

print("=" * 60)
print("Testing Tool Abstract Base Class")
print("=" * 60)

# Test 1: Tool should not be instantiable
print("\nTest 1: Tool cannot be instantiated directly")
try:
    Tool()
    print("FAIL: Tool() should raise TypeError")
    sys.exit(1)
except TypeError as e:
    print(f"PASS: {e}")

# Test 2: Concrete tool should work
print("\nTest 2: Concrete tool implementation works")
class EchoTool(Tool):
    name = "echo"
    description = "回显输入内容"
    def run(self, params) -> str:
        if isinstance(params, dict):
            return params.get("input", "")
        return str(params)

tool = EchoTool()
print(f"  - Created EchoTool instance: {tool}")
print(f"  - Name: {tool.name}")
assert tool.name == "echo", "name mismatch"
print(f"    ✓ Name is correct")

result1 = tool.run({"input": "hello"})
assert result1 == "hello", f"dict test failed: got {result1}"
print(f"    ✓ run({{'input': 'hello'}}) = 'hello'")

result2 = tool.run("world")
assert result2 == "world", f"str test failed: got {result2}"
print(f"    ✓ run('world') = 'world'")

print("\n" + "=" * 60)
print("All tests passed!")
print("=" * 60)
