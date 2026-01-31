#!/usr/bin/env python3
"""
Index Zephyr RTOS documentation into ChromaDB for RAG.
This script converts the PDF to markdown and chunks it for semantic search.
"""

import os
import sys
import re
from pathlib import Path
from tqdm import tqdm
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import fitz  # PyMuPDF

# Configuration
PDF_PATH = Path("../zephyr3.7.0.pdf")
VECTOR_DB_PATH = Path("./zephyr_vectordb")
COLLECTION_NAME = "zephyr_docs"
CHUNK_SIZE = 800  # Characters per chunk (roughly 200 tokens)
CHUNK_OVERLAP = 200  # Overlap between chunks for context continuity


def split_text_into_chunks(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """
    Split text into overlapping chunks with character-based measurements.
    More memory-efficient approach for large documents.
    """
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        # Calculate end position
        end = start + chunk_size

        # If this is not the last chunk, try to break at a natural boundary
        if end < text_length:
            # Look for paragraph break (double newline) within last 100 chars
            chunk_text = text[start:end]
            last_para = chunk_text.rfind('\n\n')
            last_newline = chunk_text.rfind('\n')
            last_period = chunk_text.rfind('. ')
            last_space = chunk_text.rfind(' ')

            # Prefer breaking at paragraph, then sentence, then word boundary
            if last_para > chunk_size - 200:
                end = start + last_para + 2
            elif last_newline > chunk_size - 100:
                end = start + last_newline + 1
            elif last_period > chunk_size - 100:
                end = start + last_period + 2
            elif last_space > chunk_size - 100:
                end = start + last_space + 1

        # Extract chunk
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # Move start position (with overlap)
        start = end - overlap

        # Ensure we make progress
        if start <= chunks.__len__() * chunk_size - sum(len(c) for c in chunks):
            start = end

    return chunks


def extract_metadata_from_chunk(chunk: str):
    """
    Extract metadata from chunk (title, section, etc.)
    """
    lines = chunk.split('\n')
    title = "Unknown"

    # Try to find a header in the chunk
    for line in lines[:5]:  # Check first 5 lines
        header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if header_match:
            title = header_match.group(2).strip()
            break

    return {
        "title": title,
        "length": len(chunk)
    }


def convert_pdf_to_text(pdf_path: Path) -> str:
    """
    Convert PDF to text using PyMuPDF (more reliable than Docling for complex PDFs).
    """
    print(f"  Using PyMuPDF for PDF extraction...")

    doc = fitz.open(str(pdf_path))
    full_text = []

    for page_num in tqdm(range(len(doc)), desc="  Extracting pages"):
        page = doc[page_num]
        text = page.get_text()

        # Clean up the text
        text = text.strip()
        if text:
            full_text.append(text)

    doc.close()

    # Join all pages with double newline
    return "\n\n".join(full_text)


def index_pdf(pdf_path: Path, db_path: Path, collection_name: str):
    """
    Convert PDF to markdown, chunk it, and index into ChromaDB.
    """
    print(f"🚀 Starting indexing process for: {pdf_path}")

    # Check if PDF exists
    if not pdf_path.exists():
        print(f"❌ Error: PDF file not found at {pdf_path}")
        sys.exit(1)

    # Step 1: Convert PDF to text
    print(f"\n📄 Converting PDF to text...")
    try:
        text = convert_pdf_to_text(pdf_path)
        print(f"✅ Conversion complete! Document length: {len(text)} characters")
    except Exception as e:
        print(f"❌ Error converting PDF: {e}")
        sys.exit(1)

    # Step 2: Split into chunks
    print(f"\n✂️  Splitting document into chunks (size: {CHUNK_SIZE}, overlap: {CHUNK_OVERLAP})...")
    chunks = split_text_into_chunks(text)
    print(f"✅ Created {len(chunks)} chunks")

    # Step 3: Create ChromaDB client and collection
    print(f"\n💾 Setting up ChromaDB at: {db_path}")
    db_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(db_path))

    # Use sentence transformers for embeddings
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"  # Fast, good quality embeddings
    )

    # Delete existing collection if it exists
    try:
        client.delete_collection(name=collection_name)
        print(f"🗑️  Deleted existing collection: {collection_name}")
    except:
        pass

    collection = client.create_collection(
        name=collection_name,
        embedding_function=embedding_fn,
        metadata={"description": "Zephyr RTOS 3.7.0 Documentation"}
    )

    # Step 4: Add chunks to collection in batches
    print(f"\n🔄 Adding chunks to vector database...")
    batch_size = 100

    for i in tqdm(range(0, len(chunks), batch_size)):
        batch_chunks = chunks[i:i + batch_size]
        batch_ids = [f"chunk_{j}" for j in range(i, i + len(batch_chunks))]
        batch_metadatas = [extract_metadata_from_chunk(chunk) for chunk in batch_chunks]

        collection.add(
            documents=batch_chunks,
            ids=batch_ids,
            metadatas=batch_metadatas
        )

    print(f"\n✅ Successfully indexed {len(chunks)} chunks!")
    print(f"📊 Database location: {db_path.absolute()}")
    print(f"📊 Collection name: {collection_name}")

    # Test query
    print(f"\n🔍 Testing search functionality...")
    test_results = collection.query(
        query_texts=["How do I create a thread?"],
        n_results=3
    )
    print(f"✅ Search test successful! Found {len(test_results['documents'][0])} results")
    print(f"\nSample result:")
    print(f"  Title: {test_results['metadatas'][0][0]['title']}")
    print(f"  Preview: {test_results['documents'][0][0][:200]}...")


if __name__ == "__main__":
    print("=" * 70)
    print("  Zephyr RTOS Documentation Indexer for RAG")
    print("=" * 70)

    index_pdf(PDF_PATH, VECTOR_DB_PATH, COLLECTION_NAME)

    print("\n" + "=" * 70)
    print("  ✅ Indexing Complete!")
    print("=" * 70)
    print("\nNext steps:")
    print("  1. Install MCP server: cd rag && npm install")
    print("  2. Configure Claude Code (see SETUP.md)")
    print("  3. Use 'search_zephyr_docs' tool in Claude Code")
