import time
from pathlib import Path
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.config import settings


def load_and_split_markdown(file_path: str):
    """Reads the YVITECH markdown file and splits it cleanly by ## and ### headers."""
    raw_text = Path(file_path).read_text(encoding="utf-8")

    headers_to_split_on = [
        ("##", "section"),
        ("###", "subsection"),
    ]

    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on,
        strip_headers=False,
    )
    raw_chunks = splitter.split_text(raw_text)

    cleaned_chunks = []
    for chunk in raw_chunks:
        section_title = chunk.metadata.get("section", "")

        # Skip Table of Contents, Section 1 (System Prompt), and Section 24 (Internal Open Items)
        if any(
            skip in section_title
            for skip in ["Table of Contents", "1. System Prompt", "24. Open Items"]
        ):
            continue

        content = chunk.page_content.strip()
        if section_title and not content.startswith(f"## {section_title}"):
            content = f"[Section: {section_title}]\n{content}"

        cleaned_chunks.append(
            {
                "text": content,
                "section": section_title,
                "subsection": chunk.metadata.get("subsection", "General"),
            }
        )

    return cleaned_chunks


def embed_in_batches(embeddings_model, texts: list[str], batch_size: int = 50):
    """Embeds chunks in batches of 50 with a pause to respect Free Tier 100 RPM limit."""
    all_vectors = []
    total = len(texts)

    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch = texts[start:end]
        print(f"   -> Embedding chunks {start + 1} to {end} of {total}...")
        batch_vectors = embeddings_model.embed_documents(batch)
        all_vectors.extend(batch_vectors)

        if end < total:
            print("   -> Pausing 35 seconds to respect API rate limit...")
            time.sleep(35)

    return all_vectors


def build_vector_database():
    """Embeds all cleaned chunks and stores them in local Qdrant storage."""
    print("1. Reading and splitting knowledge base...")
    chunks = load_and_split_markdown(settings.knowledge_base_path)
    print(f"   -> Created {len(chunks)} clean knowledge chunks.")

    print("2. Generating embeddings in safe batches...")
    embeddings = GoogleGenerativeAIEmbeddings(
        model=settings.embedding_model,
        google_api_key=settings.gemini_api_key,
    )
    texts = [c["text"] for c in chunks]
    vectors = embed_in_batches(embeddings, texts, batch_size=50)

    print("3. Saving to local Qdrant database...")
    client = QdrantClient(path=settings.qdrant_db_dir)
    collection_name = "yvitech_kb"

    if client.collection_exists(collection_name):
        client.delete_collection(collection_name)

    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
    )

    points = [
        PointStruct(
            id=i,
            vector=vectors[i],
            payload={
                "text": chunks[i]["text"],
                "section": chunks[i]["section"],
                "subsection": chunks[i]["subsection"],
            },
        )
        for i in range(len(chunks))
    ]

    client.upsert(collection_name=collection_name, points=points)
    print("Success! Knowledge base indexed into Qdrant and ready.")


if __name__ == "__main__":
    build_vector_database()
