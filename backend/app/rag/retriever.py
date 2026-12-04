from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient
from app.config import settings

embeddings = GoogleGenerativeAIEmbeddings(
    model=settings.embedding_model,
    google_api_key=settings.gemini_api_key,
)
qdrant_client = QdrantClient(path=settings.qdrant_db_dir)
COLLECTION_NAME = "yvitech_kb"


def retrieve_context(query: str, top_k: int = 4) -> str:
    """Searches Qdrant for the top_k most relevant knowledge base chunks."""
    query_vector = embeddings.embed_query(query)
    results = qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
    ).points

    if not results:
        return "No relevant company information found."

    formatted_chunks = [hit.payload["text"] for hit in results]
    return "\n\n---\n\n".join(formatted_chunks)


if __name__ == "__main__":
    sample_query = "What Oracle HCM modules does YVITECH implement?"
    print(f"Testing retrieval for: '{sample_query}'\n")
    print(retrieve_context(sample_query, top_k=2))
