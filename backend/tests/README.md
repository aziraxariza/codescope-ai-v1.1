# Backend tests

Run from the `backend/` directory after installing `requirements.txt` and the pytest runner:

```bash
python -m pytest -q
```

The current tests are intentionally small unit tests for parser configuration and callee-name normalization. They do not require a live Neo4j Aura instance, Qdrant Cloud credentials or an LLM provider. Integration tests for those services should be added with isolated test instances/mocks before treating the full application pipeline as covered.
