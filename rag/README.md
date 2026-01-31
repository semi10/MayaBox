# Zephyr RTOS Documentation RAG

Semantic search system for Zephyr RTOS 3.7.0 documentation using RAG (Retrieval-Augmented Generation).

## Quick Start

**On Windows:**
```bash
cd rag

# 1. Create virtual environment and install dependencies
setup_venv.bat

# 2. Index the Zephyr documentation (30-60 minutes)
index_zephyr_docs.bat

# 3. Configure Claude Code (see SETUP.md)

# 4. Restart Claude Code and start asking questions!
```

**On Linux/Mac:**
```bash
cd rag

# 1. Create virtual environment and install dependencies
chmod +x setup_venv.sh
./setup_venv.sh

# 2. Index the Zephyr documentation (30-60 minutes)
source venv/bin/activate
python index_zephyr_docs.py

# 3. Configure Claude Code (see SETUP.md)

# 4. Restart Claude Code and start asking questions!
```

## Files

- **`setup_venv.bat/sh`** - Sets up Python virtual environment and installs dependencies
- **`index_zephyr_docs.py`** - Initial indexing script for Zephyr PDF
- **`index_zephyr_docs.bat`** - Windows wrapper (auto-activates venv)
- **`add_to_rag.py`** - Add additional documents to the database
- **`add_to_rag.bat`** - Windows wrapper (auto-activates venv)
- **`zephyr_mcp_server.py`** - MCP server for Claude Code integration
- **`SETUP.md`** - Detailed setup instructions and troubleshooting

## Usage Examples

### Search Documentation

Just ask Claude Code questions about Zephyr:
```
"How do I configure a UART device in Zephyr?"
"Show me examples of thread synchronization"
"What are the available kernel primitives?"
```

### Add More Documents

**On Windows:**
```bash
# Add a single file
add_to_rag.bat ../my_notes.md

# Add multiple files
add_to_rag.bat file1.pdf file2.md file3.txt

# Add entire directory
add_to_rag.bat ../docs/
```

**On Linux/Mac:**
```bash
# Activate virtual environment first
source venv/bin/activate

# Add documents
python add_to_rag.py ../my_notes.md
python add_to_rag.py file1.pdf file2.md
python add_to_rag.py ../docs/
```

## Requirements

- Python 3.8+ (with venv support)
- ~2GB free disk space
- Zephyr PDF file in parent directory

## Architecture

```
User Question
     |
Claude Code
     |
MCP Server (zephyr_mcp_server.py)
     |
ChromaDB PersistentClient (local database)
     |
Relevant Documentation Chunks
     |
Claude Code (generates answer)
```

## Virtual Environment

All Python dependencies are installed in an isolated virtual environment (`./venv/`).

**Windows:** Batch files (`.bat`) automatically activate the virtual environment.

**Linux/Mac:** Activate manually with `source venv/bin/activate` before running Python scripts.

## Support

See [SETUP.md](SETUP.md) for detailed instructions and troubleshooting.

---

Built for MayaBox firmware development with Zephyr RTOS 3.7.0 (LTS)
