import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { PAYLOAD_CATEGORIES, SEVERITY_LABEL } from "@/features/payload-library/constants";
import type { PayloadCategory, PayloadSeverity } from "@/features/payload-library/types";

export interface PayloadFiltersState {
  search: string;
  category: PayloadCategory | "all";
  severity: PayloadSeverity | "all";
}

interface PayloadFiltersProps {
  value: PayloadFiltersState;
  onChange: (value: PayloadFiltersState) => void;
}

export function PayloadFilters({ value, onChange }: PayloadFiltersProps) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div className="relative flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={value.search}
          onChange={(e) => onChange({ ...value, search: e.target.value })}
          placeholder="Search payloads by name, prompt, or tag…"
          className="pl-9"
          aria-label="Search payloads"
        />
      </div>

      <Select
        value={value.category}
        onChange={(e) =>
          onChange({ ...value, category: e.target.value as PayloadCategory | "all" })
        }
        aria-label="Filter by category"
        className="sm:w-56"
      >
        <option value="all">All Categories</option>
        {PAYLOAD_CATEGORIES.map((category) => (
          <option key={category} value={category}>
            {category}
          </option>
        ))}
      </Select>

      <Select
        value={value.severity}
        onChange={(e) =>
          onChange({ ...value, severity: e.target.value as PayloadSeverity | "all" })
        }
        aria-label="Filter by severity"
        className="sm:w-40"
      >
        <option value="all">All Severities</option>
        {(["Low","Medium","High","Critical"] as PayloadSeverity[]).map((severity) => (
          <option key={severity} value={severity}>
            {SEVERITY_LABEL[severity]}
          </option>
        ))}
      </Select>
    </div>
  );
}