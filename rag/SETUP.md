# Zephyr RTOS Documentation RAG Setup Guide

This guide will help you set up a Retrieval-Augmented Generation (RAG) system for Zephyr RTOS documentation, enabling Claude Code to search and reference the full 3,943-page documentation.

## Overview

The system consists of:

- **Python scripts** to index documentation into a vector database (ChromaDB)
- **MCP server** (Python) to provide semantic search to Claude Code
- **Vector database** containing embedded chunks of Zephyr documentation
- **Virtual environment** for isolated Python dependencies

## Prerequisites

- Python 3.8+ (with venv support)
- The Zephyr PDF file (`zephyr3.7.0.pdf` in parent directory)

## Setup Instructions

### Step 1: Create Virtual Environment and Install Dependencies

**On Windows:**

```bash
cd rag
setup_venv.bat
```

**On Linux/Mac:**

```bash
cd rag
chmod +x setup_venv.sh
./setup_venv.sh
```

This will:

1. Create a Python virtual environment in `./venv/`
2. Activate the virtual environment
3. Install all required dependencies:
   - `chromadb` - Vector database
   - `sentence-transformers` - Embedding models
   - `mcp` - Model Context Protocol SDK
   - Other utilities

### Step 2: Index the Zephyr Documentation

**On Windows:**

```bash
index_zephyr_docs.bat
```

**On Linux/Mac:**

```bash
source venv/bin/activate
python index_zephyr_docs.py
```

This process will:

1. Convert the 3,943-page PDF to text
2. Split the document into ~800-character chunks with 200-character overlap
3. Generate embeddings using the `all-MiniLM-L6-v2` model
4. Store everything in `./zephyr_vectordb/`

**Expected output:**

```text
Starting indexing process...
Converting PDF to text...
Conversion complete! Document length: ~15,000,000 characters
Splitting document into chunks...
Created ~13,000 chunks
Setting up ChromaDB...
Adding chunks to vector database...
Successfully indexed chunks!
```

**Note:** The first run downloads the embedding model (~90MB). Subsequent runs are faster.

### Step 3: Configure Claude Code

Add the MCP server to Claude Code's configuration. You have two options:

#### Option A: Project-level configuration (Recommended)

Create a `.mcp.json` file in your project root directory:

**Windows:**

```json
{
  "mcpServers": {
    "zephyr-docs": {
      "command": "C:\\path\\to\\rag\\venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\rag\\zephyr_mcp_server.py"]
    }
  }
}
```

**Linux/Mac:**

```json
{
  "mcpServers": {
    "zephyr-docs": {
      "command": "/path/to/rag/venv/bin/python",
      "args": ["/path/to/rag/zephyr_mcp_server.py"]
    }
  }
}
```

#### Option B: User-level configuration (Global)

Add to your user settings file:

**Location:**

- Linux/Mac: `~/.claude/settings.json`
- Windows: `%USERPROFILE%\.claude\settings.json`

Add the same `mcpServers` configuration as above.

**Important:**

- Use the FULL absolute path to the Python executable in the venv
- Use the FULL absolute path to `zephyr_mcp_server.py`

### Step 4: Restart Claude Code

Restart Claude Code to load the new MCP server. The server will automatically start when Claude Code launches.

## Usage

### Searching Zephyr Documentation

I can now search the Zephyr documentation for you! Just ask questions like:

- "How do I create a thread in Zephyr?"
- "Show me UART driver configuration"
- "What are the kernel synchronization primitives?"
- "How does device tree work in Zephyr?"

I'll use the `search_zephyr_docs` tool to find relevant documentation sections.

### Adding Additional Documents

To add more documentation (your own notes, additional PDFs, markdown files):

**On Windows:**

```bash
add_to_rag.bat path/to/file.pdf
add_to_rag.bat path/to/notes.md path/to/guide.pdf
add_to_rag.bat path/to/docs_folder/
```

**On Linux/Mac:**

```bash
source venv/bin/activate
python add_to_rag.py path/to/file.pdf
python add_to_rag.py path/to/notes.md path/to/guide.pdf
python add_to_rag.py path/to/docs_folder/
```

Supported formats:

- PDF (`.pdf`)
- Markdown (`.md`)
- Text (`.txt`)
- reStructuredText (`.rst`)

## Virtual Environment Management

### Activating the Virtual Environment

If you need to run Python scripts manually:

**Windows:**

```bash
venv\Scripts\activate.bat
```

**Linux/Mac:**

```bash
source venv/bin/activate
```

### Deactivating the Virtual Environment

```bash
deactivate
```

### Recreating the Virtual Environment

If you need to start fresh:

**Windows:**

```bash
rmdir /s /q venv
setup_venv.bat
```

**Linux/Mac:**

```bash
rm -rf venv
./setup_venv.sh
```

## Troubleshooting

### "PDF file not found"

Make sure `zephyr3.7.0.pdf` is in the parent directory (`MayaBox/`).

### "Virtual environment not found"

Run `setup_venv.bat` (Windows) or `./setup_venv.sh` (Linux/Mac) first.

### "Collection not found"

Run the indexing script first to create the database:

- Windows: `index_zephyr_docs.bat`
- Linux/Mac: `python index_zephyr_docs.py` (with venv activated)

### MCP server not connecting

1. Check that the paths in `.mcp.json` are absolute and correct
2. Verify the Python executable path points to the venv
3. Check server logs in Claude Code output

### "Out of memory" during indexing

The PDF conversion is memory-intensive. Try:

- Closing other applications
- Increasing Python memory limit
- Processing in smaller batches (modify `batch_size` in script)

### Search returns no results

The database might be empty. Check the collection count:

```python
import chromadb
client = chromadb.PersistentClient(path="./zephyr_vectordb")
collection = client.get_collection("zephyr_docs")
print(collection.count())
```

Should return a large number (>1000). If 0, re-run indexing.

### Module import errors

Make sure you're using the virtual environment:

- Windows: Run scripts via `.bat` files or activate venv manually
- Linux/Mac: Always activate venv before running scripts: `source venv/bin/activate`

## Architecture Details

### Chunking Strategy

- **Chunk size:** 800 characters (~200 tokens)
- **Overlap:** 200 characters for context continuity
- **Boundary preservation:** Splits at markdown headers when possible

### Embedding Model

- **Model:** `all-MiniLM-L6-v2`
- **Dimensions:** 384
- **Speed:** ~1000 chunks/second
- **Quality:** Good balance of speed and accuracy

### Database

- **Type:** ChromaDB with PersistentClient (local SQLite-based)
- **Location:** `./zephyr_vectordb/`
- **Persistence:** Automatic (no external server needed)
- **Size:** ~500MB for full Zephyr docs

## Configuration Options

### Modify chunk size

Edit `CHUNK_SIZE` and `CHUNK_OVERLAP` in:

- `index_zephyr_docs.py`
- `add_to_rag.py`

Larger chunks = more context, fewer results
Smaller chunks = more precise, more results

### Change number of search results

In `zephyr_mcp_server.py`, modify `DEFAULT_N_RESULTS` (default: 5, max: 20).

### Use a different embedding model

In Python files, change:

```python
model_name="all-MiniLM-L6-v2"  # Try: "all-mpnet-base-v2" (slower, better)
```

## Performance

- **Indexing time:** 30-60 minutes (one-time)
- **Database size:** ~500MB
- **Search time:** <1 second
- **Memory usage:** ~200MB (server running)

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Verify all dependencies are installed in the virtual environment
3. Check server logs in Claude Code
4. Ensure the PDF file exists and is readable
