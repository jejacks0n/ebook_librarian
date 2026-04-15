from pydantic import BaseModel, Field


class BookRecommendation(BaseModel):
    title: str
    author: str
    genre: str
    reason: str = Field(description="Why this fits the user's taste profile")


class CurationOutput(BaseModel):
    taste_summary: str = Field(description="A short summary of the user's taste based on their library")
    recommendations: list[BookRecommendation]


class TorrentCandidate(BaseModel):
    title: str
    author: str
    torrent_hash: str
    source: str
    file_format: str  # epub, mobi, pdf, etc.
    size_mb: float


class SourcingOutput(BaseModel):
    found: list[TorrentCandidate]
    not_found: list[str] = Field(description="Titles from recommendations that had no viable torrent")


class DownloadOutput(BaseModel):
    completed: list[TorrentCandidate]
    failed: list[TorrentCandidate]


class IngestedBook(BaseModel):
    original_file: str
    renamed_file: str
    calibre_id: int
    title: str
    author: str


class IngestionOutput(BaseModel):
    ingested: list[IngestedBook]
    skipped: list[str] = Field(description="Files that failed quality checks or were already in library")
