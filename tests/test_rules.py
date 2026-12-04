from app.rules import calculate_priority,calculate_sla

def test_priority_critical(): assert calculate_priority({'reported_severity':'critical'},{'business_tier':'critical'},[])[0]=='P1'
def test_priority_telemetry(): assert calculate_priority({'reported_severity':'high'},{'business_tier':'critical'},[{'incident_id':'x','metric':'db_pool_usage','value':'99','unit':'%'}])[0]=='P1'
def test_priority_triage(): assert calculate_priority({'reported_severity':'unknown','affected_users':'1'},{'business_tier':'critical'},[])[0]=='NEEDS_TRIAGE'
def test_sla_uses_created_at_and_breach():
    due,breached=calculate_sla('2026-11-18T09:05:00','P1','2026-11-18T09:30:00')
    assert due=='2026-11-18T09:20:00' and breached is True
def test_sla_midnight():
    due,_=calculate_sla('2026-11-18T23:55:00','P1','2026-11-19T00:01:00')
    assert due=='2026-11-19T00:10:00'
