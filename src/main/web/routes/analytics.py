from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from flask import Flask, request
from werkzeug.exceptions import BadRequest

from src.main.analytics import AnalyticsService, PeriodType, RankingMetricType
from src.main.web.routes.utils import api_success, api_error, get_services


def register_analytics_routes(app: Flask) -> None:
    """Register analytics API routes.

    Args:
        app: Flask application instance
    """

    @app.get("/api/analytics/dashboard")
    def api_analytics_dashboard():
        """Get complete analytics dashboard data.

        Returns data structure matching analytics V1 contract.

        Query Parameters:
            period: Optional period filter ("day", "week", "month", "year", "all")

        Returns:
            Dashboard data with page metadata, periods, rankings, and heatmap
        """
        try:
            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_dashboard_data()

            if result.get("ok"):
                dashboard = result.get("result")
                # Transform to contract format
                return api_success(_transform_dashboard_to_contract(dashboard))
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "dashboard_error"))

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get dashboard data: {str(e)}", code="dashboard_error")

    @app.get("/api/mock/data-analysis")
    @app.get("/api/analytics/page-data")
    def api_mock_data_analysis():
        """Analytics page contract endpoint.

        The legacy /api/mock/data-analysis route is kept for compatibility,
        but the frontend should call /api/analytics/page-data.

        Returns:
            Full analytics page data matching V1 contract
        """
        try:
            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_dashboard_data()

            if result.get("ok"):
                dashboard = result.get("result")
                data = _transform_dashboard_to_contract(dashboard)
                if request.path == "/api/analytics/page-data":
                    return api_success(data)
                return _build_contract_response(data)
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "analytics_error"))

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get analytics data: {str(e)}", code="analytics_error")

    @app.get("/api/analytics/period/<period>")
    def api_analytics_period(period: str):
        """Get analytics data for a specific period.

        Args:
            period: Period type ("day", "week", "month", "year", "all")

        Returns:
            Period analytics with summary cards and trend data
        """
        try:
            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_period_analytics(period)

            if result.get("ok"):
                analytics = result.get("result")
                return api_success(_transform_period_analytics(analytics))
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "period_error"))

        except ValueError:
            raise BadRequest(f"Invalid period: {period}")
        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get period analytics: {str(e)}", code="period_error")

    @app.get("/api/analytics/platform-performance")
    def api_platform_performance():
        """Get platform performance comparison data.

        Query Parameters:
            period: Period type ("day", "week", "month", "year", "all"), default "week"

        Returns:
            Platform performance rows with metrics and trends
        """
        try:
            from flask import request

            period = request.args.get("period", "week")

            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_platform_performance(period)

            if result.get("ok"):
                return api_success({
                    "period": period,
                    "platforms": [
                        {
                            "platform": row.platform,
                            "publishCount": row.publish_count,
                            "readCount": row.read_count,
                            "engagementRate": row.engagement_rate,
                            "fanGrowth": row.fan_growth,
                            "trend": {
                                "direction": row.trend_direction,
                                "value": row.trend_value,
                            },
                        }
                        for row in result.get("result", [])
                    ],
                })
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "performance_error"))

        except ValueError:
            raise BadRequest(f"Invalid period: {period}")
        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get platform performance: {str(e)}", code="performance_error")

    @app.get("/api/analytics/top-content")
    def api_top_content():
        """Get top content rankings.

        Query Parameters:
            metric: Ranking metric ("read", "like", "share"), default "read"

        Returns:
            Top content rankings by metric
        """
        try:
            from flask import request

            metric = request.args.get("metric", "read")

            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_top_content(metric)

            if result.get("ok"):
                top_content = result.get("result")
                return api_success({
                    "defaultMetric": top_content.default_metric.value,
                    "itemsByMetric": {
                        metric_key.value: [
                            {
                                "title": item.title,
                                "platform": item.platform,
                                "primaryStat": {
                                    "label": item.primary_stat.label,
                                    "value": item.primary_stat.value,
                                    "icon": item.primary_stat.icon,
                                },
                                "secondaryStat": {
                                    "label": item.secondary_stat.label,
                                    "value": item.secondary_stat.value,
                                    "icon": item.secondary_stat.icon,
                                },
                                "progress": item.progress,
                            }
                            for item in items
                        ]
                        for metric_key, items in top_content.items_by_metric.items()
                    },
                })
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "top_content_error"))

        except ValueError:
            raise BadRequest(f"Invalid metric: {metric}")
        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get top content: {str(e)}", code="top_content_error")

    @app.get("/api/analytics/tags")
    def api_tags():
        """Get tag analysis data.

        Returns:
            Tag cloud and performance analysis
        """
        try:
            from flask import request

            top_n = int(request.args.get("top_n", 30))

            services = get_services()
            analytics_service = services.analytics

            # Get dashboard data which includes tags
            result = analytics_service.get_dashboard_data()

            if result.get("ok"):
                dashboard = result.get("result")
                tags = dashboard.tags
                return api_success({
                    "cloud": [{"label": item.label} for item in tags.cloud[:top_n]],
                    "performance": [
                        {
                            "label": item.label,
                            "valueLabel": item.value_label,
                            "percentage": item.percentage,
                        }
                        for item in tags.performance
                    ],
                })
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "tags_error"))

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get tag analysis: {str(e)}", code="tags_error")

    @app.get("/api/analytics/heatmap")
    def api_heatmap():
        """Get publishing activity heatmap data.

        Returns:
            Heatmap data with months and day-of-week patterns
        """
        try:
            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_dashboard_data()

            if result.get("ok"):
                dashboard = result.get("result")
                heatmap = dashboard.heatmap
                return api_success({
                    "subtitle": heatmap.subtitle,
                    "months": heatmap.months,
                    "rows": [
                        {
                            "label": row.label,
                            "values": row.values,
                        }
                        for row in heatmap.rows
                    ],
                })
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "heatmap_error"))

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get heatmap data: {str(e)}", code="heatmap_error")

    @app.get("/api/overview")
    def api_overview():
        """Get overview page summary cards.

        Returns:
            Overview data with summary cards for main dashboard
        """
        try:
            services = get_services()
            analytics_service = services.analytics

            result = analytics_service.get_overview_cards()

            if result.get("ok"):
                return api_success(result.get("result"))
            else:
                error = result.get("error", {})
                return api_error(result.get("message", "Unknown error"), code=error.get("code", "overview_error"))

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get overview cards: {str(e)}", code="overview_error")


# =============================================================================
# Contract Transformation Helpers
# =============================================================================

def _transform_dashboard_to_contract(dashboard) -> dict:
    """Transform DashboardData to contract format.

    Args:
        dashboard: DashboardData object or serialized dict

    Returns:
        Contract format dict
    """
    # Handle both dataclass objects and serialized dicts
    if isinstance(dashboard, dict):
        # Already serialized, use as-is with structure adjustments
        page = dashboard.get("page", {})
        meta = dashboard.get("meta", {})
        periods = dashboard.get("periods", {})
        heatmap = dashboard.get("heatmap", {})
        top_content = dashboard.get("top_content", {})
        tags = dashboard.get("tags", {})
    else:
        # Dataclass object
        page = dashboard.page
        meta = dashboard.meta
        periods = dashboard.periods
        heatmap = dashboard.heatmap
        top_content = dashboard.top_content
        tags = dashboard.tags

    return {
        "page": _transform_page(page),
        "config": _build_config_meta(meta),
        "dashboard": {
            "periods": _transform_periods(periods, dashboard.get("platform_performance") if isinstance(dashboard, dict) else {}),
            "heatmap": _transform_heatmap(heatmap),
            "topContent": _transform_top_content(top_content),
            "tags": _transform_tags(tags),
        },
        "meta": {
            "frozenAt": "P4-L3",
            "schemaVersion": "1.0.0",
        },
    }


def _transform_page(page) -> dict:
    """Transform page metadata."""
    if isinstance(page, dict):
        return {
            "title": page.get("title", "数据分析"),
            "subtitle": page.get("subtitle", ""),
            "updatedAt": page.get("updated_at", ""),
        }
    return {
        "title": page.title,
        "subtitle": page.subtitle,
        "updatedAt": page.updated_at,
    }


def _build_config_meta(meta) -> dict:
    """Build config metadata from AnalyticsMeta."""
    if isinstance(meta, dict):
        # Transform enum keys in platforms and metrics if present
        platforms = meta.get("platforms", {})
        metrics = meta.get("metrics", {})
        ranking_metrics = meta.get("ranking_metrics", meta.get("rankingMetrics", {}))
        periods = meta.get("periods", {})

        return {
            "defaultPeriod": meta.get("default_period", meta.get("defaultPeriod", "day")),
            "defaultMetric": meta.get("default_metric", meta.get("defaultMetric", "read")),
            "periods": periods,
            "metrics": metrics,
            "rankingMetrics": ranking_metrics,
            "platforms": platforms,
        }
    return {
        "defaultPeriod": meta.default_period.value if hasattr(meta.default_period, "value") else meta.default_period,
        "defaultMetric": meta.default_metric.value if hasattr(meta.default_metric, "value") else meta.default_metric,
        "periods": meta.periods,
        "metrics": meta.metrics,
        "rankingMetrics": meta.ranking_metrics,
        "platforms": meta.platforms,
    }


def _transform_periods(periods, platform_performance) -> dict:
    """Transform periods data to contract format."""
    result = {}
    for period_key, period_analytics in periods.items():
        # Handle both enum keys and string keys
        key_value = period_key.value if hasattr(period_key, "value") else str(period_key)

        # Handle string enum representations like "PeriodType.TODAY" or just "TODAY"
        if isinstance(key_value, str):
            if "." in key_value:
                # Extract value from "PeriodType.DAY" -> "DAY" then map to "day"
                enum_name = key_value.split(".")[-1]
                # Map enum names to their string values
                enum_to_value = {
                    "TODAY": "day",
                    "TODAY": "day",
                    "WEEK": "week",
                    "MONTH": "month",
                    "YEAR": "year",
                    "ALL": "all",
                }
                key_value = enum_to_value.get(enum_name, key_value.lower())
            elif key_value in ("TODAY", "WEEK", "MONTH", "YEAR", "ALL"):
                key_value = key_value.lower()
            elif key_value in ("PeriodType.TODAY", "PeriodType.WEEK", "PeriodType.MONTH", "PeriodType.YEAR", "PeriodType.ALL"):
                key_value = key_value.split(".")[-1].lower()

        if isinstance(period_analytics, dict):
            raw_summary_cards = period_analytics.get("summary_cards", period_analytics.get("summaryCards", []))
            trend = period_analytics.get("trend", {})
            # Transform snake_case field names to nested trend structure
            summary_cards = [
                {
                    "id": card.get("key", card.get("id", "")),
                    "label": card.get("label", ""),
                    "value": card.get("value", ""),
                    "trend": {
                        "direction": card.get("trend_direction", card.get("trend", {}).get("direction", "neutral")),
                        "value": card.get("trend_value", card.get("trend", {}).get("value", "0%")),
                    },
                    "detail": card.get("detail", ""),
                }
                for card in raw_summary_cards
            ]
        else:
            summary_cards = [
                {
                    "id": card.key,
                    "label": card.label,
                    "value": card.value,
                    "trend": {
                        "direction": card.trend_direction,
                        "value": card.trend_value,
                    },
                    "detail": card.detail,
                }
                for card in period_analytics.summary_cards
            ]
            trend = {
                "subtitle": period_analytics.trend.subtitle,
                "labels": period_analytics.trend.labels,
                "series": period_analytics.trend.series,
            }

        result[key_value] = {
            "summaryCards": summary_cards,
            "trend": trend,
            "platformPerformance": [],  # Will be filled from platform_performance if available
        }
    return result


def _transform_period_analytics(analytics) -> dict:
    """Transform PeriodAnalytics to dict format."""
    if isinstance(analytics, dict):
        period = analytics.get("period", analytics.get("period_value", ""))
        summary_cards = analytics.get("summary_cards", analytics.get("summaryCards", []))
        trend = analytics.get("trend", {})
        return {
            "period": period.value if hasattr(period, "value") else period,
            "summaryCards": summary_cards,
            "trend": trend,
        }
    return {
        "period": analytics.period.value if hasattr(analytics.period, "value") else analytics.period,
        "summaryCards": [
            {
                "id": card.key,
                "label": card.label,
                "value": card.value,
                "trend": {
                    "direction": card.trend_direction,
                    "value": card.trend_value,
                },
                "detail": card.detail,
            }
            for card in analytics.summary_cards
        ],
        "trend": {
            "subtitle": analytics.trend.subtitle,
            "labels": analytics.trend.labels,
            "series": analytics.trend.series,
        },
    }


def _transform_heatmap(heatmap) -> dict:
    """Transform HeatmapData to contract format."""
    if isinstance(heatmap, dict):
        return {
            "subtitle": heatmap.get("subtitle", ""),
            "months": heatmap.get("months", []),
            "rows": [
                {
                    "label": row.get("label", ""),
                    "values": row.get("values", []),
                }
                for row in heatmap.get("rows", [])
            ],
        }
    return {
        "subtitle": heatmap.subtitle,
        "months": heatmap.months,
        "rows": [
            {
                "label": row.label,
                "values": row.values,
            }
            for row in heatmap.rows
        ],
    }


def _transform_top_content(top_content) -> dict:
    """Transform TopContent to contract format."""
    if isinstance(top_content, dict):
        default_metric = top_content.get("default_metric", top_content.get("defaultMetric", "read"))
        raw_items = top_content.get("items_by_metric", top_content.get("itemsByMetric", {}))

        # Transform enum keys to simple string keys
        items_by_metric = {}
        for key, items in raw_items.items():
            # Handle enum string keys like "RankingMetricType.READ" or enum values
            if isinstance(key, str):
                if "." in key:
                    # Extract value from "RankingMetricType.READ" -> "READ" -> "read"
                    enum_name = key.split(".")[-1]
                    simple_key = enum_name.lower()
                elif key in ("LIKE", "READ", "SHARE"):
                    simple_key = key.lower()
                elif key in ("RankingMetricType.LIKE", "RankingMetricType.READ", "RankingMetricType.SHARE"):
                    simple_key = key.split(".")[-1].lower()
                else:
                    simple_key = key
            else:
                simple_key = key.value if hasattr(key, "value") else str(key)

            # Transform each item's stats if needed
            transformed_items = []
            for item in items:
                if isinstance(item, dict):
                    transformed_items.append({
                        "title": item.get("title", ""),
                        "platform": item.get("platform", ""),
                        "primaryStat": {
                            "label": item.get("primary_stat", item.get("primaryStat", {})).get("label", ""),
                            "value": item.get("primary_stat", item.get("primaryStat", {})).get("value", ""),
                            "icon": item.get("primary_stat", item.get("primaryStat", {})).get("icon", "eye"),
                        },
                        "secondaryStat": {
                            "label": item.get("secondary_stat", item.get("secondaryStat", {})).get("label", ""),
                            "value": item.get("secondary_stat", item.get("secondaryStat", {})).get("value", ""),
                            "icon": item.get("secondary_stat", item.get("secondaryStat", {})).get("icon", "eye"),
                        },
                        "progress": item.get("progress", 0),
                    })
                else:
                    # Assume it's already in correct format
                    transformed_items.append(item)

            items_by_metric[simple_key] = transformed_items

        # Transform default_metric if it's an enum string
        if isinstance(default_metric, str):
            if "." in default_metric:
                default_metric = default_metric.split(".")[-1].lower()
            elif default_metric in ("LIKE", "READ", "SHARE"):
                default_metric = default_metric.lower()
            elif default_metric.startswith("RankingMetricType."):
                default_metric = default_metric.split(".")[-1].lower()

        return {
            "defaultMetric": default_metric,
            "itemsByMetric": items_by_metric,
        }

    return {
        "defaultMetric": top_content.default_metric.value if hasattr(top_content.default_metric, "value") else top_content.default_metric,
        "itemsByMetric": {
            metric_key.value if hasattr(metric_key, "value") else metric_key: [
                {
                    "title": item.title,
                    "platform": item.platform,
                    "primaryStat": {
                        "icon": item.primary_stat.icon,
                        "value": item.primary_stat.value,
                    },
                    "secondaryStat": {
                        "icon": item.secondary_stat.icon,
                        "value": item.secondary_stat.value,
                    },
                    "progress": item.progress,
                }
                for item in items
            ]
            for metric_key, items in top_content.items_by_metric.items()
        },
    }


def _transform_tags(tags) -> dict:
    """Transform TagAnalysis to contract format."""
    if isinstance(tags, dict):
        return {
            "cloud": [{"label": item.get("label", "")} for item in tags.get("cloud", [])],
            "performance": [
                {
                    "label": item.get("label", ""),
                    "valueLabel": item.get("value_label", item.get("valueLabel", "")),
                    "percentage": item.get("percentage", 0),
                }
                for item in tags.get("performance", [])
            ],
        }
    return {
        "cloud": [{"label": item.label} for item in tags.cloud],
        "performance": [
            {
                "label": item.label,
                "valueLabel": item.value_label,
                "percentage": item.percentage,
            }
            for item in tags.performance
        ],
    }


def _build_contract_response(data: dict) -> tuple:
    """Build full contract response for /api/mock/data-analysis endpoint.

    Note: Returns data directly (not wrapped in api_success) to match
    frontend expectations for mock endpoints. Frontend expects:
        state.data = await response.json()
        state.data.meta, state.data.dashboard, etc.
    """
    from flask import jsonify

    return jsonify(data), 200
