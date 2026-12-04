# Verification and failure analysis

## Deterministic acceptance expectations

| Case | Expected priority | SLA due | Owner / note |
|---|---|---|---|
| INC-101 | P1 | 2026-11-18 09:20 | platform-oncall; breach at 09:30 |
| INC-102 | P4 | 2026-11-19 09:12 | it-helpdesk; no P1 page |
| INC-106 | P1 | 2026-11-18 10:21 | identity-oncall |
| INC-111 | P1 | 2026-11-18 11:45 | identity-oncall; rotation approval-gated |
| INC-112 | P1 | 2026-11-18 12:00 | platform-oncall; telemetry absent |
| INC-114 | NEEDS_TRIAGE | n/a | request severity and metrics |

## Failure handling

- Unknown incident ID: returns `incident_not_found` error and triage priority; no invented incident fields.
- Missing telemetry: diagnosis reports `NEEDS_INFORMATION`; no metrics are synthesized.
- Missing owner: retain null owner and surface for manual routing.
- Optional LLM/provider failure: adapter falls back to deterministic evidence-only result and exposes a `reason`/model status.
- Human rejects approval: action remains unexecuted and update records `ACTION_REJECTED`.
- Replayed update: idempotency key prevents duplicate local audit entry.

## Architecture comparison (qualitative baseline)

| Variant | Model calls | Workflow control | Main trade-off |
|---|---:|---|---|
| All LangGraph | 0 in deterministic baseline | Single graph | Simplest operations; less specialist separation |
| Independent CrewAI | 0 baseline / optional crew LLM calls | Crew kickoff | Focused multi-role diagnosis, not workflow owner |
| Independent AutoGen | 0 baseline / optional team turns | AgentChat team | Adversarial review, not workflow owner |
| Integrated | 0 baseline / optional calls per adapter | LangGraph | Strong separation of deterministic policy and agent reasoning |

Latency depends on model/provider and installed versions; this repository does not claim fabricated benchmark timings. Measure with `time.perf_counter()` in your environment for at least five cases before presenting performance claims.

## Demo discussion

1. P1 does not wait for CrewAI: the graph executes `immediate_escalation` before the diagnostic path.
2. SLA unit tests pass `now_iso` explicitly; they do not consult wall-clock time.
3. LangGraph resumes with the same thread ID and `Command(resume=...)` against the SQLite checkpoint.
4. Priority, SLA, owner, and permissions are deterministic. Diagnosis is a hypothesis and is explicitly labeled as such.

## Source-data discrepancy to disclose during review

The assignment acceptance text describes INC-112 as P1 from critical reported severity, but the supplied `incidents.csv` row has `reported_severity=unknown` and `affected_users` blank. The authoritative policy I1 says P1 requires reported severity `critical` or qualifying telemetry on a critical-tier service. INC-112 has no telemetry rows. Therefore this implementation returns `NEEDS_TRIAGE` for INC-112 rather than inventing a critical severity. Confirm with the instructor whether the CSV or acceptance scenario should be corrected.
