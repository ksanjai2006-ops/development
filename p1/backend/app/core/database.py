from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings


class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


db_manager = DatabaseManager()


async def connect_to_mongo() -> None:
    """Initialize MongoDB connection and ensure required indexes exist."""
    db_manager.client = AsyncIOMotorClient(settings.MONGODB_URL, serverSelectionTimeoutMS=5000)
    db_manager.db = db_manager.client[settings.MONGODB_DB_NAME]

    await db_manager.db.users.create_index("email", unique=True)
    await db_manager.db.documents.create_index([("user_id", 1), ("uploaded_at", -1)])
    await db_manager.db.documents.create_index([("user_id", 1), ("doc_type", 1)])
    await db_manager.db.transactions.create_index([("user_id", 1), ("date", -1)])
    await db_manager.db.transactions.create_index("document_id")
    await db_manager.db.chat_sessions.create_index([("user_id", 1), ("updated_at", -1)])


async def close_mongo_connection() -> None:
    """Close MongoDB client cleanly on application shutdown."""
    if db_manager.client is not None:
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None


def get_database() -> AsyncIOMotorDatabase:
    if db_manager.db is None:
        raise RuntimeError("Database connection is not initialized.")
    return db_manager.db

