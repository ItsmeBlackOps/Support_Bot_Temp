import os
import faiss
import numpy as np
import pickle
from typing import List, Tuple
from app.models import get_embedding
import fitz # PyMuPDF
import docx

UPLOAD_DIR = "uploads"
INDEX_FILE = "faiss_index.bin"
METADATA_FILE = "faiss_metadata.pkl"

# Global index and metadata
index = None
metadata = [] # List of dicts corresponding to index vectors

def load_index():
    global index, metadata
    if os.path.exists(INDEX_FILE):
        index = faiss.read_index(INDEX_FILE)
        if os.path.exists(METADATA_FILE):
            with open(METADATA_FILE, "rb") as f:
                metadata = pickle.load(f)
    else:
        # 1536 for text-embedding-3-small
        index = faiss.IndexFlatL2(1536) 
        metadata = []

def save_index():
    global index, metadata
    if index:
        faiss.write_index(index, INDEX_FILE)
        with open(METADATA_FILE, "wb") as f:
            pickle.dump(metadata, f)

def ingest_file(file_path: str, original_filename: str):
    global index, metadata
    text = ""
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == ".pdf":
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
        elif ext == ".docx":
            doc = docx.Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
        else:
            # Assume text
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return

    # Chunking
    chunk_size = 1000
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
    
    if not chunks:
        return

    embeddings = []
    new_metadata = []
    
    for chunk in chunks:
        emb = get_embedding(chunk)
        if emb:
            embeddings.append(emb)
            new_metadata.append({
                "file_name": original_filename,
                "chunk_text": chunk
            })
            
    if embeddings:
        if index is None:
            load_index()
            
        embeddings_np = np.array(embeddings).astype('float32')
        index.add(embeddings_np)
        metadata.extend(new_metadata)
        save_index()

def ingest_folder(folder_path: str):
    if not os.path.exists(folder_path):
        return
        
    for root, _, files in os.walk(folder_path):
        for file in files:
            file_path = os.path.join(root, file)
            # Check if already indexed? For MVP, just ingest (duplicate check later if needed)
            # Or better, check if filename in metadata.
            # Simple check:
            if any(m.get("file_name") == file for m in metadata):
                continue
                
            print(f"Ingesting OS file: {file}")
            ingest_file(file_path, file)

def retrieve_context(query: str, k=3) -> List[str]:
    global index, metadata
    if index is None:
        load_index()
        
    if index.ntotal == 0:
        return []

    query_emb = get_embedding(query)
    if not query_emb:
        return []
        
    query_np = np.array([query_emb]).astype('float32')
    distances, indices = index.search(query_np, k)
    
    results = []
    for i in indices[0]:
        if i != -1 and i < len(metadata):
            results.append(metadata[i]["chunk_text"])
            
    return results

# Initialize on import
load_index()
