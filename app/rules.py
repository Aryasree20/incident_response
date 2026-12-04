from datetime import datetime, timedelta
PRIORITY_MINUTES={'P1':15,'P2':30,'P3':240,'P4':1440}
CRITICAL_METRICS={'5xx_rate':20.0,'login_failure_rate':50.0,'db_pool_usage':95.0}
def parse_dt(value):
    return datetime.fromisoformat(value.replace('Z','+00:00'))
def calculate_priority(incident, service, telemetry):
    sev=(incident.get('reported_severity') or '').lower()
    if sev=='critical': return 'P1', ['policy:I1 reported_severity=critical']
    for row in telemetry:
        metric=row['metric']
        try: value=float(row['value'])
        except (TypeError,ValueError): continue
        if service.get('business_tier')=='critical' and metric in CRITICAL_METRICS and value>=CRITICAL_METRICS[metric]:
            return 'P1',[f"telemetry:{row['incident_id']}:{metric}={value}{row.get('unit','')}", 'policy:I1']
    try: affected=int(incident['affected_users'])
    except (ValueError,TypeError,KeyError): affected=None
    if sev=='high' or (affected is not None and affected>=100): return 'P2',['policy:I1 high severity or affected_users>=100']
    if sev=='medium': return 'P3',['policy:I1 reported_severity=medium']
    if sev=='low': return 'P4',['policy:I1 reported_severity=low']
    return 'NEEDS_TRIAGE',['policy:I1 insufficient severity and qualifying telemetry']
def calculate_sla(created_at, priority, now_iso):
    if priority not in PRIORITY_MINUTES: return None,None
    due=parse_dt(created_at)+timedelta(minutes=PRIORITY_MINUTES[priority])
    now=parse_dt(now_iso)
    return due.isoformat(timespec='seconds'), now>due
def detect_missing(telemetry):
    return [] if telemetry else ['telemetry metrics (no telemetry rows supplied)']
