# Group 2 — IT Incident Triage and Response Orchestrator

A Python 3.11+ reference implementation of the supplied Group 2 assignment. LangGraph owns the workflow; deterministic Python rules own priority/SLA/permissions; CrewAI and AutoGen are separate adapters; external actions are mocked and audited locally.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # optional; no key needed for deterministic demo
python -m app.cli --incident INC-101 --now 2026-11-18T09:30:00
pytest -q
```

## Run examples

```bash
python examples/run_cases.py
python examples/independent_adapters.py
```

Expected policy checks: INC-101 P1 due 09:20 breached, owner platform-oncall; INC-102 P4; INC-106 P1 due 10:21; INC-111 P1 with credential rotation approval-gated; INC-112 P1 with missing telemetry; INC-114 NEEDS_TRIAGE.

## Approval interrupt / resume

INC-111 requires human approval for credential rotation. Run once, then resume the same thread:

```python
from app.graph import run_incident, resume_incident
run_incident('INC-111','2026-11-18T11:40:00',thread_id='INC-111-approval-demo')
resume_incident('INC-111-approval-demo', approved=False)
```

The graph uses LangGraph's SQLite checkpointer and `interrupt()`/`Command(resume=...)`. It never executes the risky action, even after approval; approval only authorizes a human operator to perform it. Keep the same `thread_id` to resume.

## Architecture

```mermaid
flowchart TD
  A([START]) --> B[load_event]
  B --> C[policy_priority_and_sla]
  C --> D{route_by_priority}
  D -->|P1| E[immediate_escalation]
  D -->|P2-P4| F[gather_telemetry]
  D -->|unknown| G[needs_triage]
  E --> F --> H[crewai_diagnosis]
  H --> I[autogen_safety_review]
  I --> J{approval required?}
  J -->|yes| K[human interrupt]
  J -->|no| L[publish mock update]
  K --> L
  G --> L --> M([END])
```

P1 owner escalation is a deterministic immediate branch before specialist diagnosis. Priority/SLA are never delegated to an LLM. Missing telemetry is explicitly surfaced. A `NEEDS_TRIAGE` incident asks for evidence rather than inventing priority.

## Framework responsibilities

- **LangGraph:** typed state, graph routing, conditional edges, approval interrupt, SQLite checkpoint and resume.
- **LangChain:** optional structured Pydantic output adapter for evidence summaries; it is intentionally not a policy engine.
- **CrewAI:** independent telemetry analyst + service specialist crew adapter (`run_diagnosis_crew`).
- **AutoGen AgentChat:** independent incident commander + safety officer review adapter (`run_safety_team`).

The default demo uses deterministic adapter fallbacks so it runs without API credentials. Optional LLM paths are opt-in by calling adapter functions with `use_llm=True` and configuring provider credentials. Install framework extras from requirements; provider/model compatibility can vary by installed framework version.

## Data and evidence

The supplied CSV/MD files are copied unchanged into `data/`. Evidence IDs cite telemetry incident/metric rows, policy clause I1, or runbook IDs. The app does not include secret values in logs or prompts; the sample credential exposure record contains no actual secret value.

## Safety and reliability notes

- All external effects are local mock audit entries in `examples/audit_log.jsonl`.
- Idempotency key is `incident_id:state-version` (`v1` in this demo).
- No service restart, rollback, credential rotation, customer contact, payment, or ticket mutation is executed.
- Missing owner is represented as `None`; do not guess an owner.
- P1 notification is independent of model latency.
- This exercise implementation uses SQLite checkpointing and basic logging. For production, add bounded retry wrappers, explicit node timeouts, durable shared storage, auth, metrics, and a transactional outbox.

## Tests and limitations

`pytest -q` covers deterministic priority and SLA rules, midnight rollover, supplied dataset presence, and missing telemetry. Integration tests requiring model services are deliberately not run by default. The independent CrewAI/AutoGen functions demonstrate their adapter contracts; to demonstrate real agent execution use `use_llm=True` and valid credentials.

### Important source inconsistency

The supplied acceptance scenario says INC-112 should be P1 from reported critical severity, but the supplied CSV actually records `reported_severity=unknown`, blank affected users, and no telemetry. Per the assignment's instruction to treat policy as authoritative and not invent missing values, this implementation returns `NEEDS_TRIAGE`. See `docs/verification.md` and clarify the expected fixture with your instructor.
