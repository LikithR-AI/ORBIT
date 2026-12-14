---
trigger: glob
description: "Database integrity and migration standards."
globs: "backend/**/*database*, backend/**/*repository*, backend/**/*.sql, backend/**/*migration*"
---

# Database Rules

- Use explicit schemas and constraints.
- Avoid duplicate data structures.
- Use parameterised queries.
- Never expose credentials.
- Use migrations for schema changes.
- Preserve data integrity.
- Avoid destructive database operations without approval.
