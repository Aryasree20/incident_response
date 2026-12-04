"""Optional LangChain layer: validated structured explanation, never policy authority."""
from pydantic import BaseModel, Field
class DiagnosisSummary(BaseModel):
    hypothesis: str
    read_only_checks: list[str]=Field(default_factory=list)
    confidence: str='low'
def summarize_with_langchain(context: dict, model_name: str|None=None):
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
        llm=ChatOpenAI(model=model_name or 'gpt-4o-mini',temperature=0)
        structured=llm.with_structured_output(DiagnosisSummary)
        prompt=ChatPromptTemplate.from_messages([('system','Use only supplied evidence. Never invent metrics. Suggest read-only checks only.'),('human','Context: {context}')])
        return structured.invoke(prompt.format_messages(context=str(context))).model_dump()
    except Exception as exc:
        return {'hypothesis':'LLM unavailable; deterministic evidence summary only.','read_only_checks':context.get('safe_checks',[]),'confidence':'low','model_status':f'not_used:{type(exc).__name__}'}
