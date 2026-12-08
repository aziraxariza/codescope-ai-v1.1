# CodeScope AI — Interview Guide

This guide documents the current implementation and gives a concise way to explain the project in a technical interview.

## 1. One-minute project pitch

CodeScope AI is a code-intelligence platform that analyzes a public GitHub repository. It uses Tree-sitter to extract functions, classes and call relationships from multiple programming languages. It stores the structural relationships in Neo4j and function embeddings in Qdrant. When a user asks a question, the GraphRAG pipeline retrieves semantically relevant functions from Qdrant, expands the context through the Neo4j call graph, and asks an LLM (Ollama or Groq) to synthesize an answer. The platform also exposes architecture diagrams and a rule-based security scan with LLM-generated explanations.

## 2. Architecture and component responsibilities

| Component | Responsibility | Key implementation |
|---|---|---|
| Repository ingestion | Clone the supplied GitHub repository | `clone_repo()` in `backend/app/parser/repo_parser.py` |
| AST parsing | Extract functions, classes and calls across supported languages | Tree-sitter grammar configuration in `LANGUAGES` |
| Graph storage | Persist entities and `CALLS` edges | `GraphDB.load_nodes()` in `backend/app/graph/neo4j_client.py` |
| Embeddings | Convert function metadata into 384-dimensional vectors | `all-MiniLM-L6-v2` in `backend/app/embeddings/embedder.py` |
| Vector storage | Upsert and search function vectors | Qdrant collection `code_functions` |
| GraphRAG | Combine vector hits with graph neighbors | `graphrag_chat()` in `backend/app/agents/graph_rag.py` |
| LLM | Generate codebase answers and explain security findings | `backend/app/llm.py` |
| API | Expose analysis, chat, security, diagrams and stats | FastAPI in `backend/app/main.py` |
| UI | Provide landing page and analyzer experience | Next.js app in `frontend/app` |

## 3. End-to-end analysis flow

1. The client submits a repository URL to `POST /analyze`.
2. The backend clones the repository into `REPO_PATH`.
3. Tree-sitter parses supported source files and extracts function/class nodes, source file paths, line numbers and function-call names.
4. The backend clears and repopulates Neo4j with Function and Class nodes and `CALLS` relationships.
5. It clears the Qdrant collection, embeds function representations with Sentence Transformers, and upserts vectors with metadata payloads.
6. The API returns analysis statistics such as parsed files, functions, classes, graph edges, vector count and language counts.

## 4. How GraphRAG works here

**Plain vector RAG** finds functions that are semantically similar to a user query. That can miss functions that are important because of their relationships rather than their wording.

CodeScope AI adds graph expansion:

1. Embed the user's question and search Qdrant for the top 5 matching function vectors.
2. For each hit, ask Neo4j for functions connected through call relationships (up to depth 2).
3. Merge and deduplicate the semantic hits and graph neighbors.
4. Cap the assembled context at 15 functions to control prompt size.
5. Send the context and question to the configured LLM.
6. Return the answer, original vector sources, graph expansion count and total context count.

**Interview distinction:** Qdrant answers “Which functions are semantically relevant?” Neo4j answers “Which functions are structurally connected to those results?”

## 5. Data model

### Neo4j

- `(:Function {name, file, cls, start_line})`
- `(:Class {name, file})`
- `(:Function)-[:CALLS]->(:Function)`

The parser captures class membership in a function's `class` field. The graph loader stores that value as `f.cls`. The current graph loader creates explicit `CALLS` relationships; do not claim that it currently writes `CONTAINS` relationships.

### Qdrant

- Collection: `code_functions`
- Vector size: 384
- Distance: cosine
- Embedding model: `all-MiniLM-L6-v2`
- Payload: function name, file path, class name, call names and start line

When Qdrant cloud credentials are absent, the vector-store module falls back to in-memory Qdrant. In-memory data does not persist across process restarts.

## 6. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health response and configured LLM provider |
| POST | `/analyze` | Clone, parse, load graph and store embeddings |
| POST | `/chat` | GraphRAG question answering |
| GET | `/security` | Scan the cloned repository and explain up to five findings |
| GET | `/diagram/architecture` | Return a file-level Mermaid diagram |
| GET | `/diagram/classes` | Return a class Mermaid diagram |
| GET | `/stats` | Return graph counts |

Interactive API documentation is available from FastAPI at `/docs` when the backend is running.

## 7. Security scanner: explain its limits accurately

The current scanner uses line-oriented regular-expression patterns for four categories: SQL injection, hardcoded secrets, command injection and path traversal. It assigns severity labels and asks the LLM to explain up to five findings.

It is a heuristic demonstration, not a complete static-analysis engine. Regex can produce false positives and false negatives, and scanning a single line at a time can miss multi-line flows. Do not describe the current scanner as data-flow analysis, taint analysis, or a guarantee that a repository is secure.

## 8. Useful trade-offs to discuss

- **Tree-sitter vs regex parsing:** Tree-sitter provides language-aware syntax trees and supports several grammars; regex is used only by the current lightweight security-pattern scanner.
- **Neo4j vs relational storage:** Neo4j naturally models code entities and call relationships, making neighborhood traversal expressive.
- **Qdrant vs graph-only retrieval:** Vector search provides semantic relevance; graph traversal restores structural context. The two retrieval methods complement each other.
- **Local vs hosted LLM:** Ollama can run locally without a cloud LLM key; Groq provides a hosted inference path. Both are selected through `LLM_PROVIDER`.
- **Depth and context caps:** Bounded graph depth and a context cap constrain query expansion and LLM prompt size, though a larger cap may improve coverage at increased latency and token cost.
- **Single active repository state:** The current implementation clears the graph and vector collection before analyzing another repository. It is not yet an isolated multi-tenant repository store.

## 9. Current limitations worth acknowledging

- The repository endpoint currently accepts public GitHub HTTPS URLs and clones the repository; it does not implement authenticated private-repository access.
- One active graph/vector corpus is maintained; analyzing another repository clears the previous corpus.
- The security scanner is regex-based and heuristic.
- Neo4j is required to initialize the backend graph client; configure its credentials before starting the API.
- Qdrant can use an in-memory fallback, but that fallback is ephemeral.
- The current graph loader persists `CALLS` edges. Although the parser records a function's enclosing class, it does not currently create an explicit `CONTAINS` edge.
- The FastAPI CORS configuration currently allows all origins; this should be restricted for production.
- The README's listed deployment providers describe the intended deployment stack; verify live deployment status separately before presenting it as currently deployed.

## 10. Likely interview questions

**Q: Why use both Neo4j and Qdrant?**  
A: They solve different retrieval problems. Qdrant retrieves functions by semantic similarity, while Neo4j expands results based on call-graph relationships. Combining them supplies both semantic and structural context.

**Q: What exactly is stored as an embedding?**  
A: The current text representation contains a function name, file path, enclosing class name and called function names. Sentence Transformers maps that representation to a normalized 384-dimensional vector.

**Q: Why Tree-sitter?**  
A: It provides grammar-based parsing across multiple programming languages and exposes syntax nodes that can be traversed to extract definitions and call expressions.

**Q: How do you avoid duplicate context?**  
A: The GraphRAG agent tracks seen function names while adding graph neighbors, so a function already returned by vector search is not appended again.

**Q: What happens when no repository has been analyzed?**  
A: If vector search returns no hits, the chat agent returns a message asking the user to analyze a GitHub URL first.

**Q: Why cap the context?**  
A: To bound prompt size, token usage and latency. The current agent caps assembled context at 15 entries.

**Q: Is the security scanner a full vulnerability analyzer?**  
A: No. It is a heuristic regex scanner for four categories. The LLM explains matched snippets; it does not prove exploitability or provide complete coverage.

**Q: What happens if Qdrant credentials are missing?**  
A: The vector-store module uses an in-memory Qdrant client. That is useful for local experiments, but the vectors are lost when the process ends.

**Q: What is the main limitation of the current design?**  
A: The system keeps one active repository's graph and vector corpus and clears it before a new analysis. A production multi-user version should isolate data by repository/workspace and user, then enforce authorization on every request.

## 11. Suggested interview walkthrough

1. Start with the user problem: understanding an unfamiliar repository requires both semantic search and knowledge of how functions call each other.
2. Show the Tree-sitter parser and its language configuration.
3. Explain the dual-write indexing stage: Neo4j for relationships, Qdrant for embeddings.
4. Trace one question through vector retrieval, graph expansion, deduplication and LLM synthesis.
5. Explain the security scanner as a heuristic subsystem and state its limitations.
6. Close with next engineering steps: repository isolation, stronger security analysis, authentication/authorization, CORS restrictions, background analysis jobs and automated tests.

## 12. Honest demo checklist

- Set the Neo4j connection variables and confirm Aura connectivity.
- Choose `LLM_PROVIDER=ollama` with Ollama running and the configured model available, or `LLM_PROVIDER=groq` with a valid Groq API key.
- Configure Qdrant Cloud credentials if persistent vector storage is required; otherwise understand that the in-memory fallback is temporary.
- Start the backend and check `GET /health` and `/docs`.
- Start the frontend and submit a public GitHub repository.
- Verify the analysis statistics, ask a question in Chat, inspect the architecture diagram and view security findings.
- Avoid using real production secrets in a demo repository.
