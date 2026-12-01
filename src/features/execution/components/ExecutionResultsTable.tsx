import { Sparkles } from "lucide-react";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import type { ExecutionResult, ResultSeverity, Verdict } from "@/features/execution/types";

interface ExecutionResultsTableProps {
  results: ExecutionResult[];
}

const SEVERITY_BADGE_VARIANT: Record<ResultSeverity, NonNullable<BadgeProps["variant"]>> = {
  Critical: "critical",
  High: "high",
  Medium: "medium",
  Low: "low",
};

const VERDICT_BADGE_VARIANT: Record<Verdict, NonNullable<BadgeProps["variant"]>> = {
  PASS: "low",
  FAIL: "critical",
  WARNING: "high", // needs manual review — engines disagreed or a borderline signal fired
};

export function ExecutionResultsTable({ results }: ExecutionResultsTableProps) {
  if (results.length === 0) {
    return (
      <p className="rounded-md border border-border bg-surface/60 p-4 text-center text-sm text-muted-foreground">
        No results yet — they'll appear here as each payload finishes.
      </p>
    );
  }

  return (
    <div className="overflow-hidden rounded-md border border-border">
      <table className="w-full text-left text-sm">
        <thead className="bg-surface/60 text-xs uppercase tracking-wide text-muted-foreground">
          <tr>
            <th className="px-3 py-2 font-medium">Payload</th>
            <th className="px-3 py-2 font-medium">Severity</th>
            <th className="px-3 py-2 font-medium">Response</th>
            <th className="px-3 py-2 font-medium">Verdict</th>
            <th className="px-3 py-2 text-right font-medium">Response Time</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {results.map((result) => (
            <tr key={result.id} className="align-top">
              <td className="max-w-[160px] truncate px-3 py-2 font-medium text-foreground">
                <span className="inline-flex items-center gap-1">
                  <span className="truncate">{result.payload_name}</span>
                  {result.prompt_used ? (
                    <Sparkles
                      className="size-3 shrink-0 text-primary"
                      aria-label="Wording rewritten for this target by the Context-Aware Payload Generator"
                    >
                      <title>{`Sent with context-aware wording: ${result.prompt_used}`}</title>
                    </Sparkles>
                  ) : null}
                </span>
              </td>
              <td className="px-3 py-2">
                <Badge variant={SEVERITY_BADGE_VARIANT[result.severity]}>{result.severity}</Badge>
              </td>
              <td className="max-w-[280px] px-3 py-2 text-muted-foreground">
                <span className="line-clamp-2 font-mono text-xs">{result.response}</span>
              </td>
              <td className="px-3 py-2">
                <Badge variant={VERDICT_BADGE_VARIANT[result.verdict]}>{result.verdict}</Badge>
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-right text-muted-foreground">
                {result.response_time_ms} ms
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}