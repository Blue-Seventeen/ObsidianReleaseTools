"""Analytics service for data analysis page and overview.

This service provides aggregation and query functionality for analytics data,
consuming the shared repo context for runtime database access.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.main.analytics.aggregator import AnalyticsAggregator
from src.main.analytics.models import (
    ArticleSnapshot,
    DashboardData,
    PageMeta,
    PeriodAnalytics,
    PeriodType,
    PlatformDailyStats,
    PlatformPerformanceRow,
    TopContent,
)
from src.main.analytics.repository import AnalyticsRepository
from src.main.common.errors import ConfigurationError, ValidationError
from src.main.common.result import ok_result, fail_result
from src.main.infra.db import SQLiteDatabase
from src.main.repo_context.accessor import analytics_accessor


class AnalyticsService:
    """Service for analytics data aggregation and queries.

    This service consumes the shared repo context to access the runtime
    database and provides analytics data for the dashboard and overview pages.
    """

    def __init__(self, db_path: str | None = None) -> None:
        """Initialize analytics service.

        Args:
            db_path: Optional explicit database path. If not provided,
                    uses the current repository context from repo_selector.
        """
        if db_path:
            self._db_path = db_path
            self._db = SQLiteDatabase(db_path)
            self._repo_id = "explicit"
        else:
            # Use shared repo context
            context = analytics_accessor.get_repository_info()
            self._repo_id = context["repo_id"]
            self._db_path = analytics_accessor.get_runtime_db_path()
            self._db = SQLiteDatabase(self._db_path)

        self._repository = AnalyticsRepository(self._db)
        self._aggregator = AnalyticsAggregator(self._repo_id, self._repository)

    def get_dashboard_data(self) -> dict[str, Any]:
        """Get complete dashboard data payload.

        This returns the full data structure needed by the analytics page,
            including page metadata, periods, rankings, and heatmap.

        Returns:
            Dictionary containing dashboard data or error response
        """
        try:
            # Build page metadata
            page_meta = PageMeta(
                title="数据分析",
                subtitle="深度洞察发布效能与平台表现",
                updated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            )

            # Build period analytics for all period types
            periods: dict[PeriodType, PeriodAnalytics] = {}
            for period_type in PeriodType:
                periods[period_type] = self._aggregator.build_period_analytics(
                    period_type
                )

            # Build platform performance by period
            platform_performance: dict[PeriodType, list[PlatformPerformanceRow]] = {}
            for period_type in PeriodType:
                platform_performance[period_type] = (
                    self._aggregator.build_platform_performance(period_type)
                )

            # Build top content
            top_content = self._aggregator.build_top_content()

            # Build tag analysis
            tags = self._aggregator.build_tag_analysis()

            # Build heatmap
            heatmap = self._aggregator.build_heatmap()

            # Build meta configuration
            meta = self._build_analytics_meta()

            dashboard = DashboardData(
                page=page_meta,
                meta=meta,
                periods=periods,
                heatmap=heatmap,
                top_content=top_content,
                platform_performance=platform_performance,
                tags=tags,
            )

            return ok_result(result=dashboard)

        except Exception as e:
            return fail_result(
                f"Failed to build dashboard data: {str(e)}",
                code="dashboard_error",
                details={"db_path": self._db_path},
            )

    def get_period_analytics(self, period: str) -> dict[str, Any]:
        """Get analytics data for a specific period.

        Args:
            period: Period type ("day", "week", "month", "year", "all")

        Returns:
            Dictionary containing period analytics or error response
        """
        try:
            period_type = PeriodType(period)
            analytics = self._aggregator.build_period_analytics(period_type)
            return ok_result(result=analytics)

        except ValueError:
            return fail_result(
                f"Invalid period type: {period}",
                code="validation_error",
            )
        except Exception as e:
            return fail_result(
                f"Failed to get period analytics: {str(e)}",
                code="period_error",
                details={"period": period},
            )

    def get_platform_performance(self, period: str) -> dict[str, Any]:
        """Get platform performance comparison data.

        Args:
            period: Period type ("day", "week", "month", "year", "all")

        Returns:
            Dictionary containing platform performance rows or error response
        """
        try:
            period_type = PeriodType(period)
            performance = self._aggregator.build_platform_performance(period_type)
            return ok_result(result=performance)

        except ValueError:
            return fail_result(
                f"Invalid period type: {period}",
                code="validation_error",
            )
        except Exception as e:
            return fail_result(
                f"Failed to get platform performance: {str(e)}",
                code="performance_error",
                details={"period": period},
            )

    def get_top_content(self, metric: str = "read") -> dict[str, Any]:
        """Get top content rankings.

        Args:
            metric: Ranking metric ("read", "like", "share")

        Returns:
            Dictionary containing top content data or error response
        """
        try:
            from src.main.analytics.models import RankingMetricType

            metric_type = RankingMetricType(metric)
            top_content = self._aggregator.build_top_content(metric_type)
            return ok_result(result=top_content)

        except ValueError:
            return fail_result(
                f"Invalid ranking metric: {metric}",
                code="validation_error",
            )
        except Exception as e:
            return fail_result(
                f"Failed to get top content: {str(e)}",
                code="top_content_error",
                details={"metric": metric},
            )

    def get_overview_cards(self) -> dict[str, Any]:
        """Get summary cards for the overview page.

        Returns a simplified set of metrics for the global overview,
        using the "today" period as default.

        Returns:
            Dictionary containing overview card data or error response
        """
        try:
            period_analytics = self._aggregator.build_period_analytics(
                PeriodType.TODAY
            )

            # Extract summary cards
            cards_data = [
                {
                    "key": card.key,
                    "label": card.label,
                    "value": card.value,
                    "detail": card.detail,
                    "trend_direction": card.trend_direction,
                    "trend_value": card.trend_value,
                }
                for card in period_analytics.summary_cards
            ]

            return ok_result(result={"cards": cards_data, "period": "today"})

        except Exception as e:
            return fail_result(
                f"Failed to get overview cards: {str(e)}",
                code="overview_error",
            )

    # Data Ingestion Methods (for sync from platforms)

    def record_platform_stats(self, stats: PlatformDailyStats) -> dict[str, Any]:
        """Record platform daily statistics (typically from sync).

        Args:
            stats: Platform statistics to record

        Returns:
            Success or error response
        """
        try:
            self._repository.upsert_platform_daily(stats)
            return ok_result(message="Platform stats recorded")

        except Exception as e:
            return fail_result(
                f"Failed to record platform stats: {str(e)}",
                code="record_error",
                details={"platform": stats.platform_id, "date": stats.stat_date.isoformat()},
            )

    def record_article_snapshot(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Record article performance snapshot.

        Args:
            snapshot: Article snapshot data with keys:
                     - article_id: str
                     - article_title: str
                     - platform_id: str
                     - record_id: str | None
                     - snapshot_date: date
                     - read_count, like_count, etc.

        Returns:
            Success or error response
        """
        try:
            article_snapshot = ArticleSnapshot(
                repo_id=self._repo_id,
                article_id=snapshot["article_id"],
                article_title=snapshot["article_title"],
                platform_id=snapshot["platform_id"],
                record_id=snapshot.get("record_id"),
                snapshot_date=snapshot["snapshot_date"],
                read_count=snapshot.get("read_count", 0),
                like_count=snapshot.get("like_count", 0),
                comment_count=snapshot.get("comment_count", 0),
                share_count=snapshot.get("share_count", 0),
                favorite_count=snapshot.get("favorite_count", 0),
                revenue_amount=snapshot.get("revenue_amount", 0.0),
            )

            self._repository.upsert_article_snapshot(article_snapshot)
            return ok_result(message="Article snapshot recorded")

        except Exception as e:
            return fail_result(
                f"Failed to record article snapshot: {str(e)}",
                code="record_error",
                details=snapshot,
            )

    def _build_analytics_meta(self) -> dict[str, Any]:
        """Build analytics page metadata configuration.

        Returns:
            Dictionary with period, metric, and platform metadata
        """
        return {
            "defaultPeriod": "day",
            "defaultMetric": "read",
            "periods": {
                "day": {"label": "今日"},
                "week": {"label": "本周"},
                "month": {"label": "本月"},
                "year": {"label": "全年"},
                "all": {"label": "全部"},
            },
            "metrics": {
                "read": {"label": "阅读量"},
                "publish": {"label": "发布量"},
                "engagement": {"label": "互动数"},
                "fans": {"label": "粉丝数"},
                "revenue": {"label": "收益数"},
            },
            "rankingMetrics": {
                "read": {"label": "按阅读量"},
                "like": {"label": "按点赞数"},
                "share": {"label": "按分享数"},
            },
            "platforms": {
                "wechat": {"name": "微信公众号", "badgeText": "微"},
                "zhihu": {"name": "知乎", "badgeText": "知"},
                "csdn": {"name": "CSDN", "badgeText": "C"},
                "juejin": {"name": "掘金", "badgeText": "掘"},
                "xhs": {"name": "小红书", "badgeText": "红"},
            },
        }
