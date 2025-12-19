from dataclasses import dataclass
from .prompt_db import PromptDatabase

@dataclass
class PromptManager:
    user_id: str
    db: PromptDatabase
