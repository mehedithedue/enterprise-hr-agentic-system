# Reach AI services through adapters, with Chroma as the vector database

Models and vector databases change quickly, and we want to try several. So the app talks to two small interfaces in `backend/app/ai/ports.py`, `Embedder` and `VectorStore`, and one adapter for each holds everything that belongs to an outside product. Step 7 adds an interface for chat in the same way.

Vectors are kept in Chroma, run as a small local server. We chose it to learn with a real vector database, although the 185 sections we have would also fit in SQLite.

## Considered options

- **Chroma.** Installed with Python, free, and common in RAG examples. Chosen.
- **Qdrant.** Strong at filtering and at large scale. More than one program needs its server, which usually runs in Docker.
- **LanceDB.** Works from a folder, without a server. Less common in learning material.
- **pgvector.** The best fit once HR data is in PostgreSQL, because there is only one database. Planned for that move.
- **Vectors in SQLite, compared with NumPy.** The simplest, and what we had first. It teaches nothing about vector databases.

## Consequences

- **Chroma is a server, not a folder opened by the app.** We tried the folder: after a second program wrote to it, the next search in the first one failed with an internal error.
- **Chroma holds vectors and facts that never change for a version,** such as the title, heading and page. Text, status and readers stay in the HR database. Permissions have one truth, and Chroma is told which policies it may search.
- **Two databases can't be saved in one step.** So vectors are added before a policy is published and removed after it is retired. If something fails in between, vectors are left over that no search can reach.
- **Chroma can be deleted at any time.** `make index` builds it again from the HR database.
