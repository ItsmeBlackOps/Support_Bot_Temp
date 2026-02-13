import sqlite3
from typing import List, Dict, Any, Optional
import json
import time

DB_PATH = "chat.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Conversations table
    c.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT,
            created_at REAL
        )
    ''') 
    
    # Messages table
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT,
            role TEXT,
            content TEXT,
            created_at REAL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id)
        )
    ''')

    # Memories table (Global)
    c.execute('''
        CREATE TABLE IF NOT EXISTS memories (
            id TEXT PRIMARY KEY,
            content TEXT,
            embedding BLOB,  -- Store as JSON string or bytes if needed, but for simplicity we might just re-compute or store in FAISS if we separate it. 
                             -- Actually, let's store embedding as JSON string here for simple retrieval if not using FAISS for *memories* specifically, 
                             -- but the plan said "FAISS with pgvector OR simple in-memory FAISS". 
                             -- Let's stick to the plan: "Store everything locally... SQLite -> chats, messages, memories".
            created_at REAL
        )
    ''')
    
    # Documents/Chunks table for RAG metadata
    c.execute('''
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            file_name TEXT,
            chunk_text TEXT,
            embedding BLOB, -- metadata or separate index
            created_at REAL
        )
    ''')

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
