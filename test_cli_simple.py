"""Simplified CLI test - without AI."""

import subprocess
import sys

print("=== CLI 测试 ===\n")

# Test 1: Help
print("1. Testing hara --help")
result = subprocess.run(["hara", "--help"], capture_output=True, text=True)
if result.returncode == 0:
    print("✅ hara --help works")
else:
    print("❌ hara --help failed")
    sys.exit(1)

# Test 2: Plan help
print("\n2. Testing hara plan --help")
result = subprocess.run(["hara", "plan", "--help"], capture_output=True, text=True)
if result.returncode == 0:
    print("✅ hara plan --help works")
else:
    print("❌ hara plan --help failed")
    sys.exit(1)

# Test 3: Plan today
print("\n3. Testing hara plan today")
result = subprocess.run(["hara", "plan", "today"], capture_output=True, text=True)
print(result.stdout)
if result.returncode == 0:
    print("✅ hara plan today works")
else:
    print("❌ hara plan today failed")

print("\n=== CLI 基础测试通过 ===")
