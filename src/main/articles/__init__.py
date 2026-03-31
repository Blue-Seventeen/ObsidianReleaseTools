"""Article discovery and state management services."""

from src.main.articles.models import (
    ArticleIdentity,
    ArticlePathRecord,
    ArticleRecord,
    VaultScanReport,
)
from src.main.articles.service import ArticleService
from src.main.articles.preview import (
    ArticlePreview,
    ArticlePreviewService,
    PreviewExtractionError,
)
from src.main.articles.db_repository import (
    DatabaseArticleRepository,
    HybridArticleRepository,
)

__all__ = [
    # Core models
    "ArticleIdentity",
    "ArticlePathRecord",
    "ArticleRecord",
    "VaultScanReport",
    # Services
    "ArticleService",
    # Preview
    "ArticlePreview",
    "ArticlePreviewService",
    "PreviewExtractionError",
    # Repository
    "DatabaseArticleRepository",
    "HybridArticleRepository",
]
