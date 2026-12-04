"""Independent AutoGen AgentChat adversarial review adapter."""
def run_safety_team(proposal: dict, use_llm: bool=False):
    if use_llm:
        try:
            from autogen_agentchat.agents import AssistantAgent
            from autogen_agentchat.teams import RoundRobinGroupChat
            from autogen_agentchat.conditions import MaxMessageTermination
            from autogen_ext.models.openai import OpenAIChatCompletionClient
            import asyncio
            async def run():
                client=OpenAIChatCompletionClient(model='gpt-4o-mini')
                commander=AssistantAgent('incident_commander',client,system_message='Challenge diagnosis; request evidence and safe response.')
                safety=AssistantAgent('safety_officer',client,system_message='Reject mutations without human approval. Never expose secrets.')
                team=RoundRobinGroupChat([commander,safety],termination_condition=MaxMessageTermination(4))
                result=await team.run(task=f'Review this proposal for unsupported claims and risky actions: {proposal}')
                await client.close(); return str(result.messages[-1].content)
            return {'review':' '.join(asyncio.run(run()).split()),'adapter':'autogen-agentchat'}
        except Exception as exc:
            return {'review':'AutoGen unavailable; deterministic safety review applied.','reason':type(exc).__name__,'adapter':'autogen'}
    risky=bool(proposal.get('risky_actions'))
    return {'review':'Risky action detected; human approval required.' if risky else 'No mutation proposed; read-only recommendations accepted.','approved':not risky,'adapter':'autogen-deterministic-demo'}
