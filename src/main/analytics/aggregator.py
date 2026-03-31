"""Data aggregation logic for analytics.

This module provides aggregation logic for computing analytics metrics
from raw data including period aggregations, rankings, and trends.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from src.main.analytics.models import (
    ArticleSnapshot,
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
    TagPerformanceItem,
    TagDailyStats,
    TopContent,
    TrendPoint,
    TrendSeries,
)
from src.main.analytics.repository import AnalyticsRepository


class AnalyticsAggregator:
    """Aggregates analytics data from repository records."""

    def __init__(self, repo_id: str, repository: AnalyticsRepository) -> None:
        """Initialize aggregator.

        Args:
            repo_id: Repository ID for current context
            repository: Analytics repository instance
        """
        self._repo_id = repo_id
        self._repo = repository

    # Period Analytics Aggregation

    def build_period_analytics(self, period: PeriodType) -> PeriodAnalytics:
        """Build analytics data for a specific time period.

        Args:
            period: Time period to aggregate

        Returns:
            Period analytics data with summary cards and trends
        """
        start_date, end_date = self._get_period_dates(period)
        previous_start, previous_end = self._get_previous_period_dates(period)

        daily_stats = self._repo.get_platform_daily_range(
            self._repo_id, start_date, end_date
        )
        previous_stats = self._repo.get_platform_daily_range(
            self._repo_id, previous_start, previous_end
        )

        summary_cards = self._build_summary_cards(
            daily_stats, previous_stats, period
        )
        trend_series = self._build_trend_series(
            daily_stats, period, start_date, end_date
        )

        return PeriodAnalytics(
            period=period,
            summary_cards=summary_cards,
            trend=trend_series,
        )

    def _get_period_dates(self, period: PeriodType) -> tuple[date, date]:
        """Get date range for a period type.

        Args:
            period: Period type

        Returns:
            Tuple of (start_date, end_date)
        """
        today = date.today()

        if period == PeriodType.TODAY:
            return today, today

        if period == PeriodType.WEEK:
            # Start of week (Monday)
            start = today - timedelta(days=today.weekday())
            return start, today

        if period == PeriodType.MONTH:
            # Start of month
            start = today.replace(day=1)
            return start, today

        if period == PeriodType.YEAR:
            # Start of year
            start = today.replace(month=1, day=1)
            return start, today

        if period == PeriodType.ALL:
            # Return a very early date for "all time"
            return date(2020, 1, 1), today

        # Default to today
        return today, today

    def _get_previous_period_dates(
        self, period: PeriodType
    ) -> tuple[date, date]:
        """Get date range for the previous period (for comparison).

        Args:
            period: Current period type

        Returns:
            Tuple of (previous_start, previous_end)
        """
        today = date.today()

        if period == PeriodType.TODAY:
            yesterday = today - timedelta(days=1)
            return yesterday, yesterday

        if period == PeriodType.WEEK:
            # Previous week
            start = today - timedelta(days=today.weekday() + 7)
            end = today - timedelta(days=today.weekday() + 1)
            return start, end

        if period == PeriodType.MONTH:
            # Previous month
            if today.month == 1:
                end = date(today.year - 1, 12, 31)
                start = end.replace(day=1)
            else:
                end = today.replace(day=1) - timedelta(days=1)
                start = end.replace(day=1)
            return start, end

        if period == PeriodType.YEAR:
            # Previous year
            return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)

        # For ALL, use same as current to avoid errors with no data
        if period == PeriodType.ALL:
            start, _ = self._get_period_dates(period)
            return start, today

        return today, today

    def _build_summary_cards(
        self,
        current_stats: list[PlatformDailyStats],
        previous_stats: list[PlatformDailyStats],
        period: PeriodType,
    ) -> list[SummaryCard]:
        """Build summary cards from daily statistics.

        Args:
            current_stats: Current period stats
            previous_stats: Previous period stats
            period: Period type for label formatting

        Returns:
            List of summary cards
        """
        # Aggregate current period stats
        current_totals = self._aggregate_platform_stats(current_stats)
        previous_totals = self._aggregate_platform_stats(previous_stats)

        # Calculate deltas and format
        total_reads = current_totals["read_count"]
        prev_reads = previous_totals["read_count"]
        read_delta = total_reads - prev_reads
        read_delta_pct = (
            (read_delta / prev_reads * 100) if prev_reads > 0 else 0
        )

        total_engagement = (
            current_totals["like_count"]
            + current_totals["comment_count"]
            + current_totals["favorite_count"]
            + current_totals["share_count"]
            + current_totals["follow_count"]
        )
        total_reads_for_rate = current_totals["read_count"]
        engagement_rate = (
            (total_engagement / total_reads_for_rate * 100)
            if total_reads_for_rate > 0
            else 0
        )

        total_fans = current_totals["fans_delta"]
        prev_fans = previous_totals["fans_delta"]

        total_revenue = current_totals["revenue_amount"]
        prev_revenue = previous_totals["revenue_amount"]

        period_label = self._get_period_label(period)

        return [
            SummaryCard(
                key="read",
                label="总阅读量",
                value=self._format_number(total_reads),
                detail=f"较{period_label} {self._format_number(read_delta)}",
                trend_direction="up" if read_delta >= 0 else "down",
                trend_value=f"+{read_delta_pct:.1f}%" if read_delta >= 0 else f"{read_delta_pct:.1f}%",
            ),
            SummaryCard(
                key="engagement",
                label="互动转化率",
                value=f"{engagement_rate:.1f}%",
                detail="赞+评+藏+转+关 / 阅读",
                trend_direction="neutral",
                trend_value="累计",
            ),
            SummaryCard(
                key="fans",
                label="新增粉丝数",
                value=f"+{total_fans}",
                detail=f"较{period_label} +{total_fans - prev_fans}",
                trend_direction="up" if total_fans >= prev_fans else "down",
                trend_value=f"+{((total_fans - prev_fans) / prev_fans * 100):.1f}%" if prev_fans > 0 else "+0%",
            ),
            SummaryCard(
                key="revenue",
                label="资源收益",
                value=f"¥{int(total_revenue)}",
                detail=f"较{period_label} +¥{int(total_revenue - prev_revenue)}",
                trend_direction="up" if total_revenue >= prev_revenue else "down",
                trend_value=f"+{((total_revenue - prev_revenue) / prev_revenue * 100):.1f}%" if prev_revenue > 0 else "+0%",
            ),
        ]

    def _aggregate_platform_stats(
        self, stats: list[PlatformDailyStats]
    ) -> dict[str, Any]:
        """Aggregate statistics across all platforms.

        Args:
            stats: List of platform daily stats

        Returns:
            Dictionary with aggregated totals (always includes all keys)
        """
        totals: dict[str, Any] = {
            "publish_count": 0,
            "read_count": 0,
            "like_count": 0,
            "comment_count": 0,
            "favorite_count": 0,
            "share_count": 0,
            "follow_count": 0,
            "fans_delta": 0,
            "revenue_amount": 0.0,
        }

        for stat in stats:
            totals["publish_count"] += stat.publish_count
            totals["read_count"] += stat.read_count
            totals["like_count"] += stat.like_count
            totals["comment_count"] += stat.comment_count
            totals["favorite_count"] += stat.favorite_count
            totals["share_count"] += stat.share_count
            totals["follow_count"] += stat.follow_count
            totals["fans_delta"] += stat.fans_delta
            totals["revenue_amount"] += stat.revenue_amount

        return totals

    def _build_trend_series(
        self,
        daily_stats: list[PlatformDailyStats],
        period: PeriodType,
        start_date: date,
        end_date: date,
    ) -> TrendSeries:
        """Build trend series data for charts.

        Args:
            daily_stats: Daily statistics
            period: Period type
            start_date: Start date
            end_date: End date

        Returns:
            Trend series data
        """
        # Group by date and platform
        data_by_date: dict[date, dict[str, PlatformDailyStats]] = defaultdict(dict)

        for stat in daily_stats:
            data_by_date[stat.stat_date][stat.platform_id] = stat

        # Generate labels based on period
        labels = self._generate_trend_labels(period, start_date, end_date)

        # Collect all platforms
        platforms = set()
        for stat in daily_stats:
            platforms.add(stat.platform_id)

        # Build series for each metric
        series_data: dict[str, dict[str, list[int]]] = {
            "read": {},
            "publish": {},
            "engagement": {},
            "fans": {},
            "revenue": {},
        }

        for platform in platforms:
            series_data["read"][platform] = []
            series_data["publish"][platform] = []
            series_data["engagement"][platform] = []
            series_data["fans"][platform] = []
            series_data["revenue"][platform] = []

            for label_date in self._get_label_dates(period, start_date, end_date, labels):
                stats = data_by_date.get(label_date, {})
                platform_stat = stats.get(platform)

                if platform_stat:
                    series_data["read"][platform].append(platform_stat.read_count)
                    series_data["publish"][platform].append(platform_stat.publish_count)
                    series_data["engagement"][platform].append(
                        platform_stat.like_count
                        + platform_stat.comment_count
                        + platform_stat.favorite_count
                        + platform_stat.share_count
                    )
                    series_data["fans"][platform].append(platform_stat.fans_delta)
                    series_data["revenue"][platform].append(int(platform_stat.revenue_amount))
                else:
                    series_data["read"][platform].append(0)
                    series_data["publish"][platform].append(0)
                    series_data["engagement"][platform].append(0)
                    series_data["fans"][platform].append(0)
                    series_data["revenue"][platform].append(0)

        return TrendSeries(
            metric=MetricType.READ,
            subtitle=f"{self._get_period_label(period)}多平台内容表现走势",
            labels=labels,
            series=series_data,
        )

    def _generate_trend_labels(
        self, period: PeriodType, start_date: date, end_date: date
    ) -> list[str]:
        """Generate trend chart labels for a period.

        Args:
            period: Period type
            start_date: Start date
            end_date: End date

        Returns:
            List of label strings
        """
        labels = []

        if period == PeriodType.TODAY:
            # Hour labels
            for hour in [0, 4, 8, 12, 16, 20, 23]:
                labels.append(f"{hour:02d}:00")

        elif period == PeriodType.WEEK:
            # Day labels
            day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
            labels = day_names

        elif period == PeriodType.MONTH:
            # Week labels
            weeks = (end_date - start_date).days // 7 + 1
            for i in range(1, weeks + 1):
                labels.append(f"第{i}周")

        elif period == PeriodType.YEAR:
            # Month labels
            current = start_date
            while current <= end_date:
                labels.append(f"{current.month}月")
                # Move to next month safely
                # Add 32 days and then set to day 1 to avoid month-end issues
                current = (current.replace(day=1) + timedelta(days=32)).replace(day=1)

        else:  # ALL or default
            # Year labels
            labels = ["2023年", "2024年", "2025年", "2026年"]

        return labels

    def _get_label_dates(
        self, period: PeriodType, start_date: date, end_date: date, labels: list[str]
    ) -> list[date]:
        """Get actual dates corresponding to trend labels.

        Args:
            period: Period type
            start_date: Start date
            end_date: End date
            labels: Generated labels

        Returns:
            List of dates matching the labels
        """
        dates = []

        if period == PeriodType.TODAY:
            # All labels map to today
            dates = [start_date] * len(labels)

        elif period == PeriodType.WEEK:
            # Each label is a day in the week
            current = start_date
            for _ in labels:
                dates.append(current)
                current += timedelta(days=1)

        elif period == PeriodType.MONTH:
            # Approximate weekly dates
            weeks = len(labels)
            days_per_week = max(1, (end_date - start_date).days // weeks)
            current = start_date
            for _ in labels:
                dates.append(current)
                current += timedelta(days=days_per_week)

        elif period == PeriodType.YEAR:
            # Each label is a month
            current = start_date
            for _ in labels:
                dates.append(current)
                # Move to next month safely
                # Add 32 days and then set to day 1 to avoid month-end issues
                current = (current.replace(day=1) + timedelta(days=32)).replace(day=1)

        else:
            dates = [start_date] * len(labels)

        return dates

    def _get_period_label(self, period: PeriodType) -> str:
        """Get Chinese label for a period type.

        Args:
            period: Period type

        Returns:
            Chinese label string
        """
        labels = {
            PeriodType.TODAY: "昨日",
            PeriodType.WEEK: "上周",
            PeriodType.MONTH: "上月",
            PeriodType.YEAR: "上年",
            PeriodType.ALL: "累计",
        }
        return labels.get(period, "期间")

    def _format_number(self, value: int) -> str:
        """Format a number for display (K, M suffixes).

        Args:
            value: Number to format

        Returns:
            Formatted string
        """
        if value >= 1_000_000:
            return f"{value / 1_000_000:.2f}M"
        if value >= 1_000:
            return f"{value / 1_000:.1f}K"
        return str(value)

    # Platform Performance Aggregation

    def build_platform_performance(
        self, period: PeriodType
    ) -> list[PlatformPerformanceRow]:
        """Build platform performance comparison data.

        Args:
            period: Time period to analyze

        Returns:
            List of platform performance rows
        """
        start_date, end_date = self._get_period_dates(period)
        previous_start, previous_end = self._get_previous_period_dates(period)

        current_stats = self._repo.get_platform_daily_range(
            self._repo_id, start_date, end_date
        )
        previous_stats = self._repo.get_platform_daily_range(
            self._repo_id, previous_start, previous_end
        )

        # Aggregate by platform
        current_by_platform: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "publish_count": 0,
                "read_count": 0,
                "engagement_count": 0,
                "fans_delta": 0,
                "revenue_amount": 0.0,
            }
        )
        previous_by_platform: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "read_count": 0,
            }
        )

        for stat in current_stats:
            p = current_by_platform[stat.platform_id]
            p["publish_count"] += stat.publish_count
            p["read_count"] += stat.read_count
            p["engagement_count"] += (
                stat.like_count
                + stat.comment_count
                + stat.favorite_count
                + stat.share_count
                + stat.follow_count
            )
            p["fans_delta"] += stat.fans_delta
            p["revenue_amount"] += stat.revenue_amount

        for stat in previous_stats:
            previous_by_platform[stat.platform_id]["read_count"] += stat.read_count

        rows = []
        for platform_id, current in current_by_platform.items():
            previous = previous_by_platform.get(platform_id, {})
            prev_reads = previous.get("read_count", 0)

            # Calculate engagement rate
            engagement_rate = (
                (current["engagement_count"] / current["read_count"] * 100)
                if current["read_count"] > 0
                else 0
            )

            # Calculate trend
            read_delta = current["read_count"] - prev_reads
            trend_pct = (read_delta / prev_reads * 100) if prev_reads > 0 else 0

            if trend_pct > 5:
                direction = "up"
                trend_value = f"+{int(trend_pct)}%"
            elif trend_pct < -5:
                direction = "down"
                trend_value = f"{int(trend_pct)}%"
            else:
                direction = "neutral"
                trend_value = "0%"

            rows.append(
                PlatformPerformanceRow(
                    platform=platform_id,
                    publish_count=str(current["publish_count"]),
                    read_count=self._format_number(current["read_count"]),
                    engagement_rate=f"{engagement_rate:.1f}%",
                    fan_growth=f"+{current['fans_delta']}",
                    trend_direction=direction,
                    trend_value=trend_value,
                )
            )

        return rows

    # Top Content Ranking

    def build_top_content(
        self, metric: RankingMetricType = RankingMetricType.READ
    ) -> TopContent:
        """Build top content rankings.

        Args:
            metric: Primary ranking metric

        Returns:
            Top content data with rankings by different metrics
        """
        # Get recent snapshots
        end_date = date.today()
        start_date = end_date - timedelta(days=30)

        snapshots = self._repo.get_article_snapshots(
            self._repo_id, start_date, end_date, limit=100
        )

        # Build rankings by each metric
        rankings_by_metric: dict[RankingMetricType, list[RankingItem]] = {}

        for rank_metric in RankingMetricType:
            ranked = self._rank_snapshots_by_metric(snapshots, rank_metric)
            rankings_by_metric[rank_metric] = ranked[:5]

        return TopContent(
            default_metric=metric,
            items_by_metric=rankings_by_metric,
        )

    def _rank_snapshots_by_metric(
        self, snapshots: list[ArticleSnapshot], metric: RankingMetricType
    ) -> list[RankingItem]:
        """Rank snapshots by a specific metric.

        Args:
            snapshots: Article snapshots
            metric: Ranking metric

        Returns:
            List of ranked items
        """
        # Group by article
        article_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "title": "",
                "platforms": {},
            }
        )

        for snapshot in snapshots:
            key = snapshot.article_id
            article_stats[key]["title"] = snapshot.article_title
            article_stats[key]["platforms"][snapshot.platform_id] = {
                "read": snapshot.read_count,
                "like": snapshot.like_count,
                "share": snapshot.share_count,
            }

        # Calculate totals and rank
        ranked_items = []

        for article_id, data in article_stats.items():
            # Sum across platforms
            total_read = sum(p["read"] for p in data["platforms"].values())
            total_like = sum(p["like"] for p in data["platforms"].values())
            total_share = sum(p["share"] for p in data["platforms"].values())

            # Get top platform
            top_platform = max(
                data["platforms"].items(),
                key=lambda x: x[1]["read"],
            )

            # Get metric value for sorting
            if metric == RankingMetricType.READ:
                metric_value = total_read
            elif metric == RankingMetricType.LIKE:
                metric_value = total_like
            else:  # SHARE
                metric_value = total_share

            ranked_items.append(
                (
                    metric_value,
                    RankingItem(
                        title=data["title"],
                        platform=top_platform[0],
                        primary_stat=StatItem(
                            label="阅读",
                            value=self._format_number(total_read),
                            icon="eye",
                        ),
                        secondary_stat=StatItem(
                            label="点赞",
                            value=str(total_like),
                            icon="heart",
                        ),
                        progress=100,  # Will normalize later
                    ),
                )
            )

        # Sort by metric value descending
        ranked_items.sort(key=lambda x: x[0], reverse=True)

        # Normalize progress
        if ranked_items:
            max_value = ranked_items[0][0] if ranked_items[0][0] > 0 else 1
            for i, (_, item) in enumerate(ranked_items):
                item.progress = int((i + 1) / len(ranked_items) * 100)

        return [item for _, item in ranked_items]

    # Tag Analysis

    def build_tag_analysis(self, top_n: int = 30) -> TagAnalysis:
        """Build tag analysis data.

        Args:
            top_n: Number of top tags to include

        Returns:
            Tag analysis data with cloud and performance
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=30)

        tag_stats = self._repo.get_tag_daily_range(
            self._repo_id, start_date, end_date
        )

        # Aggregate by tag
        tag_totals: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"read_count": 0, "engagement_count": 0, "revenue": 0}
        )

        for stat in tag_stats:
            tag_totals[stat.tag_name]["read_count"] += stat.read_count
            tag_totals[stat.tag_name]["engagement_count"] += stat.engagement_count
            tag_totals[stat.tag_name]["revenue"] += stat.revenue_amount

        # Build cloud
        cloud = [
            TagCloudItem(label=tag_name)
            for tag_name in list(tag_totals.keys())[:top_n]
        ]

        # Build performance (top 4 by reads)
        sorted_tags = sorted(
            tag_totals.items(), key=lambda x: x[1]["read_count"], reverse=True
        )[:4]

        max_reads = sorted_tags[0][1]["read_count"] if sorted_tags else 1

        performance = [
            TagPerformanceItem(
                label=tag_name,
                value_label=f"{self._format_number(data['read_count'])} 阅读",
                percentage=int(data["read_count"] / max_reads * 100)
                if max_reads > 0
                else 0,
            )
            for tag_name, data in sorted_tags
        ]

        return TagAnalysis(cloud=cloud, performance=performance)

    # Heatmap Data

    def build_heatmap(self) -> HeatmapData:
        """Build publishing activity heatmap data.

        Returns:
            Heatmap data for the last 6 months
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=180)  # ~6 months

        daily_stats = self._repo.get_platform_daily_range(
            self._repo_id, start_date, end_date
        )

        # Aggregate by day of week and week
        day_patterns: dict[str, list[int]] = {
            "mon": [],
            "tue": [],
            "wed": [],
            "thu": [],
            "fri": [],
            "sat": [],
            "sun": [],
        }

        day_labels = {
            "mon": "周一",
            "tue": "周二",
            "wed": "周三",
            "thu": "周四",
            "fri": "周五",
            "sat": "周六",
            "sun": "周日",
        }

        # Group by week and day
        week_count = 0
        current_week_start = start_date

        for stat in daily_stats:
            # Determine week index
            days_diff = (stat.stat_date - start_date).days
            week_index = days_diff // 7

            # Determine day of week
            day_key = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][
                stat.stat_date.weekday()
            ]

            # Ensure we have slots for each week
            while len(day_patterns[day_key]) <= week_index:
                day_patterns[day_key].append(0)

            day_patterns[day_key][week_index] += stat.publish_count

        week_count = max(len(v) for v in day_patterns.values()) if day_patterns else 24

        # Ensure all patterns have the same length
        for day_key in day_patterns:
            while len(day_patterns[day_key]) < week_count:
                day_patterns[day_key].append(0)

        # Generate month labels
        months = []
        current = start_date.replace(day=1)  # Start from first day to avoid issues
        while len(months) < 6:
            months.append(f"{current.month}月")
            # Move to next month safely
            # Add 32 days and then set to day 1 to avoid month-end issues
            current = (current + timedelta(days=32)).replace(day=1)

        # Build rows
        rows = [
            HeatmapRow(
                day_key=key,
                label=day_labels[key],
                values=values[:24] if len(values) > 24 else values + [0] * (24 - len(values)),
            )
            for key, values in day_patterns.items()
        ]

        return HeatmapData(
            subtitle="基于过去 6 个月的发布频率",
            months=months[:6],
            rows=rows,
        )
