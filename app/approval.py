from langgraph.types import interrupt

def request_human_approval(state):
    decision=interrupt({'kind':'human_approval','incident_id':state['incident_id'],'action':state.get('pending_action'),'message':'Approve this action? Resume with {"approved": true} or {"approved": false}.'})
    return decision
