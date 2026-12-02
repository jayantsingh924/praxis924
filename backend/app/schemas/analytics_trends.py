# Praxis924 — admin-analytics-recharts (P1.1) schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Backs `GET /admin/analytics/trends` — the four range-controlled headline trend series, kept
separate from `AnalyticsOverview` so the range selector refetches only these, not the whole
dashboard's headline computation. See analytics_metrics_service.py's `*_by_day` functions."""
from typing import List

from pydantic import BaseModel


class DayCount(BaseModel):
    date: str
    count: int


class TrendsResponse(BaseModel):
    days: int
    active_learners_by_day: List[DayCount]
    completions_by_day: List[DayCount]
    attempts_by_day: List[DayCount]
    signups_by_day: List[DayCount]
