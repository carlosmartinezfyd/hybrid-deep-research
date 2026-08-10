---
name: hybrid-deep-research
description: >-
  Use for comprehensive multi-source research, deep analysis, fact checking,
  comparisons, or structured research reports that need evidence from 5+ sources.
  Evidence-first, budget-aware multi-round pipeline with claim-aware authority,
  a frozen source registry, semantic review, and deterministic citation validation.
version: 5.0.0
author: Ddibirov / reliability fork
license: MIT
metadata:
  hermes:
    tags: [research, deep-research, multi-agent, evidence, citations, verification]
---

# Hybrid Deep Research v5

A multi-round research procedure for AI agents. The pipeline separates evidence gathering, semantic judgment, and deterministic report validation.

## Operating principles

1. **Evidence before prose.** Investigators gather evidence; only the Synthesist writes the report.
2. **Same-model reviewers are not independent verification.** Critic and Verifier improve quality but do not constitute proof.
3. **No source invention.** Final synthesis may cite only IDs from the frozen source registry.
4. **Authority is claim-specific.** Choose the best source for the claim being made rather than using universal numeric weights.
5. **Budgets are hard limits.** Research stops when the global budget is exhausted and reports remaining gaps.
6. **Social is opt-in by relevance.** Do not query social platforms unless they can answer a defined research goal.
7. **403 is restricted, not dead.** HTTP accessibility classifications must preserve this distinction.
8. **Length follows evidence.** Never add prose merely to satisfy a minimum word count.
9. **Confirmed means both semantic and deterministic checks passed.** Otherwise use `unverified_gaps`.

## When to use

Use this skill when one or more apply:

- the user explicitly asks for deep research, investigation, or a research report;
- the answer requires synthesis across at least five sources;
- important sources are likely to disagree;
- the question needs web + GitHub or web + social evidence;
- a fact check has meaningful consequences and needs primary-source tracing;
- a comparison needs current evidence rather than model memory.

Do **not** use it for:

- a single factual lookup;
- live price/feed data that has a dedicated tool;
- a simple known-answer question;
- a request where two or three primary sources are sufficient.

## Execution mode

Default to silent execution: request → final report. Do not expose internal Director, Critic, budget, or gap-check transcripts unless the user asks to see the methodology.

Do not ask for brief approval unless the user explicitly requests a plan first. Make reasonable assumptions, record them in the brief, and proceed.

## Research modes and budgets

Budget counters are global for the entire run.

| Mode | Max rounds | Max subtopics | Query budget | Fetch/API budget | Investigator calls | Verifier retries | Critic |
|---|---:|---:|---:|---:|---:|---:|---|
| surface | 1 | 3 | 8 | 8 | 3 | 0 | no |
| moderate | 2 | 4 | 16 | 16 | 8 | 1 | on-demand |
| exhaustive | 3 | 5 | 30 | 30 | 15 | 2 | yes |
| maximum | 4 | 5 | 40 | 40 | 20 | 3 | yes |

Depth selection:

- `surface`: explicit “quick research”, “quick scan”, “overview”.
- `exhaustive`: explicit “deep dive”, “in-depth”, “thorough”.
- `maximum`: only explicit “maximum coverage”, “four rounds”, or equivalent.
- otherwise: `moderate`.

Never exceed a budget to satisfy a stopping criterion. If a budget is exhausted, synthesize with explicit gaps.

Track:

```json
{
  "query_calls": 0,
  "fetch_calls": 0,
  "investigator_calls": 0,
  "verification_retries": 0
}
```

## Phase 1 — Research brief

Transform the user request into:

```text
RESEARCH BRIEF
Topic: ...
Date context: ...
Category: product | comparison | howto | factcheck | general
Scope: 3–5 concrete dimensions
Time-box: ...
Depth: surface | moderate | exhaustive | maximum
Source routes: web plus only relevant optional sources
Claim classes: expected factual claim types
Success criteria: ...
Constraints: ...
Budget: selected hard limits
Assumptions: ...
```

### Category output formats

- `product`: ranked options, comparison table, trade-offs, verdict.
- `comparison`: side-by-side comparison, per-option analysis, best-for verdicts.
- `howto`: prerequisites, steps, failure modes, troubleshooting.
- `factcheck`: claim, supporting evidence, opposing evidence, verdict, caveats.
- `general`: executive summary, findings, contradictions/uncertainties, conclusion, sources.

### Source routing

`web` is normally included.

Add `github` only for code, repositories, releases, APIs, developer activity, implementation status, or software adoption signals.

Add `reddit`, `hn`, `x`, or `youtube` only when at least one applies:

- the user asks what people think or how users react;
- community adoption/problems are part of the research question;
- the topic is breaking and first-hand discussion may surface evidence before conventional reporting;
- a demonstration/tutorial/review materially helps answer the question.

Do not include social sources merely to increase source diversity.

## Phase 2 — Director decomposition

Create 3–5 non-overlapping subtopics within the selected mode limit. Each query must contain:

- `query`;
- `research_goal`;
- `source_route`;
- `claim_class`;
- `expected_best_source`.

Example:

```json
{
  "query": "project X latest release changelog 2026",
  "research_goal": "establish the currently released stable version",
  "source_route": "web+github",
  "claim_class": "release",
  "expected_best_source": "official changelog or canonical release"
}
```

Round 1 is broad. Later rounds only fill identified gaps or resolve contradictions. Do not mechanically generate more queries for already-covered subtopics.

### Claim-aware authority policy

Use source authority relative to the claim:

- release/API behavior → official docs, changelog, canonical repo/release;
- legal/regulatory status → regulator, court, official registry, primary filing;
- company statement → official filing/announcement, then independent reporting;
- scientific claim → original paper/data, then systematic review/high-quality synthesis;
- security issue → CVE/advisory, maintainer disclosure, patch/commit;
- live price/availability → first-party live listing or authoritative feed;
- adoption → telemetry/survey when available; community discussion only as qualitative support;
- sentiment/opinion → representative discussion, survey, review corpus, or social sources;
- historical claim → primary archive or high-quality historical/reference source.

If two sources conflict, do not choose based on a global source-type score. Ask which source is most authoritative for the specific claim and whether it is current.

## Phase 3 — Investigators

Dispatch investigators in parallel when supported. Maximum three concurrent investigators per batch unless the host framework has a stricter safe limit.

Each investigator receives only its subtopic, research goals, source route, time-box, and remaining budget.

Each usable finding must contain:

```text
Finding title
URL
Canonical URL if known
Date
Source type
Claim class
Authority rationale
Research goal addressed
Evidence: only key quotes/numbers/facts, <= 200 words
Summary: 1–2 sentences
Confidence: high | medium | low
Follow-up questions: only unresolved questions
```

Rules:

- prioritize the expected best-source class first;
- do not return navigation text, cookie banners, boilerplate, or duplicated evidence;
- do not infer a date when none is available; mark it unknown;
- social engagement is context, not factual authority;
- never call a blocked or rate-limited source repeatedly in the same round;
- count every search/API/fetch call against the global budget;
- if the remaining budget cannot support all planned queries, prioritize critical claims and primary sources.

## Phase 4 — Evidence registry and gap analysis

Before synthesis, normalize usable findings into `source_registry.json`.

### Registry schema

```json
{
  "sources": [
    {
      "id": "S1",
      "title": "...",
      "url": "https://...",
      "canonical_url": "https://...",
      "date": "YYYY-MM-DD or unknown",
      "source_type": "official_docs|repo|paper|news|analysis|blog|social_post|other",
      "claim_classes": ["release"],
      "authority_rationale": "...",
      "http_status": "unchecked",
      "finding_files": ["raw_findings/foo.md"]
    }
  ]
}
```

Deduplicate by canonical URL where possible. Assign stable IDs `S1...Sn`. Once final synthesis starts, freeze the registry: no new IDs or URLs may be introduced by the Synthesist.

### Gap analysis

Track:

- uncovered critical claims;
- key claims supported only by secondary sources;
- contradictions;
- stale evidence outside the requested time-box;
- source access failures;
- subtopics with only one independent source;
- social-only factual claims that need primary confirmation;
- remaining budget.

A subtopic with two consecutive genuinely empty searches can be marked `LACK_OF_DATA`; stop reformulating indefinitely.

## Phase 5 — Critic

Run the Critic:

- always in `exhaustive` and `maximum`;
- in `moderate` only when there is a contradiction, a high-impact claim with weak sourcing, suspicious source metadata, or social evidence being used factually;
- never in `surface`.

The Critic reviews findings, not final prose.

### HTTP accessibility classification

Use a redirect-following request, for example:

```bash
curl -L -sS -o /dev/null \
  -A 'Mozilla/5.0 hybrid-deep-research' \
  --max-time 10 \
  -w '%{http_code} %{url_effective}' \
  "$URL"
```

Classify:

- `200–399`: `ok` and record final URL after redirects;
- `404` or `410`: `dead`;
- `401` or `403`: `restricted`;
- `429`: `rate_limited`;
- `500–599`: `transient_error`;
- timeout/DNS/TLS/connectivity failure: `network_error`.

Do **not** remove a finding merely because its current URL is `restricted`, `rate_limited`, or transiently unavailable if the evidence was legitimately gathered earlier. Mark the limitation. Dead URLs may be retained only when the finding is historically necessary and independently corroborated; otherwise reject them.

Critic semantic checks:

- does the evidence actually support the summary?
- is the authority rationale appropriate for the claim class?
- is a confidence label inflated?
- is the evidence inside the time-box?
- is a secondary source being preferred over an available primary source?
- are two findings actually independent or merely copying the same upstream report?

## Phase 6 — Director review and stopping

Decision: `CONTINUE` or `SYNTHESIZE`.

Synthesize immediately if any applies:

1. the selected mode's max rounds have been completed;
2. any hard budget is exhausted;
3. two consecutive rounds produced no material new evidence;
4. all critical claims meet success criteria and at least the mode's minimum exploration is complete;
5. blocked sources prevent further useful progress and alternatives are exhausted.

Continue only for a named unresolved gap or contradiction with sufficient remaining budget.

Do not continue merely because a preset number of rounds remains.

## Phase 7 — Synthesis

The Synthesist receives:

- the research brief;
- vetted findings;
- the **frozen source registry**;
- known gaps/contradictions.

Rules:

1. Cite with registry IDs only: `[S1]`, `[S2]`, ...
2. Do not create or modify URLs.
3. Do not create a source ID that is absent from the registry.
4. Every factual narrative paragraph must contain at least one citation, except paragraphs explicitly prefixed `Method:` or `Note:`.
5. Raw URLs belong only in the Sources section.
6. Important claims should cite the best claim-specific authority available.
7. If evidence disagrees, present the disagreement and explain which source is more authoritative for that claim and why.
8. Do not force a minimum report length. A concise report with strong evidence is preferable to padded prose.
9. Never hide missing evidence. Put it in `Contradictions & Uncertainties` or the equivalent category section.
10. The Sources section is rendered from the registry, not generated from memory.

Recommended source entry:

```text
[S1] Title — https://example.com (2026-08-10, official_docs; access: ok)
```

After rendering the final Sources section, calculate `sources_count` from the number of published source entries. Never reuse an intermediate counter.

## Phase 8 — Verification

Verification has three separate layers.

### 8A. Semantic verification

The Verifier checks:

- whether each key claim is supported by the cited finding(s);
- numbers, dates, names, and quotations;
- whether the cited source is appropriate for the claim class;
- unresolved contradictions;
- completeness against the user's actual request.

The Verifier must not be described as independent if it uses the same underlying model as the investigators or Synthesist.

### 8B. HTTP classification

Refresh registry accessibility status using the HTTP semantics in Phase 5. Restricted/rate-limited/transient URLs are disclosed, not mislabeled as dead.

### 8C. Deterministic report validation

Run:

```bash
python3 scripts/verify_report.py \
  ".hybrid-research/$slug/$slug.md" \
  --registry ".hybrid-research/$slug/source_registry.json"
```

The validator must pass before a report is marked `confirmed`.

If Python 3 or the validator is unavailable, set:

```yaml
status: unverified_gaps
verification: passed|failed|unavailable
deterministic_validation: unavailable
```

Never claim `confirmed` without deterministic validation.

Semantic verification retries are capped by the selected mode. Each retry must address explicit verifier feedback. Do not rewrite the entire report blindly.

## State management

For multi-round runs persist `.hybrid-research/{slug}/state.json` after each phase:

```json
{
  "slug": "...",
  "phase": "brief|decompose|search|registry|critic|director_review|synthesize|verify",
  "round": 1,
  "mode": "moderate",
  "max_rounds": 2,
  "budget": {
    "query_limit": 16,
    "fetch_limit": 16,
    "investigator_limit": 8,
    "verification_retry_limit": 1,
    "query_calls": 0,
    "fetch_calls": 0,
    "investigator_calls": 0,
    "verification_retries": 0
  },
  "completed_subtopics": [],
  "findings_files": [],
  "source_registry": "source_registry.json",
  "agent_failures": [],
  "director_decisions": [],
  "generated_at": "ISO-8601"
}
```

Recovery:

1. read state;
2. load existing findings and registry;
3. resume from the first incomplete phase;
4. never reset budget counters;
5. never renumber frozen source IDs after synthesis has started.

## Failure handling

- investigator failure: retry once only if budget allows; otherwise mark the gap;
- search/API 429: mark rate-limited and use an alternative source route if justified;
- source 401/403: mark restricted and do not pretend it is dead;
- Synthesist failure: publish structured vetted findings as `unverified_gaps` rather than inventing prose;
- deterministic validator failure: fix the specific structural errors and rerun; if still failing within retry budget, publish `unverified_gaps`;
- insufficient evidence: reduce confidence and scope; do not pad the report.

## Final report metadata

```yaml
---
status: confirmed | unverified_gaps
topic: ...
rounds: 2
sources_count: 12
verification: passed | failed | unavailable
deterministic_validation: passed | failed | unavailable
generated_at: ISO-8601
---
```

`confirmed` requires:

- semantic verification `passed`;
- deterministic validation `passed`;
- no unacknowledged critical gap.

## Pitfalls to avoid

- treating repeated same-model calls as independent truth checks;
- accepting a URL because it merely returns HTTP 200;
- rejecting a valid source solely because curl receives 403;
- using social engagement as factual authority;
- preferring a generic news article over a primary source for a release/API/legal claim;
- continuing rounds after the budget is exhausted;
- querying every social platform for every topic;
- allowing the Synthesist to generate URLs from memory;
- copying a stale `sources_count` into frontmatter;
- expanding a correct short report just to reach a target word count.
