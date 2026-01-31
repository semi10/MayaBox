#!/usr/bin/env python3
"""
Zephyr RTOS Documentation MCP Server
Provides semantic search over Zephyr documentation using ChromaDB with local persistence.
"""

import sys
import json
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configuration
SCRIPT_DIR = Path(__file__).parent.resolve()
VECTOR_DB_PATH = SCRIPT_DIR / "zephyr_vectordb"
COLLECTION_NAME = "zephyr_docs"
DEFAULT_N_RESULTS = 5


class ZephyrDocsServer:
    def __init__(self):
        self.server = Server("zephyr-docs")
        self.collection = None
        self.embedding_fn = None
        self._setup_handlers()

    def _init_collection(self):
        """Initialize ChromaDB collection and embedding model at startup."""
        if self.collection is not None:
            return

        print("[Init] Loading embedding model...", file=sys.stderr)

        if not VECTOR_DB_PATH.exists():
            raise RuntimeError(
                f"Vector database not found at {VECTOR_DB_PATH}. "
                "Please run index_zephyr_docs.py first."
            )

        # Pre-load the embedding model
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )

        client = chromadb.PersistentClient(path=str(VECTOR_DB_PATH))
        self.collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embedding_fn
        )
        print(f"[Init] Ready! Collection: {COLLECTION_NAME} ({self.collection.count()} chunks)", file=sys.stderr)

    def _get_collection(self):
        """Get the ChromaDB collection."""
        if self.collection is None:
            self._init_collection()
        return self.collection

    def _setup_handlers(self):
        @self.server.list_tools()
        async def list_tools():
            return [
                Tool(
                    name="search_zephyr_docs",
                    description=(
                        "Search Zephyr RTOS 3.7.0 documentation using semantic search. "
                        "Returns the most relevant documentation sections based on your query. "
                        "Use this to find information about Zephyr APIs, configuration, device drivers, "
                        "kernel services, device tree, build system, and more."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": (
                                    "The search query. Can be a question (e.g., 'How do I create a thread?') "
                                    "or keywords (e.g., 'UART driver configuration')"
                                ),
                            },
                            "n_results": {
                                "type": "number",
                                "description": f"Number of results to return (default: {DEFAULT_N_RESULTS}, max: 20)",
                                "default": DEFAULT_N_RESULTS,
                            },
                        },
                        "required": ["query"],
                    },
                ),
                Tool(
                    name="get_collection_stats",
                    description="Get statistics about the Zephyr documentation database, including total chunks indexed.",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    },
                ),
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict):
            try:
                if name == "search_zephyr_docs":
                    return await self._handle_search(arguments)
                elif name == "get_collection_stats":
                    return await self._handle_stats()
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]

    async def _handle_search(self, args: dict):
        query = args.get("query", "").strip()
        if not query:
            raise ValueError("Query cannot be empty")

        n_results = min(max(1, args.get("n_results", DEFAULT_N_RESULTS)), 20)

        print(f"[Search] Query: \"{query}\", Results: {n_results}", file=sys.stderr)

        collection = self._get_collection()
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
        )

        if not results["documents"][0]:
            return [TextContent(
                type="text",
                text=f'No results found for query: "{query}"\n\nTry rephrasing your query or using different keywords.'
            )]

        # Format results
        output = f"# Zephyr RTOS Documentation Search Results\n\n"
        output += f"**Query:** {query}\n"
        output += f"**Found:** {len(results['documents'][0])} relevant sections\n\n"
        output += "---\n\n"

        for i, (doc, metadata, distance) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results.get("distances", [[]])[0] or [None] * len(results["documents"][0])
        )):
            output += f"## Result {i + 1}\n\n"

            if metadata:
                title = metadata.get("title", "Unknown")
                if title and title != "Unknown":
                    output += f"**Section:** {title}\n"
                source = metadata.get("source")
                if source:
                    output += f"**Source:** {source}\n"

            if distance is not None:
                similarity = 1 - distance
                output += f"**Relevance:** {similarity:.3f}\n"

            output += f"\n{doc}\n\n"
            output += "---\n\n"

        return [TextContent(type="text", text=output)]

    async def _handle_stats(self):
        collection = self._get_collection()
        count = collection.count()

        stats = {
            "collection_name": COLLECTION_NAME,
            "total_chunks": count,
            "database_path": str(VECTOR_DB_PATH),
            "embedding_model": "all-MiniLM-L6-v2",
        }

        output = "# Zephyr Documentation Database Statistics\n\n"
        output += "\n".join(f"**{key}:** {value}" for key, value in stats.items())

        return [TextContent(type="text", text=output)]

    async def run(self):
        print("[Server] Zephyr MCP Server starting...", file=sys.stderr)
        # Pre-load embedding model and collection at startup
        self._init_collection()
        print("[Server] Running on stdio", file=sys.stderr)
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(read_stream, write_stream, self.server.create_initialization_options())


async def main():
    server = ZephyrDocsServer()
    await server.run()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
