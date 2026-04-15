# The Librarian

The Librarian is an autonomous ebook curation system built with [CrewAI](https://crewai.com/). It analyzes your local Calibre library to understand your reading taste and recommends new, highly-rated books that you don't already own.

## Overview

This project uses a CrewAI orchestrator to coordinate specialized AI agents that:
1. **Analyze:** Read your Calibre library metadata (ratings, tags, authors, and series).
2. **Curate:** Build a personalized taste profile and recommend new books tailored to your demonstrated preferences.
3. **Source:** *(Coming Soon)* Automatically find and acquire recommended books.

## Getting Started

### Prerequisites

* Python 3.10+
* A local installation of [Calibre](https://calibre-ebook.com/)
* [Ollama](https://ollama.com/) (or another supported LLM backend)

### Setup

1. **Install dependencies:**
   ```bash
   pip install -e .
   ```

2. **Configure your LLM:**
   The agents use local language models via Ollama by default (e.g., `gemma4:31b` or `llama3.1:8b`). Ensure your preferred model is downloaded and running.

## Usage

To run the curation step and generate recommendations based on your library:

```bash
python crew.py --curate-only
```

*(Note: Agent execution logs, including prompts and tool outputs, are saved to the `logs/` directory for observability).*
