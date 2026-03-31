"""Platform analytics aggregation module.

This module provides data aggregation and query functionality for the
analytics page, consuming the shared repo context for database access.
"""

from __future__ import annotations

from src.main.analytics.models import (
    ArticleSnapshot,
    DashboardData,
    HeatmapData,
    HeatmapRow,
    MetricType,
    PageMeta,
    PeriodAnalytics,
    PeriodType,
    PlatformDailyStats,
    PlatformPerformanceRow,
    RankingItem,
    RankingMetricType,
    StatItem,
    SummaryCard,
    TagAnalysis,
    TagCloudItem,
    TagDailyStats,
    TagPerformanceItem,
    TopContent,
    TrendPoint,
    TrendSeries,
)
from src.main.analytics.repository import AnalyticsRepository
from src.main.analytics.service import AnalyticsService

__all__ = [
    # Models
    "ArticleSnapshot",
    "DashboardData",
    "HeatmapData",
    "HeatmapRow",
    "MetricType",
    "PageMeta",
    "PeriodAnalytics",
    "PeriodType",
    "PlatformDailyStats",
    "PlatformPerformanceRow",
    "RankingItem",
    "RankingMetricType",
    "StatItem",
    "SummaryCard",
    "TagAnalysis",
    "TagCloudItem",
    "TagDailyStats",
    "TagPerformanceItem",
    "TopContent",
    "TrendPoint",
    "TrendSeries",
    # Repository
    "AnalyticsRepository",
    # Service
    "AnalyticsService",
]
