# Hybrid Deep Research v6 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Move reliability-critical behavior out of prompts and into deterministic, testable runtime components while preserving the multi-agent research workflow.

**Architecture:** Markdown becomes a presentation artifact rather than the source of truth. A frozen source registry, frozen claim ledger, machine-readable report manifest, atomic research state, deterministic HTTP checker, structural validator, and finalizer enforce invariants; the LLM remains responsible for research planning, semantic extraction, and semantic verification. Evaluation tooling measures quality/cost properties across stored research runs.

**Tech Stack:** Python 3.10+ standard library only, Markdown/JSON/JSONL, unittest, GitHub Actions.

## Global Constraints

- No third-party Python dependencies.
- All mutable runtime JSON writes must be atomic (`tempfile` + `os.replace`).
- Source registry and claim ledger become immutable after freeze.
- A final `validated` status can only be written by `finalize_report.py` after semantic verification and deterministic validation pass.
- Every factual prose block, list item, numbered step, blockquote, and table data row must carry a source citation and a hidden claim marker.
- Source headings must support at least English and Spanish (`Sources`, `References`, `Fuentes`, `Referencias`).
- HTTP classification: 2xx/3xx ok; 401/403 restricted; 404/410 dead; 429 rate_limited; 5xx transient_error; network failures network_error.
- Research budgets are global and enforced by code, not model-maintained counters.
- Adaptive continuation ranks gaps by importance × uncertainty × resolvability and stops when no remaining gap exceeds the configured threshold.

---

### Task 1: Structured report parser and v6 validator

**Files:**
- Create: `scripts/report_model.py`
- Modify: `scripts/verify_report.py`
- Replace/extend: `tests/test_verify_report.py`

**Interfaces:**
- Produces `parse_frontmatter(text)`, `scan_narrative_blocks(markdown)`, `parse_sources_section(markdown)`, `validate(report_path, registry_path, claims_path=None)`.
- Factual blocks expose line number, text, source IDs, claim IDs, and block kind.

- [x] Write failing tests for uncited list items, numbered steps, table rows, Spanish `## Fuentes`, source rows using hyphen/en-dash/em-dash, hidden `<!-- claims:C1 -->` markers, unknown claim IDs, and claim/source mismatches.
- [x] Run validator tests and verify failures correspond to missing behavior.
- [x] Implement `report_model.py` scanner and refactor `verify_report.py` to validate every factual block.
- [x] Run full unit suite and keep existing v5 invariants green.

### Task 2: Frozen source registry and claim ledger

**Files:**
- Create: `scripts/io_utils.py`
- Create: `scripts/source_registry.py`
- Create: `scripts/claim_ledger.py`
- Create: `tests/test_source_registry.py`
- Create: `tests/test_claim_ledger.py`

**Interfaces:**
- `source_registry.py init/add/freeze/status` stores version, frozen flag, source provenance, retrieval time, content/finding SHA-256 hashes.
- `claim_ledger.py init/add/freeze/status` stores claim ID, text, class, importance, evidence links, contradicting evidence, confidence, verification.

- [x] Write tests proving atomic writes, deduplication, stable IDs, hash generation, and rejection of writes after freeze.
- [x] Run tests and verify they fail because modules are absent.
- [x] Implement minimal registry/ledger CLIs and APIs.
- [x] Run full suite.

### Task 3: Deterministic state, budgets, and adaptive stopping

**Files:**
- Create: `scripts/research_state.py`
- Create: `tests/test_research_state.py`

**Interfaces:**
- `init_state(path, mode)`, `consume(path, resource, amount=1)`, `remaining(path)`, `rank_gaps(gaps)`, `decide_next(path, gaps, threshold=0.25)`.

- [x] Write failing tests for global budget enforcement, no counter reset on reload, atomic consumption, budget-exhausted synthesis, and gap ranking by importance × uncertainty × resolvability.
- [x] Run tests and confirm RED.
- [x] Implement state runtime and CLI (`init`, `consume`, `remaining`, `decide`).
- [x] Run full suite.

### Task 4: HTTP checker and deterministic finalizer

**Files:**
- Create: `scripts/check_sources.py`
- Create: `scripts/finalize_report.py`
- Create: `tests/test_check_sources.py`
- Create: `tests/test_finalize_report.py`

**Interfaces:**
- `classify_url(url)` follows redirects and returns `status`, `http_code`, `final_url`, `checked_at`.
- `finalize(report, manifest, registry, claims, semantic_verification)` validates frozen inputs, computes source count/coverage/confidence/access summary, runs structural validation, then writes final metadata.

- [x] Write local-HTTP-server tests for 200, redirect, 403, 404, 429 and 500 classification.
- [x] Write finalizer tests proving a draft cannot self-certify, `validated` is written only after passing semantic + structural checks, hashes are synchronized, and partial claim coverage yields `unverified_gaps`.
- [x] Run tests and confirm RED.
- [x] Implement checker and finalizer with standard library only.
- [x] Run full suite.

### Task 5: Integration fixtures and CI

**Files:**
- Create: `fixtures/valid-es/*`
- Create: `fixtures/valid-en/*`
- Create: `tests/test_integration.py`
- Create: `.github/workflows/ci.yml`

**Interfaces:**
- Integration fixtures contain report, manifest, registry, claims, and state artifacts matching real v6 output.

- [x] Add tests that validate English and Spanish fixtures end-to-end and intentionally corrupted variants.
- [x] Run integration tests and confirm expected failures before fixture/finalizer support is complete.
- [x] Add CI matrix for Python 3.10–3.13 running unittest and `py_compile` for every script.
- [x] Run local equivalents.

### Task 6: Evaluation harness, benchmark dataset, and v6 prompts/docs

**Files:**
- Create: `scripts/benchmark.py`
- Create: `evals/questions.json`
- Create: `evals/README.md`
- Create: `tests/test_benchmark.py`
- Modify: `SKILL.md`
- Modify: `references/roles.md`
- Modify: `README.md`

**Interfaces:**
- Benchmark consumes run directories and reports validation rate, citation coverage, primary-source ratio, source-access health, budget utilization, unresolved critical claims, and optional externally judged factual/completeness scores.
- Dataset contains 30 prompts across current events, software, fact checking, comparison, science, legal/regulatory, products, and general research.

- [x] Write failing benchmark aggregation tests.
- [x] Implement benchmark CLI and 30-question dataset.
- [x] Update prompts so agents call runtime commands rather than maintaining counters/registries mentally, emit claim markers, use `report_manifest.json`, and optionally use a distinct verifier model when the host supports it.
- [x] Update README with v6 architecture, migration notes, commands, and evaluation methodology.
- [x] Run all tests, compile all scripts, validate both integration fixtures, and inspect the final diff.
