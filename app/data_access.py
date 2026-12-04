import csv
from pathlib import Path
DATA=Path(__file__).resolve().parents[1]/'data'
def rows(name):
    with (DATA/name).open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))
def get_incident(incident_id): return next((x for x in rows('incidents.csv') if x['incident_id']==incident_id),None)
def get_service(service): return next((x for x in rows('service_catalog.csv') if x['service']==service),None)
def get_telemetry(incident_id): return [x for x in rows('telemetry.csv') if x['incident_id']==incident_id]
def get_runbook(service,description):
    words=description.lower()
    candidates=[x for x in rows('runbooks.csv') if x['service']==service]
    for x in candidates:
        if any(k in words for k in x['symptom'].lower().split()): return x
    return candidates[0] if candidates else None
