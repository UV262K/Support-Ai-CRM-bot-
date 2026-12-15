import os

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

gemini = genai.Client(api_key=api_key)
GENERATION_MODEL = "gemini-3.5-flash-lite"
EMBEDDING_MODEL = "gemini-embedding-001"
db = chromadb.PersistentClient(path="./chroma_db")
collection = db.get_collection(name="gofig_support")


def retrieve_knowledge(question: str, number_of_results: int = 3) -> dict:
    response = gemini.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=question,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=768,
        ),
    )
    query_vector = response.embeddings[0].values
    return collection.query(
        query_embeddings=[query_vector],
        n_results=number_of_results,
        include=["documents", "metadatas", "distances"],
    )


def generate_answer(question: str, retrieved_results: dict) -> str:
    documents = retrieved_results["documents"][0]
    metadatas = retrieved_results["metadatas"][0]
    context_parts = []
    seen_content = set()

    for index, document in enumerate(documents):
        normalized = " ".join(document.lower().split())
        if normalized in seen_content:
            continue
        seen_content.add(normalized)
        metadata = metadatas[index]
        context_parts.append(
            f"SOURCE {index + 1}\n"
            f"Document: {metadata.get('document', 'Unknown')}\n"
            f"Section: {metadata.get('section', 'Unknown')}\n"
            f"Type: {metadata.get('content_type', 'Unknown')}\n"
            f"URL: {metadata.get('source_url', 'Unknown')}\n\n"
            f"Content:\n{document}"
        )

    prompt = f"""
You are SupportAI, a customer support assistant for the Gofig prototype.
Answer using only the provided company information.
Do not invent policies, approvals, or order information.
If information is missing or policies conflict, say that support confirmation is needed.
Never claim to have performed an action that has not actually been performed.

CUSTOMER QUESTION:
{question}

RETRIEVED COMPANY INFORMATION:
{chr(10).join(context_parts)}

Write a helpful customer-facing answer.
"""
    response = gemini.models.generate_content(model=GENERATION_MODEL, contents=prompt)
    return response.text


def answer_gofig_question(question: str) -> dict:
    results = retrieve_knowledge(question)
    answer = generate_answer(question, results)
    sources = []
    for metadata in results["metadatas"][0]:
        source = {
            "document": metadata.get("document"),
            "content_type": metadata.get("content_type"),
            "source_url": metadata.get("source_url"),
        }
        if source not in sources:
            sources.append(source)
    return {"question": question, "answer": answer, "sources": sources}
