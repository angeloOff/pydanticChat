import aiosqlite
import json
import uuid
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

@dataclass
class PromptData:
    user_id: str
    core_persona: str
    dynamic_guidelines: str
    version: int
    created_at: str

@dataclass
class Session:
    id: str
    user_id: str
    title: str
    created_at: str

@dataclass
class Message:
    id: int
    session_id: str
    role: str
    content: str
    timestamp: str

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
            
            # Session Tables
            await db.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    title TEXT,
                    created_at TIMESTAMP
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    timestamp TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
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

    # --- Session Management ---

    async def create_session(self, user_id: str, title: str = "New Chat") -> str:
        session_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO sessions (id, user_id, title, created_at) VALUES (?, ?, ?, ?)",
                (session_id, user_id, title, datetime.now().isoformat())
            )
            await db.commit()
        return session_id

    async def get_sessions(self, user_id: str) -> List[Session]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,)
            )
            rows = await cursor.fetchall()
            return [
                Session(
                    id=row['id'],
                    user_id=row['user_id'],
                    title=row['title'],
                    created_at=row['created_at']
                ) for row in rows
            ]

    async def delete_session(self, session_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            await db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            await db.commit()
            
    async def save_message(self, session_id: str, role: str, content: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
                (session_id, role, content, datetime.now().isoformat())
            )
            await db.commit()

    async def get_messages(self, session_id: str) -> List[Message]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC",
                (session_id,)
            )
            rows = await cursor.fetchall()
            return [
                Message(
                    id=row['id'],
                    session_id=row['session_id'],
                    role=row['role'],
                    content=row['content'],
                    timestamp=row['timestamp']
                ) for row in rows
            ]
