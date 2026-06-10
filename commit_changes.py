#!/usr/bin/env python
"""Script to commit changes using GitPython"""
import subprocess
import sys
import os

os.chdir('/Users/cl/PycharmProjects/AgentDemo')

# Stage files
files_to_stage = [
    'hello_agents/tools/base.py',
    'tests/test_tools.py',
    'tests/__init__.py'
]

try:
    for file in files_to_stage:
        subprocess.run(['git', 'add', file], check=True, capture_output=True)
        print(f"Staged: {file}")

    # Commit
    commit_msg = "feat: add Tool abstract base class"
    result = subprocess.run(
        ['git', 'commit', '-m', commit_msg],
        capture_output=True,
        text=True,
        check=True
    )
    print(f"\nCommit successful!")
    print(result.stdout)

except subprocess.CalledProcessError as e:
    print(f"Error: {e}")
    print(f"stdout: {e.stdout}")
    print(f"stderr: {e.stderr}")
    sys.exit(1)
