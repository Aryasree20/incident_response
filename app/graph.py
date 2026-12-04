import json, logging, hashlib, sqlite3
from pathlib import Path
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langgraph.checkpoint.sqlite import SqliteSaver
from .state import IncidentState
from .data_access import get_incident,get_service,get_telemetry,get_runbook
from .rules import calculate_priority,calculate_sla,detect_missing
from .crewai_adapter import run_diagnosis_crew
from .autogen_adapter import run_safety_team
from .approval import request_human_approval
logging.basicConfig(level=logging.INFO)
LOG=logging.getLogger('incident-orchestrator')
AUDIT=Path(__file__).resolve().parents[1]/'examples'/'audit_log.jsonl'
def load_event(s):
    inc=get_incident(s['incident_id'])
    if not inc: return {'errors':[f"incident_not_found:{s['incident_id']}"], 'priority':'NEEDS_TRIAGE'}
    svc=get_service(inc['service']) or {'service':inc['service'],'business_tier':'unknown','primary_owner':None}
    tel=get_telemetry(s['incident_id'])
    return {'incident':inc,'service':svc,'telemetry':tel,'runbook':get_runbook(inc['service'],inc['description']),'owner':svc.get('primary_owner'),'errors':[]}
def policy_priority_and_sla(s):
    p,ev=calculate_priority(s['incident'],s['service'],s['telemetry'])
    due,breach=calculate_sla(s['incident']['created_at'],p,s['now_iso'])
    missing=detect_missing(s['telemetry'])
    if p=='P1' and s['incident']['service']=='payments' and not s['telemetry']: missing.append('payment telemetry needed to quantify outage')
    return {'priority':p,'sla_due':due,'sla_breached':breach,'evidence':ev,'missing_evidence':missing,'correlation_id':hashlib.sha256((s['incident_id']+s.get('thread_id','')).encode()).hexdigest()[:16]}
def route_by_priority(s):
    if s['priority']=='P1': return 'immediate_escalation'
    if s['priority']=='NEEDS_TRIAGE': return 'needs_triage'
    return 'gather_telemetry'
def immediate_escalation(s):
    return {'escalation_status':'P1_PAGE_QUEUED','page_owner':s.get('owner')}
def needs_triage(s):
    return {'escalation_status':'NEEDS_TRIAGE','diagnosis':{'diagnosis_status':'NEEDS_INFORMATION','hypothesis':'Insufficient evidence; request missing metrics.','missing_evidence':s.get('missing_evidence',[])}}
def gather_telemetry(s):
    rb=s.get('runbook') or {}
    return {'missing_evidence':detect_missing(s.get('telemetry',[])),'safe_checks':[rb['safe_first_action']] if rb.get('safe_first_action') and rb.get('requires_approval')=='no' else ['Collect service telemetry and inspect relevant logs']}
def crewai_diagnosis(s):
    ctx={'service':s['incident']['service'],'description':s['incident']['description'],'telemetry':s['telemetry'],'safe_checks':s.get('safe_checks',[]),'runbook':s.get('runbook')}
    result=run_diagnosis_crew(ctx)
    if s.get('priority')=='P1' and s.get('diagnosis',{}).get('diagnosis_status')=='NEEDS_INFORMATION': return {}
    return {'diagnosis':result}
def autogen_safety_review(s):
    diagnosis=s.get('diagnosis',{})
    desc=s.get('incident',{}).get('description','').lower()
    risky=[]
    if 'token exposed' in desc or 'secret' in desc: risky=['credential rotation']
    if s.get('runbook',{}).get('requires_approval')=='yes': risky.append(s['runbook'].get('safe_first_action','runbook action'))
    review=run_safety_team({'diagnosis':diagnosis,'risky_actions':risky})
    return {'safety_review':review,'approval_required':bool(risky),'pending_action':', '.join(risky) if risky else None}
def approval_gate(s):
    if not s.get('approval_required'): return 'publish'
    return 'approval'
def approval_interrupt(s):
    decision=request_human_approval(s)
    approved=decision.get('approved') if isinstance(decision,dict) else bool(decision)
    return {'approval_decision':'approved' if approved else 'rejected','action_executed':False,'escalation_status':'APPROVED_FOR_HUMAN_EXECUTION' if approved else 'ACTION_REJECTED'}
def publish_mock_incident_update(s):
    # Idempotency key: incident_id + state version; JSONL audit append only once.
    version='v1'; key=f"{s['incident_id']}:{version}"
    existing=set()
    if AUDIT.exists():
        for line in AUDIT.read_text().splitlines():
            try: existing.add(json.loads(line).get('idempotency_key'))
            except Exception: pass
    payload={'idempotency_key':key,'incident_id':s['incident_id'],'priority':s.get('priority'),'owner':s.get('owner'),'sla_due':s.get('sla_due'),'sla_breached':s.get('sla_breached'),'escalation_status':s.get('escalation_status','NORMAL_QUEUE'),'approval_required':s.get('approval_required',False),'approval_decision':s.get('approval_decision'),'diagnosis_status':s.get('diagnosis',{}).get('diagnosis_status','HYPOTHESIS'),'action_executed':False}
    if key not in existing:
        AUDIT.parent.mkdir(parents=True,exist_ok=True)
        with AUDIT.open('a') as f: f.write(json.dumps(payload)+'\n')
    return {'update':payload}
_CHECKPOINT_CONNECTIONS = {}
def build_graph(db_path='examples/checkpoints.sqlite'):
    Path(db_path).parent.mkdir(parents=True,exist_ok=True)
    builder=StateGraph(IncidentState)
    for name,fn in [('load_event',load_event),('policy_priority_and_sla',policy_priority_and_sla),('immediate_escalation',immediate_escalation),('needs_triage',needs_triage),('gather_telemetry',gather_telemetry),('crewai_diagnosis',crewai_diagnosis),('autogen_safety_review',autogen_safety_review),('approval_interrupt',approval_interrupt),('publish_mock_incident_update',publish_mock_incident_update)]: builder.add_node(name,fn)
    builder.add_edge(START,'load_event'); builder.add_edge('load_event','policy_priority_and_sla')
    builder.add_conditional_edges('policy_priority_and_sla',route_by_priority,{'immediate_escalation':'immediate_escalation','needs_triage':'needs_triage','gather_telemetry':'gather_telemetry'})
    builder.add_edge('immediate_escalation','gather_telemetry'); builder.add_edge('gather_telemetry','crewai_diagnosis'); builder.add_edge('crewai_diagnosis','autogen_safety_review')
    builder.add_conditional_edges('autogen_safety_review',approval_gate,{'approval':'approval_interrupt','publish':'publish_mock_incident_update'})
    builder.add_edge('approval_interrupt','publish_mock_incident_update'); builder.add_edge('needs_triage','publish_mock_incident_update'); builder.add_edge('publish_mock_incident_update',END)
    # Keep the SQLite connection alive for the lifetime of the compiled graph.
    conn=_CHECKPOINT_CONNECTIONS.get(db_path)
    if conn is None:
        conn=sqlite3.connect(db_path,check_same_thread=False)
        _CHECKPOINT_CONNECTIONS[db_path]=conn
    checkpointer=SqliteSaver(conn)
    checkpointer.setup()
    return builder.compile(checkpointer=checkpointer)
def run_incident(incident_id,now_iso,note='',thread_id=None,db_path='examples/checkpoints.sqlite'):
    graph=build_graph(db_path); tid=thread_id or incident_id
    config={'configurable':{'thread_id':tid}}
    return graph.invoke({'incident_id':incident_id,'now_iso':now_iso,'note':note,'thread_id':tid},config)
def resume_incident(thread_id,approved,db_path='examples/checkpoints.sqlite'):
    graph=build_graph(db_path); return graph.invoke(Command(resume={'approved':approved}),{'configurable':{'thread_id':thread_id}})
