import json
from app.graph import run_incident
cases=[('INC-101','2026-11-18T09:30:00'),('INC-102','2026-11-18T10:00:00'),('INC-106','2026-11-18T10:20:00'),('INC-111','2026-11-18T11:40:00'),('INC-112','2026-11-18T12:00:00'),('INC-114','2026-11-18T12:30:00')]
for iid,now in cases:
    result=run_incident(iid,now,thread_id=iid+'-demo')
    print(json.dumps({'case':iid,'result':result},default=str))
