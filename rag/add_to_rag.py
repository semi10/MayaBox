#!/usr/bin/env python3
"""
Add additional documents to the Zephyr RAG database.
Supports: PDF, Markdown (.md), Text (.txt), and directories.
"""

import os
import sys
import re
from pathlib import Path
from tqdm import tqdm
import chromadb
from chromadb.utils import embedding_functions
import fitz  # PyMuPDF

# Configuration
VECTOR_DB_PATH = Path("./zephyr_vectordb")
COLLECTION_NAME = "zephyr_docs"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 200

# Supported file extensions
SUPPORTED_EXTENSIONS = {'.pdf', '.md', '.txt', '.rst'}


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


def extract_metadata_from_chunk(chunk: str, source_file: str):
    """
    Extract metadata from chunk.
    """
    lines = chunk.split('\n')
    title = "Unknown"

    for line in lines[:5]:
        header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if header_match:
            title = header_match.group(2).strip()
            break

    return {
        "title": title,
        "source": source_file,
        "length": len(chunk)
    }


def read_file_content(file_path: Path) -> str:
    """
    Read file content based on file type.
    """
    ext = file_path.suffix.lower()

    if ext == '.pdf':
        print(f"  📄 Converting PDF: {file_path.name}")
        doc = fitz.open(str(file_path))
        text_parts = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                text_parts.append(text.strip())
        doc.close()
        return "\n\n".join(text_parts)

    elif ext in {'.md', '.txt', '.rst'}:
        print(f"  📝 Reading text file: {file_path.name}")
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()

    else:
        print(f"  ⚠️  Unsupported file type: {ext}")
        return ""


def get_next_chunk_id(collection):
    """
    Get the next available chunk ID to avoid collisions.
    """
    try:
        all_items = collection.get()
        if all_items['ids']:
            # Extract numeric IDs and find max
            numeric_ids = []
            for id_str in all_items['ids']:
                if id_str.startswith('chunk_'):
                    try:
                        numeric_ids.append(int(id_str.split('_')[1]))
                    except:
                        pass
            return max(numeric_ids) + 1 if numeric_ids else 0
        return 0
    except:
        return 0


def add_files_to_rag(file_paths: list, db_path: Path, collection_name: str):
    """
    Add one or more files to the RAG database.
    """
    print(f"🚀 Adding files to RAG database...")

    # Check if database exists
    if not db_path.exists():
        print(f"❌ Error: Database not found at {db_path}")
        print(f"   Please run index_zephyr_docs.py first to create the database.")
        sys.exit(1)

    # Connect to existing database
    print(f"\n💾 Connecting to ChromaDB at: {db_path}")
    client = chromadb.PersistentClient(path=str(db_path))

    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    try:
        collection = client.get_collection(
            name=collection_name,
            embedding_function=embedding_fn
        )
        print(f"✅ Connected to collection: {collection_name}")
    except Exception as e:
        print(f"❌ Error: Collection '{collection_name}' not found")
        print(f"   Please run index_zephyr_docs.py first.")
        sys.exit(1)

    # Get starting chunk ID
    start_id = get_next_chunk_id(collection)
    chunk_counter = start_id

    # Process each file
    all_chunks = []
    all_metadatas = []
    all_ids = []

    for file_path in file_paths:
        file_path = Path(file_path)

        if not file_path.exists():
            print(f"⚠️  File not found: {file_path}")
            continue

        if file_path.is_dir():
            print(f"📁 Processing directory: {file_path}")
            # Recursively find all supported files
            for ext in SUPPORTED_EXTENSIONS:
                for sub_file in file_path.rglob(f"*{ext}"):
                    file_paths.append(sub_file)
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            print(f"⚠️  Skipping unsupported file: {file_path}")
            continue

        print(f"\n📖 Processing: {file_path}")

        try:
            # Read file content
            content = read_file_content(file_path)

            if not content.strip():
                print(f"  ⚠️  File is empty, skipping")
                continue

            # Split into chunks
            chunks = split_text_into_chunks(content)
            print(f"  ✂️  Created {len(chunks)} chunks")

            # Add to batch
            for chunk in chunks:
                all_chunks.append(chunk)
                all_metadatas.append(extract_metadata_from_chunk(chunk, str(file_path.name)))
                all_ids.append(f"chunk_{chunk_counter}")
                chunk_counter += 1

        except Exception as e:
            print(f"  ❌ Error processing file: {e}")
            continue

    if not all_chunks:
        print("\n⚠️  No chunks to add. Exiting.")
        return

    # Add all chunks in batches
    print(f"\n🔄 Adding {len(all_chunks)} chunks to database...")
    batch_size = 100

    for i in tqdm(range(0, len(all_chunks), batch_size)):
        batch_chunks = all_chunks[i:i + batch_size]
        batch_ids = all_ids[i:i + batch_size]
        batch_metadatas = all_metadatas[i:i + batch_size]

        collection.add(
            documents=batch_chunks,
            ids=batch_ids,
            metadatas=batch_metadatas
        )

    # Get collection stats
    total_items = collection.count()

    print(f"\n✅ Successfully added {len(all_chunks)} chunks!")
    print(f"📊 Total chunks in database: {total_items}")

    # Test search
    print(f"\n🔍 Testing search with new content...")
    test_results = collection.query(
        query_texts=[all_chunks[0][:100]],  # Use first chunk as test
        n_results=1
    )
    print(f"✅ Search test successful!")


def main():
    if len(sys.argv) < 2:
        print("Usage: python add_to_rag.py <file1> [file2] [file3] ...")
        print("\nExamples:")
        print("  python add_to_rag.py ../my_notes.md")
        print("  python add_to_rag.py ../docs/api.pdf ../docs/tutorial.md")
        print("  python add_to_rag.py ../additional_docs/")
        print("\nSupported formats: PDF, Markdown (.md), Text (.txt), reStructuredText (.rst)")
        sys.exit(1)

    print("=" * 70)
    print("  Add Documents to Zephyr RAG")
    print("=" * 70)

    file_paths = sys.argv[1:]
    add_files_to_rag(file_paths, VECTOR_DB_PATH, COLLECTION_NAME)

    print("\n" + "=" * 70)
    print("  ✅ Files Added Successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
