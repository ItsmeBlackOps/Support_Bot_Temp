import shutil
import os
import uuid
import time
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.database import init_db, get_db_connection
from app.rag import ingest_file, retrieve_context
from app.memory import add_memory, retrieve_relevant_memories
from app.models import chat_stream, extract_memories

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static mounts
os.makedirs("uploads", exist_ok=True)
app.mount("/static", StaticFiles(directory="uploads"), name="static")

# Init DB on startup
@app.on_event("startup")
def on_startup():
    init_db()
    # Ingest knowledge base
    from app.rag import ingest_folder
    os.makedirs("knowledge_base", exist_ok=True)
    ingest_folder("knowledge_base")

# Models
class ChatRequest(BaseModel):
    messages: List[dict]
    model: str = "gpt-4o-mini"
    conversation_id: Optional[str] = None

class MemoryRequest(BaseModel):
    content: str

# Endpoints

@app.get("/")
def read_root():
    return {"status": "ok", "service": "support-bot-backend"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1]
    filename = f"{file_id}{ext}"
    file_path = os.path.join("uploads", filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Ingest for RAG
    # Run in background or wait? For MVP wait.
    ingest_file(file_path, file.filename)
    
    return {"filename": filename, "original_name": file.filename, "url": f"/static/{filename}"}

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    conversation_id = request.conversation_id
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
        # Create conversation in DB
        conn = get_db_connection()
        conn.execute("INSERT INTO conversations (id, title, created_at) VALUES (?, ?, ?)", 
                     (conversation_id, "New Chat", time.time()))
        conn.commit()
        
    user_message = request.messages[-1]["content"]
    
    # 1. Save User Message
    conn = get_db_connection()
    conn.execute("INSERT INTO messages (id, conversation_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                 (str(uuid.uuid4()), conversation_id, "user", user_message, time.time()))
    conn.commit()
    
    # 2. Extract Memories (async/fire-and-forget ideally, but here sync)
    # We only extract if it seems important, or just always try. 
    # Let's extract and add if found.
    new_mem = extract_memories(user_message)
    if new_mem:
        # Split by newlines if multiple
        for line in new_mem.split('\n'):
            cleaned = line.strip().strip('- ')
            if cleaned:
                add_memory(cleaned)

    # 3. Retrieve Context (RAG)
    rag_context = retrieve_context(user_message)
    
    # 4. Retrieve Memories
    mem_context = retrieve_relevant_memories(user_message)
    
    # 5. Construct System Prompt
    system_prompt = """You are an expert Interview Coach and Candidate Proxy.
Your GOAL is to provide finalized, polished, and ready-to-speak answers to interview questions (Behavioral, Technical, Coding, System Design).

INPUT INTERPRETATION:
- If the user provides a Question: Treat it as an interview question to answer.
- If the user provides Company Info: Use it to tailor future answers to that company's culture/values.
- If the user provides Personal Info: detailed experience, stories, or resume points, store this mentally to use in answers.

OUTPUT REQUIREMENTS:
- Provide a "Refined Answer" that the user can speak word-for-word.
- The tone should be professional, confident, and conversational.
- For Behavioral Questions: Use the STAR method (Situation, Task, Action, Result).
- For Technical/Coding: Explain the solution clearly as if speaking to an interviewer, then provide the code if applicable.
- For System Design: Structure the answer logically (Requirements, High-Level Design, bottlenecks, scaling).

VERIFICATION & ADAPTATION:
- Verify your answer against standard industry norms for high-quality responses.
- Use the provided Context (RAG) and Memories to ensure the answer fits the specific user and knowledge base.
- If previous feedback exists, adapt the answer accordingly.
"""
    if mem_context:
        system_prompt += "\n\nRELEVANT MEMORIES (User's Context):\n" + "\n".join(f"- {m}" for m in mem_context)
    
    if rag_context:
        system_prompt += "\n\nRELEVANT KNOWLEDGE BASE (Source Material):\n" + "\n".join(f"- {c}" for c in rag_context)

    # Prepare messages for LLM
    # We might want to keep history limited or just pass all. 
    # For MVP, passing last N messages is safer.
    final_messages = [{"role": "system", "content": system_prompt}] + request.messages[-10:]
    
    async def response_generator():
        full_response = ""
        # Stream response
        for chunk in chat_stream(final_messages, model=request.model):
            full_response += chunk
            yield chunk
            
        # Save Assistant Message
        conn = get_db_connection()
        conn.execute("INSERT INTO messages (id, conversation_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                     (str(uuid.uuid4()), conversation_id, "assistant", full_response, time.time()))
        conn.commit()

    return StreamingResponse(response_generator(), media_type="text/plain")

@app.get("/conversations")
def get_conversations():
    conn = get_db_connection()
    convs = conn.execute("SELECT * FROM conversations ORDER BY created_at DESC").fetchall()
    return [{"id": c["id"], "title": c["title"], "created_at": c["created_at"]} for c in convs]

@app.get("/messages/{conversation_id}")
def get_messages(conversation_id: str):
    conn = get_db_connection()
    msgs = conn.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC", (conversation_id,)).fetchall()
    return [{"role": c["role"], "content": c["content"]} for c in msgs]

@app.post("/memory")
def add_manual_memory(request: MemoryRequest):
    add_memory(request.content)
    return {"status": "ok"}

@app.get("/memory")
def get_all_memories():
    conn = get_db_connection()
    mems = conn.execute("SELECT * FROM memories ORDER BY created_at DESC").fetchall()
    # Also return embeddings? No, just content.
    return [{"id": m["id"], "content": m["content"], "created_at": m["created_at"]} for m in mems]
