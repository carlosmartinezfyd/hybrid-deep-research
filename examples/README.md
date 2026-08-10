# Examples

`real-report.md` and `sample-report.md` are retained from the upstream v4 repository as historical examples. They predate the v5 evidence registry and deterministic validator, so they are **not v5 validation fixtures and should not be treated as proof of `status: confirmed` under v5 rules**.

A v5 report should use `[S1]`-style registry citations, include `deterministic_validation` in frontmatter, and pass `scripts/verify_report.py` against its frozen `source_registry.json`.
