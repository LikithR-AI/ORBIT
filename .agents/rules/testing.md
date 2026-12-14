---
trigger: glob
description: "Testing standards for project tests and test files."
globs: "tests/**/*, **/*test*, **/*spec*"
---

# Testing Rules

- Write deterministic tests.
- Test normal and failure cases.
- Avoid relying on real external services.
- Use fixtures for repeatable tests.
- Validate edge cases.
- Never remove failing tests simply to obtain a passing result.
- Report test failures accurately.
