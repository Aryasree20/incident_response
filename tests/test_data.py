from app.data_access import get_incident,get_telemetry

def test_all_15_incidents_present(): assert all(get_incident(f'INC-{i:03d}') for i in range(101,116))
def test_incident_112_has_no_telemetry(): assert get_telemetry('INC-112')==[]
