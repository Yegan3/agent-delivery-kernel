# Reusable AI Delivery Kernel · One Kernel, Four Forms

**English** | [简体中文](README.zh-CN.md)

> A from-scratch demo repository built on **synthetic data**: turning one-off Agent deliveries into a
> reusable, deterministic kernel, then shaping that kernel into four real-world delivery forms.
>
> **No client names, no real table/field/enum values, no business definitions, no connection details.**
> Every example value is synthetic.

## The question this repo answers

In one team, four kinds of work — incident triage, reporting, development, platform configuration — often
end up with four separate sets of Agent rules. Those rules drift: triage says "never conclude without
evidence", reporting says "ship it first and reconcile later", development says "infer from general
engineering sense". Ask the same question differently and you get a different answer from the same data.

This repo takes the opposite approach: **write the contract once, let each form own its own workflow.**

## Four forms (each has a runnable demo)

| Form | What it is | Core mechanism | Try it |
|---|---|---|---|
| [mes-triage-kit](packages/mes-triage-kit/) | Incident triage chain | Confidence = the weakest link; no conclusion without real data rows | `python packages/mes-triage-kit/demo.py --sample --weak` |
| [mes-report-kit](packages/mes-report-kit/) | Three-piece report delivery | Metric-definition gate; environment bootstrap + auto-build + three-point self-check | `python packages/mes-report-kit/demo.py --sample` |
| [mes-insight-kit](packages/mes-insight-kit/) | Read-only executive analysis | Every conclusion graded by evidence level; weak ones go to "pending review" | `python packages/mes-insight-kit/demo.py --sample` |
| [mes-agent-kit](packages/mes-agent-kit/) | The four-form kernel | Free step count, unified contract; explicit out-of-scope refusal | `python packages/mes-agent-kit/demo.py --q "show me the yield dashboard"` |

All demos are dependency-free (standard library only), run standalone, and ship with **negative test cases** —
they actually refuse when they should.

### Version map (public demo ↔ local production package)

This repo shows **redacted demos**, not the production packages. Directory names match the production
`plugin.json: name`; the version column is the production package this demo corresponds to.

| Public package dir | Production package | Production version | What is public here |
|---|---|---|---|
| `packages/mes-agent-kit` | `mes-agent-kit` | v0.14.0 | Architecture & contract demo only |
| `packages/mes-triage-kit` | `mes-triage-kit` | v0.1.0 | Weakest-link scoring demo |
| `packages/mes-report-kit` | `mes-report-kit` | v0.1.0 | Metric-definition gate demo |
| `packages/mes-insight-kit` | `mes-insight-kit` | v0.1.0 | Evidence-grading demo |

Production packages contain platform-specific specs and are **never** published here. See
[docs/compliance.md](docs/compliance.md).

## What "one kernel" means

```
Shared contract (used by all four forms)
├── Unified envelope: step / status / reason / data / generated_at
├── Evidence levels: sql 1.00 > snapshot 0.95 > ast 0.90 > registry 0.85 > inferred 0.60 > llm 0.30
├── Weakest-link scoring: confidence = min(evidence), below the gate → clarify, never conclude
├── Degradation matrix: name what is missing, step by step; never skip silently
├── Read-only invariant: probes are SELECT-only; writes are executed by humans
└── Capability manifest: adding a capability is one declarative entry; kernel code stays untouched
```

Forms differ only in their **workflow definition**: triage runs seven steps, reporting runs a generation
chain, analysis runs conclusion grading, the full kit routes between all of them.
**A new form requires zero kernel changes.**

## Repository layout

```
Kernel layer
├── schemas/capabilities.yaml     Declarative capability manifest (input for diff / task cards)
├── scripts/kernel.py             One entry point: read-only audit / gap diff / checkpoints / finalize
└── tests/test_kernel.py          Dependency-free regression (read-only safety / diff / resume / finalize)

Four forms
├── packages/mes-triage-kit/          Incident triage chain (demo + README)
├── packages/mes-report-kit/          Three-piece report delivery
├── packages/mes-insight-kit/         Read-only executive analysis
└── packages/mes-agent-kit/           The four-form kernel and routing

Engineering notes
├── docs/ADR-001-monorepo.md      Why one monorepo instead of four repositories
├── docs/compliance.md            Redaction boundary for a public repo
└── examples/                     Synthetic workdir and a self-use evidence template
```

## Quick start

```bash
# Kernel: read-only audit, writes nothing
cp -r examples/workdir /tmp/demo-workdir
python scripts/kernel.py --workdir /tmp/demo-workdir --json

# Record a checkpoint (state is written only on explicit --step)
python scripts/kernel.py --workdir /tmp/demo-workdir \
  --step example_channel:probe:blocked --note "endpoint_unreachable" --json

# Finalization assertions (returns blocked instead of claiming success)
python scripts/kernel.py --workdir /tmp/demo-workdir --finalize --json

# Full regression
python -m unittest discover -s tests -v
```

## Design trade-offs (interview-ready)

1. **Three states, not one field.** Mixing "did the user decide to opt in" (persistent) with "is it
   reachable right now" (runtime) into one field means a failed probe wipes the field → treated as
   "never chosen" → the capability is silently skipped.
2. **Self-contained task cards.** An old session's context is frozen at startup; rules written only in the
   new version are invisible to it. So the workflow is emitted as a task card with every command and resume
   point, executed verbatim.
3. **Finalize is a verdict, not a milestone.** It requires unchanged hashes of protected files, unchanged
   coverage, and every capability either ready or explicitly declined — all three at once.
4. **Confidence is the minimum, not the mean.** Averaging makes "three strong signals plus one guess" look
   trustworthy.
5. **Refusal is a feature.** A single-form package that says "this is not my job" is more reliable than one
   that half-answers everything.

## Why a monorepo

All four forms share the same contract and kernel scripts. Four separate repositories would mean four copies
to keep in sync, four regression suites, and four redaction passes — exactly what the
"zero kernel changes per project" acceptance criterion exists to prevent.
See [docs/ADR-001-monorepo.md](docs/ADR-001-monorepo.md).
If independent repositories are ever needed, `git subtree split -P packages/xxx` extracts them without
paying that cost upfront.

## Scope and honesty

This repository demonstrates **engineering reliability and reusable design** — negative-path tests,
resumable checkpoints, finalization assertions, and adding capabilities without touching kernel code.
It does **not** demonstrate production outcomes. All demo data is synthetic; real-world results require
post-deployment tracking, for which `examples/self-use-log.csv` is the template.

The redaction boundary (what may enter a public repo and what never does) is documented in
[docs/compliance.md](docs/compliance.md).

> Package-level READMEs and code comments are currently in Chinese. Architecture decisions, the compliance
> boundary, and this overview are available in English.

## License

MIT
