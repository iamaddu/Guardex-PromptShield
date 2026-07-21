import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import type { AssessmentStatus } from "@/features/assessments/types";
import { ASSESSMENT_STATUSES } from "@/features/assessments/constants";

export const ALL_STATUSES = "all-statuses" as const;

interface AssessmentFiltersProps {
  search: string;
  onSearchChange: (value: string) => void;
  status: AssessmentStatus | typeof ALL_STATUSES;
  onStatusChange: (value: AssessmentStatus | typeof ALL_STATUSES) => void;
}

/** Search + Status filter bar for the Security Assessments page. */
export function AssessmentFilters({
  search,
  onSearchChange,
  status,
  onStatusChange,
}: AssessmentFiltersProps) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div className="relative flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search assessments by name or target…"
          className="pl-9"
          aria-label="Search assessments"
        />
      </div>

      <div className="w-full sm:w-52">
        <Select
          aria-label="Filter by status"
          value={status}
          onChange={(e) => onStatusChange(e.target.value as AssessmentStatus | typeof ALL_STATUSES)}
        >
          <option value={ALL_STATUSES}>All Statuses</option>
          {ASSESSMENT_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </Select>
      </div>
    </div>
  );
}