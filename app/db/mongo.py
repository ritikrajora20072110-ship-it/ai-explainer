import os
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "pw_whiteboard_ai")

_client = None
_db = None
_in_memory_utterances: List[Dict[str, Any]] = []
_in_memory_sessions: Dict[str, Dict[str, Any]] = []

def get_mongo_db():
    """Returns the MongoDB database instance if connected, or None."""
    global _client, _db
    if not MONGODB_URI:
        return None
    if _db is not None:
        return _db
    try:
        from pymongo import MongoClient
        _client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
        _client.admin.command('ping')
        _db = _client[MONGODB_DB_NAME]
        logger.info(f"Connected to MongoDB at {MONGODB_URI}, DB: {MONGODB_DB_NAME}")
        return _db
    except Exception as e:
        logger.warning(f"MongoDB not reachable ({e}). Running in in-memory mode.")
        return None

class MongoDBManager:
    """Manages storage of Live Whiteboard sessions and utterances in MongoDB or In-Memory."""

    @classmethod
    def save_utterance(cls, text: str, intent_result: Dict[str, Any]) -> Optional[str]:
        """Saves a single teacher voice utterance and parsed whiteboard action."""
        doc = {
            "text": text,
            "intent": intent_result.get("intent"),
            "meaning": intent_result.get("meaning"),
            "normalized_math": intent_result.get("normalized_math"),
            "feedback": intent_result.get("feedback"),
            "paths_count": len(intent_result.get("paths", [])),
            "created_at": datetime.utcnow().isoformat(),
        }
        db = get_mongo_db()
        if db is None:
            doc_id = f"mem_{len(_in_memory_utterances) + 1}"
            _in_memory_utterances.insert(0, {**doc, "id": doc_id})
            return doc_id
        try:
            res = db.utterances.insert_one(doc)
            return str(res.inserted_id)
        except Exception as e:
            logger.error(f"Failed to save utterance to MongoDB: {e}")
            return None

    @classmethod
    def save_session(cls, session_id: str, state: Dict[str, Any]) -> Optional[str]:
        """Saves or updates a live whiteboard session snapshot."""
        doc = {
            "session_id": session_id,
            "occupied_regions": state.get("occupied_regions", []),
            "canvas_metrics": state.get("canvas_metrics", {}),
            "active_diagram": state.get("active_diagram"),
            "updated_at": datetime.utcnow().isoformat(),
        }
        db = get_mongo_db()
        if db is None:
            _in_memory_sessions[session_id] = doc
            return session_id
        try:
            res = db.sessions.update_one(
                {"session_id": session_id},
                {"$set": doc, "$setOnInsert": {"created_at": datetime.utcnow().isoformat()}},
                upsert=True
            )
            return session_id
        except Exception as e:
            logger.error(f"Failed to save session to MongoDB: {e}")
            return None

    @classmethod
    def get_recent_utterances(cls, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves recent utterances from MongoDB or In-Memory."""
        db = get_mongo_db()
        if db is None:
            return _in_memory_utterances[:limit]
        try:
            cursor = db.utterances.find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
            return list(cursor)
        except Exception as e:
            logger.error(f"Failed to fetch utterances: {e}")
            return _in_memory_utterances[:limit]

    @classmethod
    def get_session(cls, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a session snapshot by ID."""
        db = get_mongo_db()
        if db is None:
            return _in_memory_sessions.get(session_id)
        try:
            return db.sessions.find_one({"session_id": session_id}, {"_id": 0})
        except Exception as e:
            logger.error(f"Failed to get session from MongoDB: {e}")
            return _in_memory_sessions.get(session_id)
        except Exception as e:
            logger.error(f"Failed to fetch session: {e}")
            return None
