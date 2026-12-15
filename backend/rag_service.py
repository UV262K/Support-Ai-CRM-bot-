import os

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
db = chromadb.PersistentClient(path="./chroma_db")
collection = db.get_collection(name="refund_policy")


def retrieve_policy_context(question: str) -> str:
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=768,
        ),
    )
    query_vector = response.embeddings[0].values
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=3,
    )
    documents = results["documents"][0]
    return "\n".join(documents)
