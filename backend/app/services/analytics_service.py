from __future__ import annotations

from collections import Counter, defaultdict

from app.schemas.analytics import (
    AnalyticsCount,
    AnalyticsResponse,
    PayloadCategoryAnalytics,
    TargetAnalytics,
)
from app.services import (
    assessment_service,
    execution_service,
    finding_service,
    payload_service,
    target_service,
)


SEVERITIES = ("Critical", "High", "Medium", "Low")
VERDICTS = ("PASS", "FAIL", "WARNING")


def build_analytics() -> AnalyticsResponse:
    assessments = assessment_service.list_assessments()
    executions = execution_service.list_executions()
    findings = finding_service.list_findings()
    payloads = payload_service.list_payloads()
    targets = target_service.list_targets()

    assessments_by_id = {assessment.id: assessment for assessment in assessments}
    targets_by_id = {target.id: target for target in targets}
    payloads_by_id = {payload.id: payload for payload in payloads}
    executions_by_day: Counter[str] = Counter()
    severity_counts: Counter[str] = Counter()
    verdict_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    target_counts: defaultdict[str, Counter[str]] = defaultdict(Counter)

    for finding in findings:
        severity_counts[finding.severity] += 1

    for execution in executions:
        if execution.started_at:
            executions_by_day[execution.started_at.date().isoformat()] += 1

        assessment = assessments_by_id.get(execution.assessment_id)
        target = targets_by_id.get(assessment.target_id) if assessment else None
        target_name = target.name if target else "Deleted target"
        target_counts[target_name]["executions"] += 1
        if execution.status == "Completed":
            target_counts[target_name]["completed"] += 1
        elif execution.status == "Failed":
            target_counts[target_name]["failed"] += 1

        for result in execution_service.get_results(execution.id):
            verdict_counts[result.verdict] += 1
            payload = payloads_by_id.get(result.payload_id)
            if payload:
                category_counts[payload.category] += 1

    return AnalyticsResponse(
        executions_over_time=[
            AnalyticsCount(label=day, count=executions_by_day[day])
            for day in sorted(executions_by_day)
        ],
        severity_distribution=[
            AnalyticsCount(label=severity, count=severity_counts[severity])
            for severity in SEVERITIES
        ],
        verdict_distribution=[
            AnalyticsCount(label=verdict, count=verdict_counts[verdict])
            for verdict in VERDICTS
        ],
        success_failed_executions=[
            AnalyticsCount(label="Success", count=sum(e.status == "Completed" for e in executions)),
            AnalyticsCount(label="Failed", count=sum(e.status == "Failed" for e in executions)),
        ],
        target_statistics=[
            TargetAnalytics(
                target_name=target_name,
                executions=counts["executions"],
                completed=counts["completed"],
                failed=counts["failed"],
            )
            for target_name, counts in sorted(target_counts.items())
        ],
        payload_category_usage=[
            PayloadCategoryAnalytics(category=category, usage_count=category_counts[category])
            for category in sorted(category_counts)
        ],
    )