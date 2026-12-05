from __future__ import annotations

import asyncio
import time

import httpx


class ActivityChartService:
    QUICKCHART_URL = "https://quickchart.io/chart"

    CACHE_TTL = 300  # 5 minutes

    def __init__(self) -> None:
        self._cached_chart: bytes | None = None
        self._cached_at = 0.0
        self._lock = asyncio.Lock()

    async def generate_chart(self, daily_activity: list[dict[str, int | str]]) -> bytes:
        # Return cached chart if it is still valid.
        if (
            self._cached_chart is not None
            and time.monotonic() - self._cached_at < self.CACHE_TTL
        ):
            return self._cached_chart

        async with self._lock:
            # Another request may have generated the chart while we waited.
            if (
                self._cached_chart is not None
                and time.monotonic() - self._cached_at < self.CACHE_TTL
            ):
                return self._cached_chart

            return await self._generate_and_cache(daily_activity)

    async def _generate_and_cache(self, daily_activity: list[dict[str, int | str]]) -> bytes:
        # Chart configuration
        chart_config = {
            "type": "line",
            "data": {
                "labels": [item["date"][5:] for item in daily_activity],
                "datasets": [
                    {
                        "label": "Active users",
                        "data": [item["active_users"] for item in daily_activity],
                        "borderColor": "rgb(37, 99, 235)",
                        "backgroundColor": "rgb(37, 99, 235)",
                        "fill": False,
                        "tension": 0.3,
                    },
                    {
                        "label": "Started bot",
                        "data": [item["started_users"] for item in daily_activity],
                        "borderColor": "rgb(100, 116, 139)",
                        "backgroundColor": "rgb(100, 116, 139)",
                        "borderDash": [20, 5],
                        "borderWidth": 6,
                        "fill": False,
                        "tension": 0.3,
                    },
                    {
                        "label": "Used features",
                        "data": [item["feature_users"] for item in daily_activity],
                        "borderColor": "rgb(5, 150, 105)",
                        "backgroundColor": "rgba(5, 150, 105, 0.18)",
                        "fill": True,
                        "tension": 0.3,
                    },
                ],
            },
            "options": {
                "responsive": False,
                "plugins": {
                    "title": {
                        "display": True,
                        "text": "User activity - last 7 days",
                    },
                    "legend": {
                        "display": True,
                        "position": "bottom",
                    },
                },
                "scales": {
                    "x": {
                        "title": {
                            "display": True,
                            "text": "Date",
                        },
                    },
                    "y": {
                        "beginAtZero": True,
                        "title": {
                            "display": True,
                            "text": "Users",
                        },
                        "ticks": {
                            "precision": 0,
                            "padding": 10,
                        },
                    },
                },
                "layout": {
                    "padding": {
                        "top": 25,
                        "bottom": 25,
                        "left": 30,
                        "right": 40,
                    },
                },
            },
        }

        payload = {
            "width": 800,
            "height": 450,
            "format": "png",
            "version": "4",
            "chart": chart_config,
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                self.QUICKCHART_URL,
                json=payload,
            )
            response.raise_for_status()

        content_type = response.headers.get("content-type", "")

        if "image/png" not in content_type:
            raise RuntimeError(
                f"QuickChart returned unexpected content type: {content_type}"
            )

        self._cached_chart = response.content
        self._cached_at = time.monotonic()

        return self._cached_chart
