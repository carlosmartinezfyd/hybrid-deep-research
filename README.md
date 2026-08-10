# Hybrid Deep Research — Reliability v6

A multi-round deep-research skill for AI agents with a deterministic runtime for the things an LLM should not be trusted to enforce itself.

This fork keeps the useful part of the upstream design — brief → director → parallel investigators → critic → synthesis → verification — but v6 changes the trust boundary:

> **LLMs make semantic judgments. Code enforces invariants.**

## What v6 adds

- **Machine-enforced global budgets** instead of counters maintained in prompt context.
- **Concurrency-safe state** for parallel investigators.
- **Frozen source registry** with stable IDs, canonical URL deduplication, retrieval timestamps, provenance fields, and SHA-256 hashes.
- **Frozen claim ledger** linking every report claim to the evidence that supports it.
- **Claim markers in the rendered report** so citations can be checked against the exact claims they are supposed to support.
- **Markdown validation across prose, bullet lists, numbered steps, blockquotes, and table data rows.**
- **English and Spanish source headings** (`Sources`, `References`, `Fuentes`, `Referencias`).
- **Deterministic HTTP classification** stored separately from the immutable registry.
- **A finalizer that alone can award `status: validated`.** The draft cannot self-certify.
- **Post-freeze integrity verification:** tampering with registry or claims is detected by digest mismatch.
- **Adaptive stopping** based on expected value of unresolved gaps.
- **CI on Python 3.10–3.13** and end-to-end fixtures in English and Spanish.
- **A 30-question evaluation set and benchmark harness** for comparing baseline, moderate, exhaustive, and maximum modes.

No third-party Python packages are required.

## Trust model

v6 deliberately separates three kinds of validation:

1. **Semantic verification** — an LLM checks whether evidence actually supports claims, whether context is missing, and whether contradictions are represented fairly.
2. **Structural validation** — Python checks source IDs, URLs, claim IDs, claim/evidence relationships, citation coverage, source counts, and report structure.
3. **Integrity validation** — frozen source/claim artifacts are re-hashed before finalization so they cannot be modified after synthesis begins without detection.

A report is `validated` only when all required layers pass and claim coverage is complete. This still does **not** mean “mathematically proven true”; it means the report passed the defined evidence and provenance controls.

## Architecture

```text
User request
   │
   ▼
Brief Planner
   │
   ▼
Director ────────────────┐
   │                     │
   ▼                     │
Parallel investigators   │
   │                     │
   ├─ consume budgets in research_state.json
   ├─ write raw findings
   ├─ register sources in source_registry.json
   └─ register claims in claims.jsonl
   │
   ▼
Critic ── updates claim confidence/verification before freeze
   │
   ▼
Gap scoring ── importance × uncertainty × resolvability
   │            │
   │       CONTINUE ──────┘
   ▼
Freeze source registry + claim ledger
   │
   ├─ source_registry.json + SHA-256
   └─ claims.jsonl + SHA-256
   │
   ▼
Synthesist
   │  citations: [S1]
   │  hidden provenance: <!-- claims:C1 -->
   ▼
Semantic verifier
   │
   ▼
check_sources.py → source_access.json
   │
   ▼
finalize_report.py
   ├─ verifies frozen digests
   ├─ corrects sources_count
   ├─ runs verify_report.py
   ├─ calculates coverage/confidence/access state
   └─ writes final manifest + report frontmatter
```

## Runtime artifacts

A normal run is stored under `.hybrid-research/<slug>/`:

```text
.hybrid-research/<slug>/
├── report.md
├── report_manifest.json
├── research_state.json
├── source_registry.json
├── source_access.json
├── claims.jsonl
├── gaps.json
└── raw_findings/
```

The Markdown report is the presentation layer. `source_registry.json`, `claims.jsonl`, and `report_manifest.json` are the machine-readable provenance layer.

## Research modes

The limits below are initialized and enforced by `scripts/research_state.py`.

| Mode | Rounds | Subtopics | Queries | Fetch/API calls | Investigator calls | Verification retries |
|---|---:|---:|---:|---:|---:|---:|
| `surface` | 1 | 3 | 8 | 8 | 3 | 0 |
| `moderate` | 2 | 4 | 16 | 16 | 8 | 1 |
| `exhaustive` | 3 | 5 | 30 | 30 | 15 | 2 |
| `maximum` | 4 | 5 | 40 | 40 | 20 | 3 |

`moderate` is the default. `maximum` is intentionally explicit-only.

A budget is consumed **before** the corresponding external operation. Failed searches/fetches still cost budget because they still cost time/API capacity.

## Minimal runtime workflow

Assume:

```bash
RUN=.hybrid-research/my-topic
mkdir -p "$RUN/raw_findings"
```

Initialize machine state:

```bash
python3 scripts/research_state.py init "$RUN/research_state.json" --mode moderate
python3 scripts/source_registry.py init "$RUN/source_registry.json"
python3 scripts/claim_ledger.py init "$RUN/claims.jsonl"
```

Before an investigator is dispatched:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" investigator
```

Before every search or API query:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" query
```

Before every page extraction/API fetch:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" fetch
```

Register a gathered source after writing its raw finding:

```bash
python3 scripts/source_registry.py add "$RUN/source_registry.json" \
  --title "Project release" \
  --url "https://example.com/release" \
  --source-type official_docs \
  --date 2026-08-10 \
  --claim-class release \
  --authority-rationale "Canonical release metadata" \
  --content-file "$RUN/raw_findings/release-content.txt" \
  --finding-file "$RUN/raw_findings/release.md"
```

Register a claim with explicit evidence:

```bash
python3 scripts/claim_ledger.py add "$RUN/claims.jsonl" \
  --claim "Project X released version 1.2.3." \
  --claim-class release \
  --importance high \
  --confidence high \
  --verification supported \
  --evidence-json '{"source_id":"S1","support":"direct","excerpt":"v1.2.3","locator":"release heading"}'
```

The Critic can update claim judgment before freeze:

```bash
python3 scripts/claim_ledger.py update "$RUN/claims.jsonl" C1 \
  --verification supported \
  --confidence high
```

Adaptive stopping reads a JSON list of gaps:

```json
[
  {
    "id": "G1",
    "claim_id": "C4",
    "importance": "high",
    "uncertainty": 0.8,
    "resolvability": 0.7,
    "next_query": "canonical release changelog"
  }
]
```

Then:

```bash
python3 scripts/research_state.py decide "$RUN/research_state.json" \
  --gaps "$RUN/gaps.json" \
  --threshold 0.25
```

When research ends, freeze provenance before final synthesis:

```bash
python3 scripts/source_registry.py freeze "$RUN/source_registry.json"
python3 scripts/claim_ledger.py freeze "$RUN/claims.jsonl"
```

After synthesis, classify current URL accessibility without mutating the registry:

```bash
python3 scripts/check_sources.py "$RUN/source_registry.json" \
  --output "$RUN/source_access.json"
```

Finalize only after semantic verification:

```bash
python3 scripts/finalize_report.py "$RUN/report.md" \
  --manifest "$RUN/report_manifest.json" \
  --registry "$RUN/source_registry.json" \
  --claims "$RUN/claims.jsonl" \
  --access "$RUN/source_access.json" \
  --semantic-verification passed
```

## Report citation format

Every factual block must have both source citations and hidden claim provenance.

Prose:

```markdown
Project X released version 1.2.3 on August 10. [S1] <!-- claims:C1 -->
```

List item:

```markdown
- The release fixes CVE-XXXX-YYYY. [S2] <!-- claims:C2 -->
```

Numbered step:

```markdown
1. Upgrade to 1.2.3 or later. [S1] <!-- claims:C3 -->
```

Table:

```markdown
| Version | Release date |
|---|---|
| 1.2.3 [S1] <!-- claims:C1 --> | 2026-08-10 [S1] <!-- claims:C4 --> |
```

The source section may be English or Spanish:

```markdown
## Sources
[S1] Official release — https://example.com/release
```

or:

```markdown
## Fuentes
[S1] Publicación oficial — https://example.com/release
```

## HTTP classification

`check_sources.py` follows redirects and records the final URL:

| Result | Classification |
|---|---|
| 200–399 | `ok` |
| 401 / 403 | `restricted` |
| 404 / 410 | `dead` |
| 429 | `rate_limited` |
| 5xx | `transient_error` |
| DNS/TLS/timeout/connectivity failure | `network_error` |

A restricted source is not treated as dead. Access state is stored in `source_access.json`, leaving the frozen source registry immutable.

## Final status

`finalize_report.py` overwrites any status claimed by the draft.

The final manifest exposes separate dimensions:

```json
{
  "status": "validated",
  "semantic_verification": "passed",
  "structural_validation": "passed",
  "coverage": "complete",
  "confidence": "high",
  "source_access": "partial",
  "sources_count": 12,
  "registry_sha256": "...",
  "claims_sha256": "..."
}
```

`source_access: partial` does not automatically invalidate a report if evidence was legitimately captured before a source became restricted/unavailable.

## Claim-aware authority

v6 does not use a universal `official=1.0/news=0.7/social=0.3` score. Authority is relative to the claim:

| Claim | Best evidence first |
|---|---|
| release / version / API behavior | official docs, changelog, canonical repo/release |
| legal / regulatory state | legislation, regulator, court, official registry/filing |
| company financial/status claim | primary filing/registry, then independent reporting |
| scientific result | original paper/data, then high-quality review |
| security vulnerability | CVE/advisory, maintainer disclosure, patch/commit |
| price / availability | first-party live listing or authoritative feed |
| adoption | telemetry/survey where available |
| sentiment / user experience | representative social/community evidence |

Social engagement is evidence of attention, not evidence of truth.

## Adaptive stopping

`research_state.py decide` scores each unresolved gap:

```text
expected value = importance × uncertainty × resolvability
```

The Director continues only when:

- a concrete unresolved gap remains;
- its score meets the threshold;
- the required budgets are still available.

This replaces “keep going because exhaustive mode has more rounds left”.

## Evaluation

`evals/questions.json` contains 30 benchmark prompts across eight research domains. See `evals/README.md`.

Aggregate stored runs:

```bash
python3 scripts/benchmark.py eval-runs/v6-moderate/* --json
```

The built-in deterministic scorecard reports:

- validated-run rate;
- semantic/structural pass rates;
- citation coverage;
- claim-marker coverage;
- primary-source ratio;
- current source-access health;
- peak budget utilization;
- unresolved critical claims.

Externally judged `factual_precision`, `citation_precision`, and `completeness` can be added to manifests and are included automatically.

## Tests

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/*.py
```

GitHub Actions runs the suite on Python 3.10, 3.11, 3.12, and 3.13.

## Limitations

- Semantic verification can still be correlated when all roles use the same underlying model. If the host supports a distinct verifier model/provider, v6 recommends using it for the semantic verification pass.
- Structural validation proves provenance consistency, not factual truth.
- A primary source can itself be wrong or misleading; claim-aware authority is not a substitute for judgment.
- Source access can change after retrieval.
- The benchmark harness cannot infer factual precision from citation structure alone; that metric requires an external judge or task-specific gold set.

## License

MIT, matching the upstream repository.
