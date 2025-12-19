import aiosqlite
import json
from typing import Optional, List, Dict
from dataclasses import dataclass
from datetime import datetime

@dataclass
class PromptData:
    user_id: str
    core_persona: str
    dynamic_guidelines: str
    version: int
    created_at: str

class PromptDatabase:
    def __init__(self, db_path: str = "prompts.db"):
        self.db_path = db_path

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS prompts (
                    user_id TEXT,
                    version INTEGER,
                    core_persona TEXT,
                    dynamic_guidelines TEXT,
                    created_at TIMESTAMP,
                    PRIMARY KEY (user_id, version)
                )
            """)
            await db.commit()

    async def get_latest_prompt(self, user_id: str) -> Optional[PromptData]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM prompts WHERE user_id = ? ORDER BY version DESC LIMIT 1",
                (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                return PromptData(
                    user_id=row['user_id'],
                    core_persona=row['core_persona'],
                    dynamic_guidelines=row['dynamic_guidelines'],
                    version=row['version'],
                    created_at=row['created_at']
                )
            return None

    async def save_prompt(self, user_id: str, core_persona: str, dynamic_guidelines: str) -> int:
        current = await self.get_latest_prompt(user_id)
        new_version = (current.version + 1) if current else 1
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO prompts (user_id, version, core_persona, dynamic_guidelines, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, new_version, core_persona, dynamic_guidelines, datetime.now().isoformat())
            )
            await db.commit()
        return new_version

    async def get_history(self, user_id: str) -> List[PromptData]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM prompts WHERE user_id = ? ORDER BY version DESC",
                (user_id,)
            )
            rows = await cursor.fetchall()
            return [
                PromptData(
                    user_id=row['user_id'],
                    core_persona=row['core_persona'],
                    dynamic_guidelines=row['dynamic_guidelines'],
                    version=row['version'],
                    created_at=row['created_at']
                ) for row in rows
            ]
