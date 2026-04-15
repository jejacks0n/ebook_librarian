# Project: The Librarian (Local AI Orchestrator)

## 1. High-Level Vision
An autonomous multi-agent system designed to curate a high-quality ebook library. The system identifies "exceptional" books based on user taste (from their existing library), finds sources for download, cleans metadata, and integrates them into an existing Calibre ecosystem.

## 2. Infrastructure & Environment
* **Host Machine:** MacBook Pro M1 (32GB Unified Memory).
* **Role:** Dedicated AI Orchestration Server.
* **Primary Backend:** Ollama (running Gemma 4 31B, Qwen 2.5 Coder, and Phi-4).
* **Frontend UI:** Open WebUI (Python 3.11 Virtual Environment).
* **Storage Architecture:**
    * Books and metadata reside on **Google Drive** (`My Drive/Media/EBooks`).
    * **Steambox (Debian)** runs Calibre/Calibre-Web in Docker, pointing to this Drive.
    * **M1 MBP** mounts this Drive locally via macOS CloudStorage for AI access.
    * **External Server:** Runs Jackett (search) and qBittorrent (downloads).

## 3. Tech Stack
* **Languages:** Python 3.11 (Primary), SQL (SQLite).
* **Frameworks:** CrewAI (for multi-agent orchestration).
* **LLM:** CrewAI's built-in `LLM` class via LiteLLM — `LLM(model="ollama/gemma4:31b", base_url="http://localhost:11434")`. No LangChain dependency.
* **Tools:**
    * `calibredb` CLI (for library management).
    * `sqlite3` (for read-only metadata lookups).
    * Jackett API (for torrent search).
    * qBittorrent API (for torrent management).

## 4. Architectural Rules
* **Database Safety:** All Python tools must access `metadata.db` in **Read-Only (RO)** mode to prevent locking conflicts with the Steambox Docker containers.
* **Pathing:** Use `pathlib` for all operations to handle spaces in the Google Drive mount point: `/Users/jejacks0n/Library/CloudStorage/GoogleDrive-jejacks0n@gmail.com`.
* **Agent Pattern:** Functions should be written as CrewAI `@tool`-decorated functions with clear docstrings. Tool files are named `<service_name>_tool.py` and live in `src/librarian/tools/`.
* **Project Structure:** Follows the CrewAI scaffolded layout — agents/task config in YAML, `@CrewBase` class in `crew.py`, entry points in `main.py`.

## 5. Project Structure
```
src/librarian/
    __init__.py
    crew.py              ← @CrewBase class with @agent/@task/@crew decorators
    main.py              ← run / curate / train / replay / test entry points
    models.py            ← Pydantic output models for all pipeline stages
    tools/
        __init__.py
        calibre_tool.py  ← implemented
        jackett_tool.py  ← TODO
        qbittorrent_tool.py  ← TODO
        metadata_tool.py     ← TODO
        ingest_tool.py       ← TODO
    config/
        agents.yaml      ← role / goal / backstory for each agent
        tasks.yaml       ← description / expected_output for each task
pyproject.toml           ← enables `crewai run`, `crewai replay`, etc.
.vscode/
    launch.json          ← Run & Debug panel configurations
    tasks.json           ← Cmd+Shift+B tasks
```

## 6. Multi-Agent Workflow
1.  **Curation Agent:** Analyzes the current Calibre library and uses an adjustable AI prompt (allowing user overrides for specific authors/genres) to recommend new books to acquire.
2.  **Sourcing Agent:** Takes the recommendations and searches for ebooks via Jackett (running on the external server).
3.  **Download Agent:** Sends identified torrents to qBittorrent (on the external server) and monitors for completion.
4.  **Quality & Metadata Agent:** Reviews downloaded ebooks for quality standards and correct format. Fetches and updates metadata from third-party sources.
5.  **Ingestion Agent:** Renames the verified file to a strict convention (`author_name - series_name series_number - title.file_format`) and safely ingests it into the Calibre library using the `calibredb` CLI.

## 7. Running the Project
```bash
crewai run          # full pipeline
crewai run          # (set LIBRARIAN_MODE=curate for curation only)
crewai replay <id>  # replay from a specific task
crewai train        # train the crew
crewai test         # test and evaluate
```
Or use the VSCodium Run & Debug panel (`Cmd+Shift+D`) for the launch configurations.

## 8. Current Implementation Progress
* [x] Ollama & Open WebUI installed and functional.
* [x] Project structure migrated to CrewAI scaffolded layout with `pyproject.toml`.
* [x] `src/librarian/tools/calibre_tool.py`: `search_calibre`, `get_library_stats`, `get_highly_rated_books`, `get_books_by_tag` — all `@tool`-decorated, SQLite RO access.
* [x] `src/librarian/crew.py`: `@CrewBase` with curation agent (fully wired) and sourcing agent (stub).
* [x] `src/librarian/main.py`: `run`, `curate`, `train`, `replay`, `test` entry points with step-level JSON logging to `./logs/`.
* [x] `src/librarian/models.py`: Pydantic models for all pipeline stages.
* [x] `.vscode/launch.json` + `tasks.json`: Run & Debug panel + `Cmd+Shift+B` shortcuts.
* [ ] Implement `src/librarian/tools/jackett_tool.py` (Search via Jackett).
* [ ] Implement `src/librarian/tools/qbittorrent_tool.py` (Download via qBittorrent).
* [ ] Implement `src/librarian/tools/metadata_tool.py` (Fetch/Update metadata).
* [ ] Implement `src/librarian/tools/ingest_tool.py` (Quality check, file renaming, `calibredb` integration).
* [ ] Define and wire remaining CrewAI agents and tasks (Download, Metadata, Ingestion).
