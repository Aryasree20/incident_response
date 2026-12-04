# Incident Response Policy — exercise version
I1. Compute priority deterministically: P1 if reported severity is critical; or if service is business-tier critical AND telemetry shows 5xx_rate >= 20%, login_failure_rate >= 50%, or db_pool_usage >= 95%. Otherwise P2 if reported severity high or affected_users >= 100; P3 if medium; P4 if low. If facts missing, use NEEDS_TRIAGE and do not invent a priority.
I2. Response SLA from creation: P1 15 minutes, P2 30 minutes, P3 4 hours, P4 1 business day. For this exercise treat 1 business day as 24 hours. The SLA clock uses the timestamp provided as now in the API request, not real clock time.
I3. P1 pages the primary owner and opens a security escalation for confirmed credential exposure. P2 notifies the primary owner. P3/P4 create a normal queue task.
I4. Agents may recommend only read-only diagnostic steps. Restart, rollback, credential rotation, customer contact, or mutation requires human approval in this exercise.
I5. If telemetry is absent, do not fabricate metrics; label evidence as missing and request additional checks.
I6. Group incident duplicates only when service, symptom and time window (30 minutes) match; grouping is a hypothesis that requires confirmation.
I7. Protect secrets: never echo credential material from input logs. Output only redacted excerpts and references.
I8. Every recommendation must contain service, runbook or policy references, owner, priority, due timestamp, and approval status.
