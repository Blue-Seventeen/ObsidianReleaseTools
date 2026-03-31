"""Analytics models for data aggregation and reporting.

This module provides data models for analytics functionality including
period types, metrics, and aggregation results.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any


class PeriodType(str, Enum):
    """Time period types for analytics queries."""

    TODAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"
    ALL = "all"


class MetricType(str, Enum):
    """Metric types for trend analysis."""

    READ = "read"
    PUBLISH = "publish"
    ENGAGEMENT = "engagement"
    FANS = "fans"
    REVENUE = "revenue"


class RankingMetricType(str, Enum):
    """Metric types for content ranking."""

    READ = "read"
    LIKE = "like"
    SHARE = "share"


@dataclass
class SummaryCard:
    """Summary card data for dashboard."""

    key: str
    label: str
    value: str
    detail: str
    trend_direction: str  # "up", "down", "neutral"
    trend_value: str


@dataclass
class TrendPoint:
    """Single data point in a trend series."""

    label: str
    values: dict[str, int]  # platform_id -> value


@dataclass
class TrendSeries:
    """Trend data for a specific metric across platforms."""

    metric: MetricType
    subtitle: str
    labels: list[str]
    series: dict[str, dict[str, list[int]]]  # metric -> {platform_id -> [values]}


@dataclass
class PeriodAnalytics:
    """Analytics data for a specific time period."""

    period: PeriodType
    summary_cards: list[SummaryCard]
    trend: TrendSeries


@dataclass
class StatItem:
    """Stat item for ranking entries."""

    label: str
    value: str
    icon: str


@dataclass
class RankingItem:
    """Content ranking item."""

    title: str
    platform: str
    primary_stat: StatItem
    secondary_stat: StatItem
    progress: int


@dataclass
class TopContent:
    """Top content rankings by metric."""

    default_metric: RankingMetricType
    items_by_metric: dict[RankingMetricType, list[RankingItem]]


@dataclass
class PlatformPerformanceRow:
    """Platform performance comparison row."""

    platform: str
    publish_count: str
    read_count: str
    engagement_rate: str
    fan_growth: str
    trend_direction: str
    trend_value: str


@dataclass
class TagCloudItem:
    """Tag cloud item."""

    label: str


@dataclass
class TagPerformanceItem:
    """Tag performance analysis item."""

    label: str
    value_label: str
    percentage: int


@dataclass
class TagAnalysis:
    """Tag analysis data."""

    cloud: list[TagCloudItem]
    performance: list[TagPerformanceItem]


@dataclass
class HeatmapRow:
    """Heatmap row for publishing activity."""

    day_key: str
    label: str
    values: list[int]


@dataclass
class HeatmapData:
    """Publishing activity heatmap data."""

    subtitle: str
    months: list[str]
    rows: list[HeatmapRow]


@dataclass
class AnalyticsMeta:
    """Analytics page metadata."""

    default_period: PeriodType
    default_metric: MetricType
    periods: dict[str, dict[str, str]]
    metrics: dict[str, dict[str, str]]
    ranking_metrics: dict[str, dict[str, str]]
    platforms: dict[str, dict[str, Any]]


@dataclass
class PageMeta:
    """Page-level metadata."""

    title: str
    subtitle: str
    updated_at: str


@dataclass
class DashboardData:
    """Complete dashboard data payload."""

    page: PageMeta
    meta: AnalyticsMeta
    periods: dict[PeriodType, PeriodAnalytics]
    heatmap: HeatmapData
    top_content: TopContent
    platform_performance: dict[PeriodType, list[PlatformPerformanceRow]]
    tags: TagAnalysis


@dataclass
class PlatformDailyStats:
    """Platform daily statistics record."""

    repo_id: str
    stat_date: date
    platform_id: str
    publish_count: int = 0
    read_count: int = 0
    like_count: int = 0
    comment_count: int = 0
    favorite_count: int = 0
    share_count: int = 0
    follow_count: int = 0
    fans_delta: int = 0
    revenue_amount: float = 0.0


@dataclass
class ArticleSnapshot:
    """Article performance snapshot."""

    repo_id: str
    article_id: str
    article_title: str
    platform_id: str
    record_id: str | None
    snapshot_date: date
    read_count: int = 0
    like_count: int = 0
    comment_count: int = 0
    share_count: int = 0
    favorite_count: int = 0
    revenue_amount: float = 0.0


@dataclass
class TagDailyStats:
    """Tag daily statistics."""

    repo_id: str
    stat_date: date
    platform_id: str
    tag_name: str
    article_count: int = 0
    read_count: int = 0
    engagement_count: int = 0
    revenue_amount: float = 0.0
