import os
import faiss
import numpy as np
import pickle
import time
from app.models import get_embedding, extract_memories
from app.database import get_db_connection

INDEX_FILE_MEM = "faiss_memory_index.bin"
METADATA_FILE_MEM = "faiss_memory_metadata.pkl"

index_mem = None
metadata_mem = []

def load_mem_index():
    global index_mem, metadata_mem
    if os.path.exists(INDEX_FILE_MEM):
        index_mem = faiss.read_index(INDEX_FILE_MEM)
        if os.path.exists(METADATA_FILE_MEM):
            with open(METADATA_FILE_MEM, "rb") as f:
                metadata_mem = pickle.load(f)
    else:
        index_mem = faiss.IndexFlatL2(1536) 
        metadata_mem = []

def save_mem_index():
    global index_mem, metadata_mem
    if index_mem:
        faiss.write_index(index_mem, INDEX_FILE_MEM)
        with open(METADATA_FILE_MEM, "wb") as f:
            pickle.dump(metadata_mem, f)

def add_memory(content: str):
    global index_mem, metadata_mem
    
    # Store in DB first (optional, but good for persistence/browsing)
    conn = get_db_connection()
    c = conn.cursor()
    import uuid
    mem_id = str(uuid.uuid4())
    c.execute("INSERT INTO memories (id, content, created_at) VALUES (?, ?, ?)", 
              (mem_id, content, time.time()))
    conn.commit()
    conn.close()

    # Add to FAISS
    emb = get_embedding(content)
    if emb:
        if index_mem is None:
            load_mem_index()
        
        embeddings_np = np.array([emb]).astype('float32')
        index_mem.add(embeddings_np)
        metadata_mem.append({"id": mem_id, "content": content})
        save_mem_index()

def retrieve_relevant_memories(query: str, k=3) -> list:
    global index_mem, metadata_mem
    if index_mem is None:
        load_mem_index()
        
    if index_mem.ntotal == 0:
        return []

    query_emb = get_embedding(query)
    if not query_emb:
        return []
        
    query_np = np.array([query_emb]).astype('float32')
    distances, indices = index_mem.search(query_np, k)
    
    results = []
    for i in indices[0]:
        if i != -1 and i < len(metadata_mem):
            results.append(metadata_mem[i]["content"])
            
    return results

# Initialize on import
load_mem_index()
