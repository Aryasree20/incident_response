from app.crewai_adapter import run_diagnosis_crew
from app.autogen_adapter import run_safety_team
ctx={'service':'payments','description':'checkout API 5xx for most transactions','telemetry':[{'metric':'5xx_rate','value':'35','unit':'%'}],'safe_checks':['Inspect error logs and database health']}
crew=run_diagnosis_crew(ctx); print('CREWAI INDEPENDENT OUTPUT:',crew)
review=run_safety_team({'diagnosis':crew,'risky_actions':['service restart']}); print('AUTOGEN INDEPENDENT OUTPUT:',review)
