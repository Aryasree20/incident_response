from typing import TypedDict, Any
class IncidentState(TypedDict, total=False):
    incident_id: str; now_iso: str; note: str; thread_id: str
    incident: dict; service: dict; telemetry: list; runbook: dict | None
    priority: str; sla_due: str | None; sla_breached: bool | None
    evidence: list; missing_evidence: list; owner: str | None
    escalation_status: str; diagnosis: dict; safety_review: dict
    approval_required: bool; approval_decision: str | None
    pending_action: str | None; action_executed: bool
    update: dict; errors: list; correlation_id: str
