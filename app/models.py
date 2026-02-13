import os
import openai
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = "https://internal.llmapi.ai/v1"

client = openai.OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

def get_embedding(text: str, model="text-embedding-3-small"):
    # Using a standard embedding model name, user didn't specify one for embeddings, 
    # but the gateway might support standard ones. 
    # If the gateway is just a proxy to OpenAI, text-embedding-3-small should work.
    # If not, we might need to use a local model or a specific one supported by the gateway.
    # User said "Embeddings + chat: OpenAI API", so standard models should work.
    try:
        response = client.embeddings.create(input=[text], model=model)
        return response.data[0].embedding
    except Exception as e:
        print(f"Error getting embedding: {e}")
        return []

def chat_stream(messages, model="gpt-4o"):
    try:
        stream = client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True
        )
        for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except Exception as e:
        yield f"Error: {str(e)}"

def extract_memories(text: str):
    # Simple extraction using LLM
    prompt = f"""
    Extract any important facts or preferences about the user from the following text.
    Return them as a bulleted list. If none, return nothing.
    Text: "{text}"
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error extracting memories: {e}")
        return ""
