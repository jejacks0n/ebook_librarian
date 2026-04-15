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
