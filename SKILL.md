---
name: hybrid-deep-research
description: >-
  Use for comprehensive multi-source research, deep analysis, current comparisons,
  fact checking, or structured reports that require evidence from multiple sources.
  v6 uses deterministic budgets, source provenance, a claim ledger, adaptive stopping,
  semantic verification, HTTP checks, and deterministic finalization.
version: 6.0.0
author: Ddibirov / reliability fork
license: MIT
metadata:
  hermes:
    tags: [research, deep-research, evidence, provenance, citations, verification, multi-agent]
---

# Hybrid Deep Research v6

## Core rule

**LLMs make semantic decisions. Runtime scripts enforce invariants.**

Never simulate budgets, registry state, freeze state, digests, source counts, or final validation in prose when the corresponding v6 script is available.

## When to use

Use this skill when the request needs substantial current research, normally 5+ sources or multiple independent evidence streams, especially for:

- deep research / investigations;
- current software or product comparisons;
- fact checking;
- conflicting claims;
- topics requiring primary-source tracing;
- web + GitHub research;
- web + social/community evidence.

Do not use it for a single factual lookup, a simple known-answer question, or data served more accurately by a dedicated live tool.

## Execution mode

Default to request → final report. Keep internal Director/Critic transcripts private unless the user explicitly asks for methodology or intermediate artifacts.

Do not ask for plan approval by default. Record reasonable assumptions in the brief and proceed.

## Run directory

Create one run directory:

```bash
RUN=".hybrid-research/{slug}"
mkdir -p "$RUN/raw_findings"
python3 scripts/research_state.py init "$RUN/research_state.json" --mode {mode}
python3 scripts/source_registry.py init "$RUN/source_registry.json"
python3 scripts/claim_ledger.py init "$RUN/claims.jsonl"
```

Create `report_manifest.json` with at least:

```json
{
  "version": 1,
  "status": "pending",
  "topic": "...",
  "rounds": 0,
  "generated_at": "ISO-8601"
}
```

`moderate` is the default mode. Use `surface` for explicit quick scans, `exhaustive` for explicit deep/thorough research, and `maximum` only when the user explicitly asks for maximum coverage/four rounds.

The authoritative budgets live in `research_state.py`; do not maintain duplicate counters in prompt context.

## Phase 1 — Brief Planner

Produce an internal brief containing:

```text
Topic
Current date/date context
Category: product | comparison | howto | factcheck | general
Scope: 3–5 concrete dimensions
Time-box
Mode
Expected claim classes
Source routes
Success criteria
Constraints
Assumptions
```

### Source routing

Use ordinary web sources by default.

Add GitHub only for code, releases, repositories, API behavior, maintainer activity, issues, or developer adoption evidence.

Add Reddit/HN/X/YouTube only when sentiment, user experience, community problems, breaking reaction, or demonstrations materially answer a defined research goal.

Do not add social sources merely for “diversity”.

## Phase 2 — Director

Create non-overlapping subtopics within the selected mode's limit. Every planned query includes:

```json
{
  "query": "...",
  "research_goal": "...",
  "source_route": "web|github|social|...",
  "claim_class": "release|legal|scientific|price|sentiment|...",
  "expected_best_source": "..."
}
```

Before dispatching **each investigator**, consume budget:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" investigator
```

A non-zero result means that work must not be dispatched.

## Phase 3 — Investigators

All investigators receive the absolute/shared paths for `research_state.json`, `source_registry.json`, `claims.jsonl`, and their own raw finding file.

### Budget discipline

Before each search/API query:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" query
```

Before each page extraction, document fetch, transcript fetch, or GitHub/API detail fetch:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" fetch
```

Consume before the operation. A failed external call still consumes budget.

### Finding schema

Each usable finding records:

```text
Title
URL
Canonical URL if known
Date or unknown
Source type
Claim class
Authority rationale for this claim
Research goal addressed
Evidence <= 200 words: exact relevant facts/quotes/numbers
Summary 1–2 sentences
Confidence
Follow-up questions only if unresolved
```

Write the finding to `raw_findings/` before registering it.

### Register source evidence

Register every source used for a claim:

```bash
python3 scripts/source_registry.py add "$RUN/source_registry.json" \
  --title "..." \
  --url "..." \
  --source-type "..." \
  --date "YYYY-MM-DD|unknown" \
  --claim-class "..." \
  --authority-rationale "..." \
  --content-file "..." \
  --finding-file "..."
```

The command assigns a stable `S#` and deduplicates canonical URLs. Parallel investigators may call it concurrently.

### Register claims

Convert evidence into explicit claims before synthesis:

```bash
python3 scripts/claim_ledger.py add "$RUN/claims.jsonl" \
  --claim "..." \
  --claim-class "..." \
  --importance low|medium|high|critical \
  --confidence low|medium|high \
  --verification supported|partially_supported|unverified|contradicted \
  --evidence-json '{"source_id":"S1","support":"direct","excerpt":"...","locator":"..."}'
```

A factual claim with no evidence source stays `unverified`; do not write it as established fact later.

## Phase 4 — Critic

Run Critic always in `exhaustive`/`maximum`; in `moderate` run it for contradictions, high-impact weak claims, suspicious provenance, or factual claims relying on social evidence.

The Critic evaluates:

- does evidence support the claim text;
- is the source authoritative for that claim class;
- are sources independent or copying the same upstream source;
- is confidence inflated;
- is evidence stale relative to the requested time-box;
- is a primary source available but ignored;
- is contradictory evidence represented.

The Critic may update a claim **before freeze**:

```bash
python3 scripts/claim_ledger.py update "$RUN/claims.jsonl" C7 \
  --verification partially_supported \
  --confidence medium
```

Do not edit registry or claim files directly.

## Phase 5 — Gap scoring and Director stop decision

Write unresolved gaps to `gaps.json`. Each gap must include:

```json
{
  "id": "G1",
  "claim_id": "C7",
  "importance": "high",
  "uncertainty": 0.8,
  "resolvability": 0.7,
  "next_query": "specific query that could resolve it"
}
```

Ask the runtime whether another round has sufficient expected value:

```bash
python3 scripts/research_state.py decide "$RUN/research_state.json" \
  --gaps "$RUN/gaps.json" \
  --threshold 0.25
```

`CONTINUE` returns the highest-value gap. Research only concrete unresolved gaps in later rounds.

`SYNTHESIZE` is mandatory when the runtime says so. Do not continue merely because a mode has unused theoretical rounds.

## Claim-aware source authority

Never use a universal source score.

Prefer source types by claim:

- releases/API behavior → official docs/changelog/canonical repo;
- legal/regulatory → legislation, regulator, court, official registry/filing;
- company financial/status claims → primary filing/registry before press commentary;
- science → original paper/data, then high-quality synthesis;
- security → CVE/advisory, maintainer disclosure, patch/commit;
- current price/availability → first-party live listing/authoritative feed;
- adoption → telemetry/surveys where available;
- sentiment → representative community/social evidence.

When sources conflict, explain the conflict and choose based on authority for the **specific claim**, recency, and directness.

## Phase 6 — Freeze provenance

Before final synthesis:

```bash
python3 scripts/source_registry.py freeze "$RUN/source_registry.json"
python3 scripts/claim_ledger.py freeze "$RUN/claims.jsonl"
```

After this point, registry and claim mutations must fail. Do not bypass the runtime or edit files manually.

## Phase 7 — Synthesis

The Synthesist receives only:

- the brief;
- vetted raw findings;
- frozen source registry;
- frozen claim ledger;
- known gaps/contradictions.

### Non-negotiable report rules

1. No new URLs or source IDs.
2. Every factual block cites `[S#]`.
3. Every factual block carries one or more hidden claim markers: `<!-- claims:C# -->`.
4. Source citations in a block must actually support its referenced claims in `claims.jsonl`.
5. These rules apply to prose, list items, numbered steps, blockquotes, and table data rows.
6. Raw URLs appear only in the source section.
7. Tables require citations/claim markers in their data rows; header/delimiter rows are structural.
8. `Method:`/`Método:` and `Note:`/`Nota:` blocks can be uncited when they describe process rather than external facts.
9. Do not pad a short report to hit a word count.
10. Preserve gaps and contradictions explicitly.

Source heading may be `Sources`, `References`, `Fuentes`, or `Referencias`.

Do not write final status. Draft frontmatter stays `status: pending` until the finalizer runs.

## Phase 8 — Semantic verification

Check the final draft against claims and findings:

- claim wording vs actual evidence;
- exact numbers/dates/names/quotes;
- claim-specific source authority;
- contradictions;
- completeness against the user request;
- unsupported inference.

If the host framework supports selecting a verifier model/provider separately, prefer a materially different verifier for this phase and record it in the manifest. If the host forces the same model for all roles, record that semantic review is correlated; do not call it independent verification.

Retries are limited by `research_state.py`. Consume before a semantic retry:

```bash
python3 scripts/research_state.py consume "$RUN/research_state.json" verification_retry
```

## Phase 9 — HTTP accessibility

Run after the registry is frozen:

```bash
python3 scripts/check_sources.py "$RUN/source_registry.json" \
  --output "$RUN/source_access.json"
```

Classification:

- 200–399 `ok`
- 401/403 `restricted`
- 404/410 `dead`
- 429 `rate_limited`
- 5xx `transient_error`
- timeout/DNS/TLS/connectivity `network_error`

Access results are separate from the frozen registry.

## Phase 10 — Deterministic finalization

Run exactly once after semantic verification:

```bash
python3 scripts/finalize_report.py "$RUN/report.md" \
  --manifest "$RUN/report_manifest.json" \
  --registry "$RUN/source_registry.json" \
  --claims "$RUN/claims.jsonl" \
  --access "$RUN/source_access.json" \
  --semantic-verification passed
```

The finalizer:

- recalculates frozen registry and claim digests;
- rejects post-freeze tampering;
- derives `sources_count` from the actual source section;
- validates every factual Markdown block;
- checks source IDs/URLs;
- checks claim IDs and claim/source evidence links;
- calculates coverage/confidence/source-access status;
- overwrites any status claimed by the draft;
- writes `status: validated` only when all required conditions pass.

If finalization fails, publish with `unverified_gaps` and the specific gap/validator reason. Never manually change it to `validated`.

## Failure handling

- budget exhausted → synthesize current evidence with gaps;
- investigator failure → retry only if budget permits, otherwise record failure;
- 401/403 → restricted, not dead;
- 429 → do not repeatedly hit the same route;
- synthesis failure → return vetted findings rather than fabricated narrative;
- semantic verification unavailable → `unverified_gaps`;
- Python/finalizer unavailable → `unverified_gaps`;
- post-freeze digest mismatch → abort finalization and report provenance integrity failure.

## Output

Return the final report content to the user. Internal provenance files remain in the run directory for audit/recovery/evaluation.
