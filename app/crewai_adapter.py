"""Independent CrewAI diagnosis adapter. Falls back safely if optional packages/model unavailable."""
def run_diagnosis_crew(context: dict, use_llm: bool=False):
    if use_llm:
        try:
            from crewai import Agent, Task, Crew, Process
            from langchain_openai import ChatOpenAI
            llm=ChatOpenAI(model='gpt-4o-mini',temperature=0)
            analyst=Agent(role='Telemetry Analyst',goal='Summarize supplied incident evidence without inventing metrics',backstory='Evidence-first SRE analyst',llm=llm,verbose=False)
            specialist=Agent(role='Service Specialist',goal='Recommend safe read-only checks',backstory='SRE specialist',llm=llm,verbose=False)
            task=Task(description=f"Analyze only this context and propose a hypothesis plus read-only checks: {context}",expected_output='Evidence-based hypothesis and safe checks',agent=analyst)
            task2=Task(description='Review the analysis for unsupported claims and keep recommendations read-only.',expected_output='Final diagnosis and checks',agent=specialist,context=[task])
            return {'diagnosis_status':'HYPOTHESIS','output':str(Crew(agents=[analyst,specialist],tasks=[task,task2],process=Process.sequential,verbose=False).kickoff()),'adapter':'crewai'}
        except Exception as exc:
            return {'diagnosis_status':'FALLBACK','output':'CrewAI unavailable; deterministic diagnosis used.','reason':type(exc).__name__,'adapter':'crewai'}
    return {'diagnosis_status':'HYPOTHESIS','output':f"Evidence-based diagnosis for {context.get('service')}: {context.get('description')}. Verify with supplied telemetry and runbook; no root cause asserted.",'safe_checks':context.get('safe_checks',[]),'adapter':'crewai-deterministic-demo'}
