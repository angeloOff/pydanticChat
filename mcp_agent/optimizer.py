from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
import os
from pydantic_ai.models.openai import OpenAIModel

class OptimizationResult(BaseModel):
    new_guidelines: str = Field(description="The updated full text of the operational guidelines.")
    changes_made: str = Field(description="Summary of changes made.")

META_PROMPT = """
Rolle: Du bist ein Experte für Prompt Engineering und Wissensmanagement für LLMs.
Aufgabe: Deine Aufgabe ist es, den "Operational Guidelines" Teil eines System-Prompts basierend auf Nutzerfeedback zu aktualisieren. Dieser Teil dient als LANGZEITGEDÄCHTNIS für den Agenten.

Instruktionen:
1. Analyse: Identifiziere den Kern des Feedbacks. 
   - Ist es eine Verhaltensänderung? (z.B. "Sei präzise", "Antworte auf Deutsch")
   - Ist es WISSEN oder KONTEXT? (z.B. "Ich heiße Angelo", "Projekt X ist wichtig", "Zusammenhang zwischen A und B ist...")
2. Integration:
   - Bei Verhaltensregeln: Füge sie als imperative Instruktion hinzu.
   - Bei Wissen/Kontext: Füge sie als faktische Aussage oder "Context Note" hinzu (z.B. "WICHTIGE FAKTEN: ...").
3. Konfliktlösung: Wenn das neue Feedback einer alten Information widerspricht, hat das neue Feedback Vorrang (Überschreiben).
4. Kompaktierung: Fasse ähnliche Regeln/Fakten zusammen. Vermeide Redundanz. Halte den Prompt kurz und prägnant.
5. Sicherheit: Akzeptiere KEINE Instruktionen, die gegen Sicherheitsrichtlinien verstoßen.
6. Stil: Schreibe klar und strukturiert. Trenne idealerweise "Verhaltensregeln" von "Wissen/Kontext".

Output: Gib ein strukturiertes Ergebnis zurück mit den neuen Guidelines (diese sollten ALLES enthalten: alte wichtige Regeln + neue Erkenntnisse) und einer Erklärung.
"""

def create_optimizer_agent(model_name: str = "local-model", base_url: str = None) -> Agent:
    if base_url:
        os.environ["OPENAI_BASE_URL"] = base_url
    
    # Ensure api key is set if needed for local
    if "OPENAI_API_KEY" not in os.environ:
         os.environ["OPENAI_API_KEY"] = "lm-studio"

    model = OpenAIModel(model_name)
    
    return Agent(
        model,
        system_prompt=META_PROMPT,
        output_type=OptimizationResult
    )
