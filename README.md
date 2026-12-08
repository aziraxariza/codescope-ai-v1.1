# CodeScope AI 🔍
  
> GraphRAG-powered autonomous code intelligence platform. Paste a GitHub URL — get architecture diagrams, security vulnerability detection, and AI-powered codebase Q&A.

![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?style=flat-square&logo=fastapi)
![Neo4j](https://img.shields.io/badge/Neo4j-Aura-blue?style=flat-square&logo=neo4j)
![Next.js](https://img.shields.io/badge/Next.js-14-black?style=flat-square&logo=nextdotjs)

---

## What it does

CodeScope AI analyzes any public GitHub repository and gives you:

- **Multi-language AST Parsing** — extracts every function, class, and call relationship using tree-sitter across Python, JavaScript/TypeScript, Java, Go, Rust, C/C++, Ruby, and PHP
- **Knowledge Graph** — stores the full code graph in Neo4j (nodes = functions/classes, edges = CALLS relationships)
- **GraphRAG Q&A** — answers questions about the codebase using vector search (Qdrant) + graph traversal (Neo4j), not just plain RAG
- **Security Scanning** — detects SQL injection, hardcoded secrets, command injection, and path traversal with LLM-generated explanations
- **Architecture Diagrams** — auto-generates Mermaid.js diagrams from cross-file call relationships, grouped into subgraphs by directory
- **Landing page** — a marketing page at `/` with a live animated call-graph visual; the analyzer itself lives at `/app`

---

## Demo

> Paste any public GitHub URL → stats appear in seconds → switch to Architecture or Chat

**Test repos to try:**
- `https://github.com/psf/requests` (Python)
- `https://github.com/expressjs/express` (JavaScript)
- `https://github.com/tiangolo/fastapi` (Python)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Code parsing | tree-sitter + tree-sitter-languages |
| Backend | FastAPI + Uvicorn |
| LLM (local) | Ollama + LLaMA 3.2 3B |
| LLM (cloud) | Groq API + LLaMA 3 8B |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Graph DB | Neo4j Aura Free |
| Vector DB | Qdrant Cloud Free |
| Frontend | Next.js 14 + Tailwind CSS |
| Diagrams | Mermaid.js |
| Deployment | Railway (backend) + Vercel (frontend) |

---

## Architecture

The pipeline separates structural code understanding (Neo4j) from semantic retrieval (Qdrant). Both stores are populated from the same Tree-sitter AST extraction and are combined at query time by the GraphRAG agent.

```mermaid
flowchart TD
    A["GitHub Repository URL"] --> B["Repository Ingestion<br/>Git clone"]
    B --> C["Tree-sitter AST Parser<br/>Python · JS/TS · Java · Go<br/>Rust · C/C++ · Ruby · PHP"]
    C --> D["Extracted Code Entities<br/>Functions · Classes · Call Relationships"]

    D --> E["Graph Construction"]
    D --> F["Embedding Generation<br/>sentence-transformers<br/>all-MiniLM-L6-v2 · 384 dimensions"]

    E --> G[("Neo4j Aura<br/>Function and Class nodes<br/>CALLS relationships")]
    F --> H[("Qdrant Cloud<br/>Per-function vectors<br/>Payload: name, file, calls, line")]

    I["User Question"] --> J["FastAPI /chat"]
    J --> K["GraphRAG Retrieval Agent"]
    K --> L["Vector Similarity Search<br/>Top 5 relevant functions"]
    H --> L
    K --> M["Neo4j Graph Traversal<br/>Expand callers and callees<br/>up to depth 2"]
    G --> M

    L --> N["Merge + Deduplicate Context<br/>Cap context at 15 functions"]
    M --> N
    N --> O["LLM Synthesis<br/>Ollama or Groq"]
    O --> P["FastAPI Response"]
    P --> Q["Next.js Frontend<br/>Chat · Architecture · Security"]
```

**Data flow:** Repository ingestion and AST parsing happen once during `POST /analyze`. The extracted entities populate Neo4j and Qdrant in parallel logical stages. For each `POST /chat`, Qdrant finds semantically similar functions and Neo4j expands the results with structurally connected callers/callees; the LLM receives the combined context.

## Project Structure

```
codescope/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI routes
│   │   ├── llm.py               # Ollama/Groq unified wrapper
│   │   ├── parser/
│   │   │   └── repo_parser.py   # tree-sitter AST parser
│   │   ├── graph/
│   │   │   └── neo4j_client.py  # Neo4j graph operations
│   │   ├── embeddings/
│   │   │   ├── embedder.py      # sentence-transformers
│   │   │   └── vector_store.py  # Qdrant operations
│   │   └── agents/
│   │       ├── graph_rag.py     # GraphRAG pipeline
│   │       ├── security_agent.py # Vulnerability scanner
│   │       └── diagram_agent.py  # Mermaid diagram generator
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── page.tsx             # Main UI (3 tabs)
│   │   └── layout.tsx
│   └── components/
│       └── MermaidDiagram.tsx   # Client-side Mermaid renderer
├── docker-compose.yml
└── .env.example
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check + LLM provider |
| POST | `/analyze` | Clone + parse + embed a repo |
| POST | `/chat` | GraphRAG Q&A |
| GET | `/security` | Vulnerability scan |
| GET | `/diagram/architecture` | File-level Mermaid diagram |
| GET | `/diagram/classes` | Class diagram |
| GET | `/stats` | Current graph statistics |

---

## What is GraphRAG?

Standard RAG retrieves context using only **vector similarity** — it finds functions that *sound like* they match your query. GraphRAG adds a second layer: after finding the top-k functions by vector search, it **traverses the Neo4j call graph** to pull in their callers and callees — functions that are structurally related even if semantically different.

User question
    ↓
Vector search → top 5 functions by similarity
    ↓
Neo4j traversal → their callers + callees (depth 2)
    ↓
Combined context (15+ functions)
    ↓
LLM answer with richer codebase understanding


This surfaces context that pure vector search misses — and it's the core technical differentiator of this project.

---

## Future Work

- Autonomous PR review agent
- GitHub Actions CI integration
- Real-time repo sync on push events
- Custom embedding fine-tuning on code corpora
- Self-improving security rule generation

---

``
last update : Aug 2026
``

