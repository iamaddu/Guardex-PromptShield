from __future__ import annotations

from typing import List

from pydantic import BaseModel


class AnalyticsCount(BaseModel):
    label: str
    count: int


class TargetAnalytics(BaseModel):
    target_name: str
    executions: int
    completed: int
    failed: int


class PayloadCategoryAnalytics(BaseModel):
    category: str
    usage_count: int


class AnalyticsResponse(BaseModel):
    executions_over_time: List[AnalyticsCount]
    severity_distribution: List[AnalyticsCount]
    verdict_distribution: List[AnalyticsCount]
    success_failed_executions: List[AnalyticsCount]
    target_statistics: List[TargetAnalytics]
    payload_category_usage: List[PayloadCategoryAnalytics]