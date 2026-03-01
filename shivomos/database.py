"""
Database layer for AI Agent Orchestrator.
Provides async SQLite access with clean abstraction.
"""

import os
import logging
import aiosqlite
from typing import Optional, List, Dict, Any
from datetime import datetime
from contextlib import asynccontextmanager
from pathlib import Path

from .config import get_settings


logger = logging.getLogger("shivomos.database")


class Database:
    """
    Async SQLite database manager with connection pooling.
    Handles all database operations for the orchestrator.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the database manager.
        
        Args:
            db_path: Optional path to database file. 
                     Defaults to settings.database_url path.
        """
        settings = get_settings()
        
        # Extract file path from URL if using sqlite+aiosqlite://
        if db_path is None:
            db_url = settings.database_url
            if db_url.startswith("sqlite+aiosqlite:///"):
                db_path = db_url.replace("sqlite+aiosqlite:///", "")
            else:
                db_path = "./data/orchestrator.db"
        
        self.db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None
        
        # Ensure directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    async def connect(self) -> None:
        """Establish database connection and create tables."""
        self._connection = await aiosqlite.connect(
            self.db_path,
            isolation_level=None  # Enable autocommit mode
        )
        # Enable WAL mode for better concurrency
        await self._connection.execute("PRAGMA journal_mode=WAL")
        await self._connection.execute("PRAGMA busy_timeout=5000")
        
        await self._create_tables()
    
    async def disconnect(self) -> None:
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
    
    async def _create_tables(self) -> None:
        """Create necessary database tables if they don't exist."""
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT,
                response TEXT,
                user_id TEXT,
                channel_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_logs_agent_name 
            ON agent_logs(agent_name)
        """)
        
        await self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_logs_created_at 
            ON agent_logs(created_at)
        """)
        
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT UNIQUE NOT NULL,
                state_data TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self._connection.commit()
    
    @asynccontextmanager
    async def transaction(self):
        """
        Context manager for database transactions.
        
        Yields:
            Database connection in transaction context
        """
        async with self._connection.execute("BEGIN"):
            try:
                yield self._connection
                await self._connection.execute("COMMIT")
            except Exception:
                await self._connection.execute("ROLLBACK")
                raise
    
    async def log_agent_event(
        self,
        agent_name: str,
        event_type: str,
        message: str,
        response: Optional[str] = None,
        user_id: Optional[str] = None,
        channel_id: Optional[str] = None
    ) -> int:
        """
        Log an agent event to the database.
        
        Args:
            agent_name: Name of the agent
            event_type: Type of event (message, periodic, error)
            message: Input message
            response: Agent response
            user_id: Slack user ID
            channel_id: Slack channel ID
            
        Returns:
            Log entry ID
        """
        cursor = await self._connection.execute(
            """
            INSERT INTO agent_logs 
            (agent_name, event_type, message, response, user_id, channel_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (agent_name, event_type, message, response, user_id, channel_id)
        )
        await self._connection.commit()
        return cursor.lastrowid
    
    async def get_agent_logs(
        self,
        agent_name: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Retrieve logs for a specific agent.
        
        Args:
            agent_name: Name of the agent
            limit: Maximum number of logs to retrieve
            
        Returns:
            List of log entries
        """
        cursor = await self._connection.execute(
            """
            SELECT id, agent_name, event_type, message, response, 
                   user_id, channel_id, created_at
            FROM agent_logs
            WHERE agent_name = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (agent_name, limit)
        )
        rows = await cursor.fetchall()
        
        return [
            {
                "id": row[0],
                "agent_name": row[1],
                "event_type": row[2],
                "message": row[3],
                "response": row[4],
                "user_id": row[5],
                "channel_id": row[6],
                "created_at": row[7]
            }
            for row in rows
        ]
    
    async def save_agent_state(
        self,
        agent_name: str,
        state_data: str
    ) -> None:
        """
        Save agent state to database.
        
        Args:
            agent_name: Name of the agent
            state_data: JSON string of state data
        """
        await self._connection.execute(
            """
            INSERT INTO agent_state (agent_name, state_data, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(agent_name) 
            DO UPDATE SET state_data = ?, updated_at = ?
            """,
            (agent_name, state_data, datetime.utcnow().isoformat(),
             state_data, datetime.utcnow().isoformat())
        )
        await self._connection.commit()
    
    async def get_agent_state(
        self,
        agent_name: str
    ) -> Optional[str]:
        """
        Retrieve agent state from database.
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            State data as JSON string, or None if not found
        """
        cursor = await self._connection.execute(
            "SELECT state_data FROM agent_state WHERE agent_name = ?",
            (agent_name,)
        )
        row = await cursor.fetchone()
        return row[0] if row else None


# Global database instance
_database: Optional[Database] = None


async def get_database() -> Database:
    """
    Get the global database instance.
    
    Returns:
        Database: Global database instance
    """
    global _database
    if _database is None:
        _database = Database()
        await _database.connect()
    return _database


async def close_database() -> None:
    """Close the global database connection."""
    global _database
    if _database:
        await _database.disconnect()
        _database = None
