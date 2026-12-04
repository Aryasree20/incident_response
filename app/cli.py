import argparse,json
from .graph import run_incident,resume_incident
p=argparse.ArgumentParser(description='IT Incident Triage Orchestrator'); p.add_argument('--incident',default='INC-101'); p.add_argument('--now',default='2026-11-18T09:30:00'); p.add_argument('--note',default=''); p.add_argument('--thread',default=None); p.add_argument('--resume',choices=['approve','reject']); a=p.parse_args()
if a.resume: result=resume_incident(a.thread or a.incident,a.resume=='approve')
else: result=run_incident(a.incident,a.now,a.note,a.thread)
print(json.dumps(result,indent=2,default=str))
