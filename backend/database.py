"""
Database integration for Personal Sonnet System Session 4
Works with your existing Session 3 structure and in-memory storage
"""
import os
import sqlite3
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from pathlib import Path
from contextlib import contextmanager
import uuid

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Simple SQLite database manager that works with your existing conversation structure"""
    
    def __init__(self, db_path: str = "conversations.db"):
        """Initialize database connection"""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self._initialize_database()
        logger.info(f"Database initialized: {self.db_path}")
    
    def _initialize_database(self):
        """Create database tables if they don't exist"""
        with self._get_connection() as conn:
            # Conversations table - matches your existing structure
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    last_updated TEXT,
                    total_tokens INTEGER DEFAULT 0,
                    total_cost REAL DEFAULT 0.0,
                    message_count INTEGER DEFAULT 0,
                    primary_provider TEXT,
                    data TEXT  -- JSON blob of the full conversation
                )
            """)
            
            # Messages table - for analytics and search
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    model TEXT,
                    provider TEXT,
                    tokens_used INTEGER DEFAULT 0,
                    cost REAL DEFAULT 0.0,
                    response_time REAL,
                    attempts INTEGER DEFAULT 1,
                    metadata TEXT,  -- JSON blob
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
                )
            """)
            
            # Usage stats table - for cost tracking and analytics
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT,
                    requests INTEGER DEFAULT 0,
                    tokens INTEGER DEFAULT 0,
                    cost REAL DEFAULT 0.0,
                    avg_response_time REAL,
                    UNIQUE(date, provider, model)
                )
            """)
            
            # Provider health tracking
            conn.execute("""
                CREATE TABLE IF NOT EXISTS provider_health (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    provider TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    is_healthy BOOLEAN DEFAULT 1,
                    response_time REAL,
                    error_message TEXT
                )
            """)
            
            # Create indexes for performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_usage_date ON usage_stats(date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_health_provider ON provider_health(provider, timestamp)")
            
            conn.commit()
            logger.info("Database tables created/verified")
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with proper cleanup"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def save_conversation(self, conversation_data: Dict[str, Any]) -> bool:
        """Save conversation data to database (works with your existing format)"""
        try:
            with self._get_connection() as conn:
                # Extract metadata
                conv_id = conversation_data["id"]
                created_at = conversation_data["created_at"]
                last_updated = conversation_data.get("last_updated", created_at)
                total_tokens = conversation_data.get("total_tokens", 0)
                total_cost = conversation_data.get("total_cost", 0.0)
                messages = conversation_data.get("messages", [])
                message_count = len(messages)
                
                # Determine primary provider from messages
                primary_provider = None
                for msg in reversed(messages):
                    if msg.get("provider"):
                        primary_provider = msg["provider"]
                        break
                
                # Insert or update conversation
                conn.execute("""
                    INSERT OR REPLACE INTO conversations 
                    (id, created_at, last_updated, total_tokens, total_cost, message_count, primary_provider, data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (conv_id, created_at, last_updated, total_tokens, total_cost, 
                     message_count, primary_provider, json.dumps(conversation_data)))
                
                # Save individual messages for analytics
                # First, clear existing messages for this conversation
                conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
                
                # Insert all messages
                for msg in messages:
                    msg_metadata = {
                        "attempts": msg.get("attempts", 1),
                        "fallback_used": msg.get("fallback_used", False),
                        "reasoning": msg.get("reasoning", "")
                    }
                    
                    conn.execute("""
                        INSERT INTO messages 
                        (conversation_id, role, content, timestamp, model, provider, 
                         tokens_used, cost, response_time, attempts, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        conv_id,
                        msg["role"],
                        msg["content"],
                        msg["timestamp"],
                        msg.get("model"),
                        msg.get("provider"),
                        msg.get("tokens_used", {}).get("total_tokens", 0) if isinstance(msg.get("tokens_used"), dict) else 0,
                        msg.get("cost", 0.0),
                        msg.get("response_time"),
                        msg.get("attempts", 1),
                        json.dumps(msg_metadata)
                    ))
                
                conn.commit()
                logger.debug(f"Saved conversation {conv_id} with {message_count} messages")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save conversation {conversation_data.get('id', 'unknown')}: {e}")
            return False
    
    def load_conversations(self) -> Dict[str, Dict[str, Any]]:
        """Load all conversations from database (returns your existing format)"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT data FROM conversations 
                    ORDER BY last_updated DESC
                """)
                
                conversations = {}
                for row in cursor:
                    try:
                        conversation_data = json.loads(row["data"])
                        conversations[conversation_data["id"]] = conversation_data
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse conversation data: {e}")
                        continue
                
                logger.info(f"Loaded {len(conversations)} conversations from database")
                return conversations
                
        except Exception as e:
            logger.error(f"Failed to load conversations: {e}")
            return {}
    
    def load_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Load a specific conversation"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    "SELECT data FROM conversations WHERE id = ?",
                    (conversation_id,)
                )
                row = cursor.fetchone()
                
                if row:
                    return json.loads(row["data"])
                return None
                
        except Exception as e:
            logger.error(f"Failed to load conversation {conversation_id}: {e}")
            return None
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and its messages"""
        try:
            with self._get_connection() as conn:
                # Delete messages first (foreign key constraint)
                conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
                # Delete conversation
                cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
                conn.commit()
                
                deleted = cursor.rowcount > 0
                if deleted:
                    logger.info(f"Deleted conversation {conversation_id}")
                return deleted
                
        except Exception as e:
            logger.error(f"Failed to delete conversation {conversation_id}: {e}")
            return False
    
    def record_usage(self, provider: str, model: str, tokens: int, cost: float, response_time: float = None):
        """Record usage statistics for analytics"""
        try:
            today = datetime.now(timezone.utc).date().isoformat()
            
            with self._get_connection() as conn:
                # Update daily usage stats
                conn.execute("""
                    INSERT INTO usage_stats (date, provider, model, requests, tokens, cost, avg_response_time)
                    VALUES (?, ?, ?, 1, ?, ?, ?)
                    ON CONFLICT(date, provider, model) DO UPDATE SET
                        requests = requests + 1,
                        tokens = tokens + ?,
                        cost = cost + ?,
                        avg_response_time = CASE 
                            WHEN ? IS NOT NULL THEN 
                                (COALESCE(avg_response_time, 0) * (requests - 1) + ?) / requests
                            ELSE avg_response_time
                        END
                """, (today, provider, model, tokens, cost, response_time, 
                     tokens, cost, response_time, response_time))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to record usage: {e}")
    
    def record_provider_health(self, provider: str, is_healthy: bool, response_time: float = None, error_message: str = None):
        """Record provider health status"""
        try:
            timestamp = datetime.now(timezone.utc).isoformat()
            
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO provider_health (provider, timestamp, is_healthy, response_time, error_message)
                    VALUES (?, ?, ?, ?, ?)
                """, (provider, timestamp, is_healthy, response_time, error_message))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to record provider health: {e}")
    
    def get_usage_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get usage statistics for the last N days"""
        try:
            start_date = (datetime.now(timezone.utc).date() - 
                         __import__('datetime').timedelta(days=days)).isoformat()
            
            with self._get_connection() as conn:
                # Get overall stats
                cursor = conn.execute("""
                    SELECT 
                        SUM(requests) as total_requests,
                        SUM(tokens) as total_tokens,
                        SUM(cost) as total_cost,
                        COUNT(DISTINCT provider) as active_providers
                    FROM usage_stats 
                    WHERE date >= ?
                """, (start_date,))
                
                overall = cursor.fetchone()
                
                # Get provider breakdown
                cursor = conn.execute("""
                    SELECT 
                        provider,
                        SUM(requests) as requests,
                        SUM(tokens) as tokens,
                        SUM(cost) as cost,
                        AVG(avg_response_time) as avg_response_time
                    FROM usage_stats 
                    WHERE date >= ?
                    GROUP BY provider
                    ORDER BY cost DESC
                """, (start_date,))
                
                provider_stats = {}
                for row in cursor:
                    provider_stats[row["provider"]] = {
                        "requests": row["requests"],
                        "tokens": row["tokens"],
                        "cost": round(row["cost"], 6),
                        "avg_response_time": round(row["avg_response_time"] or 0, 3)
                    }
                
                return {
                    "period_days": days,
                    "total_requests": overall["total_requests"] or 0,
                    "total_tokens": overall["total_tokens"] or 0,
                    "total_cost": round(overall["total_cost"] or 0, 6),
                    "active_providers": overall["active_providers"] or 0,
                    "provider_breakdown": provider_stats
                }
                
        except Exception as e:
            logger.error(f"Failed to get usage stats: {e}")
            return {}
    
    def search_conversations(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search conversations by content"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT DISTINCT c.data 
                    FROM conversations c
                    JOIN messages m ON c.id = m.conversation_id
                    WHERE m.content LIKE ? OR c.data LIKE ?
                    ORDER BY c.last_updated DESC
                    LIMIT ?
                """, (f"%{query}%", f"%{query}%", limit))
                
                results = []
                for row in cursor:
                    try:
                        conversation_data = json.loads(row["data"])
                        results.append(conversation_data)
                    except json.JSONDecodeError:
                        continue
                
                return results
                
        except Exception as e:
            logger.error(f"Failed to search conversations: {e}")
            return []
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with self._get_connection() as conn:
                stats = {}
                
                # Get table counts
                for table in ["conversations", "messages", "usage_stats", "provider_health"]:
                    cursor = conn.execute(f"SELECT COUNT(*) as count FROM {table}")
                    stats[f"{table}_count"] = cursor.fetchone()["count"]
                
                # Get date range
                cursor = conn.execute("""
                    SELECT 
                        MIN(created_at) as oldest,
                        MAX(last_updated) as newest
                    FROM conversations
                """)
                date_range = cursor.fetchone()
                stats["oldest_conversation"] = date_range["oldest"]
                stats["newest_conversation"] = date_range["newest"]
                
                # Database file size
                stats["database_size_mb"] = round(self.db_path.stat().st_size / (1024 * 1024), 2)
                
                return stats
                
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            return {}
    
    def backup_database(self, backup_path: str = None) -> str:
        """Create a backup of the database"""
        try:
            if backup_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"backup_conversations_{timestamp}.db"
            
            import shutil
            shutil.copy2(self.db_path, backup_path)
            
            logger.info(f"Database backed up to: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise
    
    def health_check(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM conversations")
                count = cursor.fetchone()[0]
                
                return {
                    "status": "healthy",
                    "conversations_count": count,
                    "database_path": str(self.db_path),
                    "database_size_mb": round(self.db_path.stat().st_size / (1024 * 1024), 2)
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }

# Global database instance
db_manager: Optional[DatabaseManager] = None

def initialize_database(db_path: str = "conversations.db"):
    """Initialize the global database manager"""
    global db_manager
    db_manager = DatabaseManager(db_path)
    logger.info("Database manager initialized")

def get_database() -> DatabaseManager:
    """Get the database manager instance"""
    if db_manager is None:
        initialize_database()
    return db_manager

def save_conversation_to_db(conversation_data: Dict[str, Any]):
    """Helper function to save conversation data"""
    db = get_database()
    return db.save_conversation(conversation_data)

def load_conversations_from_db() -> Dict[str, Dict[str, Any]]:
    """Helper function to load all conversations"""
    db = get_database()
    return db.load_conversations()