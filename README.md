# Hybrid Deep Research — Reliability Fork

A budget-aware, evidence-first deep-research skill for AI agents.

This fork keeps the original multi-round director/investigator architecture, but tightens the parts that most affect reliability and cost:

- source routing is demand-driven rather than automatically broad;
- research has explicit global budgets for queries, fetches, investigators, and verification retries;
- source authority is evaluated against the **claim being made**, not a fixed universal score;
- synthesis can cite only sources present in a frozen evidence registry;
- HTTP failures distinguish dead, restricted, rate-limited, and transient URLs;
- report length follows the evidence instead of a minimum word-count target;
- citation coverage, source counts, source IDs, and source URLs are checked by a deterministic standard-library validator.

## Why this fork exists

Multi-agent research can improve breadth, but repeated calls to the same model are not independent verification. A critic and a verifier can still reproduce the same interpretation error as the investigator or synthesist.

The pipeline therefore separates two different ideas:

1. **LLM review** — useful for semantic checks, contradictions, missing context, and whether a source actually supports a claim.
2. **Deterministic validation** — useful for invariants that should never depend on model judgment: source IDs must exist, source URLs must come from gathered evidence, factual paragraphs need citations, and metadata counts must match the report.

A report is marked `confirmed` only when both layers pass.

## Architecture

```text
User request
  ↓
Research brief + source routing + budget
  ↓
Director
  ↓
Investigators (web / social / GitHub as needed)
  ↓
Evidence registry + gap analysis
  ↓
Critic (on-demand in moderate, mandatory in exhaustive)
  ↓
Director decision: continue / synthesize
  ↓
Synthesist (registry IDs only; no new URLs)
  ↓
HTTP classification + semantic verifier
  ↓
Deterministic report validator
  ↓
Final report
```

## Research modes and hard budgets

Budgets are **global per run**, not per subtopic. Hitting a budget forces synthesis with explicit gaps instead of silently exceeding cost.

| Mode | Max rounds | Max subtopics | Query budget | Page/API fetch budget | Investigator calls | Verification retries | Critic |
|---|---:|---:|---:|---:|---:|---:|---|
| `surface` | 1 | 3 | 8 | 8 | 3 | 0 | no |
| `moderate` | 2 | 4 | 16 | 16 | 8 | 1 | only when needed |
| `exhaustive` | 3 | 5 | 30 | 30 | 15 | 2 | yes |
| `maximum` | 4 | 5 | 40 | 40 | 20 | 3 | yes |

`moderate` is the default. `maximum` is used only when the user explicitly asks for maximum coverage or four rounds.

## Source routing

Traditional web search is the default evidence source. Other sources are added only when they can answer a specific research need:

- **GitHub** — repositories, releases, commits, issues, implementation status, developer tooling.
- **Reddit / Hacker News / X / YouTube** — sentiment, adoption anecdotes, reactions, community problems, demonstrations, or breaking discussion.
- **Social sources are not queried by default** for ordinary factual or technical questions.

Social evidence is never promoted to factual authority merely because engagement is high.

## Claim-aware source authority

There is no fixed global formula such as “news = 0.7, repo = 0.6”. Authority depends on the claim:

| Claim | Preferred evidence |
|---|---|
| version, release, API behavior | official docs, changelog, release, canonical repo |
| legal/regulatory status | regulator, court, official registry, primary filing |
| company announcement | company filing or official announcement, then independent reporting |
| scientific result | original paper/data, then high-quality review |
| security vulnerability | advisory/CVE, maintainer disclosure, patch/commit |
| price/availability | first-party live listing or authoritative live feed |
| adoption/community sentiment | survey/telemetry when available; social discussion as qualitative evidence |
| historical event | primary archive or high-quality reference/history source |

When sources conflict, the synthesist explains the conflict and prefers the source that is most authoritative **for that specific claim**.

## Evidence registry

Before synthesis, all usable findings are normalized into:

```json
{
  "sources": [
    {
      "id": "S1",
      "title": "Example source",
      "url": "https://example.com/source",
      "date": "2026-08-10",
      "source_type": "official_docs",
      "claim_classes": ["release"],
      "http_status": "ok",
      "finding_files": ["raw_findings/example.md"]
    }
  ]
}
```

The registry is frozen before final synthesis. The synthesist may cite `[S1]`, `[S2]`, etc., but may not invent a new URL or source ID.

## HTTP status semantics

URL accessibility is not the same as URL validity:

- `200–399` → `ok` after following redirects and recording the final URL;
- `404` / `410` → `dead`;
- `401` / `403` → `restricted` — **not dead**;
- `429` → `rate_limited`;
- `5xx` → `transient_error`;
- timeout / DNS / TLS failure → `network_error`.

A restricted source can remain in the report if its evidence was successfully gathered earlier. The report must disclose the current access limitation.

## Deterministic report validation

`scripts/verify_report.py` uses only the Python standard library.

It checks invariants that should not be delegated to an LLM:

- every citation ID used in the report exists in the evidence registry;
- every source listed in the report exists in the registry and keeps the same URL;
- factual prose paragraphs contain at least one `[S#]` citation unless explicitly marked `Method:` or `Note:`;
- raw URLs do not appear in narrative sections;
- duplicate source IDs are rejected;
- `sources_count` equals the number of source entries actually published;
- a report cannot claim `status: confirmed` unless semantic verification and deterministic validation are both `passed`.

Run it with:

```bash
python3 scripts/verify_report.py \
  .hybrid-research/<slug>/<slug>.md \
  --registry .hybrid-research/<slug>/source_registry.json
```

The pipeline runs this automatically when Python 3 is available. If deterministic validation cannot run, the report must be marked `unverified_gaps`, never `confirmed`.

## Installation

### Hermes Agent

Copy the repository into the Hermes skills directory:

```bash
cp -r hybrid-deep-research ~/.hermes/skills/research/
```

No third-party Python packages are required. Python 3 is used only for the deterministic validator.

### Other agent frameworks

`SKILL.md` contains the orchestration procedure and `references/roles.md` contains role prompts. Adapt the delegation/tool names to LangGraph, CrewAI, AutoGen, OpenAI Agents SDK, or another framework.

## Output

Each run writes:

```text
.hybrid-research/<slug>/
├── <slug>.md
├── source_registry.json
├── state.json
└── raw_findings/
```

Recommended report frontmatter:

```yaml
---
status: confirmed | unverified_gaps
topic: ...
rounds: 2
sources_count: 12
verification: passed | failed | unavailable
deterministic_validation: passed | failed | unavailable
generated_at: 2026-08-10T12:00:00Z
---
```

`sources_count` must be calculated from the final source list. It is never copied from an intermediate counter.

## Limitations

- All delegated roles can still use the same underlying model, so their semantic judgments are correlated.
- Deterministic validation proves structural citation integrity, not truth.
- Social-platform access remains subject to authentication, anti-bot restrictions, and rate limits.
- Search snippets can be incomplete; high-impact claims should be verified against primary sources whenever possible.
- A report with limited evidence should be concise and explicit about gaps; the pipeline never expands text merely to hit a word-count target.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT, matching the upstream repository.
