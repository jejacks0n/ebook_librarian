import os

from crewai import LLM, Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task

from librarian.models import CurationOutput
from librarian.tools.calibre_tool import (
    get_books_by_tag,
    get_highly_rated_books,
    get_library_stats,
    search_calibre,
)


# ---------------------------------------------------------------------------
# LLM Configuration
# Swap `model` here to change the backend for all agents.
# For reliable tool use, a hosted model (e.g. claude-haiku, gemini-flash) is
# recommended. For local-only, gemma4:31b or qwen2.5-coder are reasonable.
# ---------------------------------------------------------------------------

def make_llm(model: str = "gemma4:26b") -> LLM:
    return LLM(model=f"ollama/{model}", temperature=0.3, base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"))


@CrewBase
class LibrarianCrew:
    """The Librarian — autonomous ebook curation crew."""

    agents: list[BaseAgent]
    tasks: list[Task]

    # -----------------------------------------------------------------------
    # Agents
    # -----------------------------------------------------------------------

    @agent
    def curation_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["curation_agent"],  # type: ignore[index]
            tools=[
                get_library_stats,
                get_highly_rated_books,
                get_books_by_tag,
                search_calibre,
            ],
            llm=make_llm(),
            verbose=True,
        )

    @agent
    def sourcing_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["sourcing_agent"],  # type: ignore[index]
            tools=[],  # TODO: add jackett tools
            llm=make_llm(),
            verbose=True,
        )

    # -----------------------------------------------------------------------
    # Tasks
    # -----------------------------------------------------------------------

    @task
    def curation_task(self) -> Task:
        return Task(
            config=self.tasks_config["curation_task"],  # type: ignore[index]
            output_pydantic=CurationOutput,
        )

    @task
    def sourcing_task(self) -> Task:
        return Task(
            config=self.tasks_config["sourcing_task"],  # type: ignore[index]
        )

    # -----------------------------------------------------------------------
    # Crews
    # -----------------------------------------------------------------------

    @crew
    def crew(self) -> Crew:
        """Full pipeline: curation → sourcing → (download → metadata → ingest)."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )

    def curate(self) -> Crew:
        """Curation-only crew. Use for prompt tuning without running the full pipeline."""
        return Crew(
            agents=[self.curation_agent()],
            tasks=[self.curation_task()],
            process=Process.sequential,
            verbose=True,
        )
