import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Search, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { PAYLOAD_CATEGORIES, PAYLOAD_SEVERITIES, PAYLOAD_STATUSES, SEVERITY_LABEL, STATUS_LABEL } from "@/features/payload-library/constants";
import type { Payload, PayloadCategory, PayloadSeverity, PayloadStatus } from "@/features/payload-library/types";

export interface PayloadFiltersState {
  /** Matches against name, tags, OWASP mapping, and source. */
  search: string;
  /** Empty array = no category filter applied (matches everything). */
  categories: PayloadCategory[];
  severities: PayloadSeverity[];
  statuses: PayloadStatus[];
  /** Which OWASP mapping values to include. Empty = no filter applied. */
  owaspMappings: string[];
  /** Empty string = no bound on that end. */
  riskScoreMin: string;
  riskScoreMax: string;
}

export const INITIAL_PAYLOAD_FILTERS: PayloadFiltersState = {
  search: "",
  categories: [],
  severities: [],
  statuses: [],
  owaspMappings: [],
  riskScoreMin: "",
  riskScoreMax: "",
};

interface PayloadFiltersProps {
  value: PayloadFiltersState;
  onChange: (value: PayloadFiltersState) => void;
  /** Full unfiltered payload list — used only to derive the set of OWASP mapping values to offer. */
  payloads: Payload[];
}

/**
 * Generic checkbox-list dropdown, styled to match `Select`/`Input`
 * (same height, border, and surface color). There's no multi-select
 * primitive in `components/ui`, so — same approach as
 * `CategoryMultiSelect` in `PayloadForm.tsx` — this is a lightweight,
 * locally-scoped variant. Unlike that one (a static pill grid always
 * visible inside a form), this needs to collapse to a single control
 * that fits in a filter bar alongside four other filters, so it's a
 * dropdown rather than an always-open grid.
 */
function MultiSelectFilter<T extends string>({
  label,
  options,
  optionLabel,
  value,
  onChange,
  className,
}: {
  label: string;
  options: T[];
  optionLabel: (option: T) => string;
  value: T[];
  onChange: (value: T[]) => void;
  className?: string;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    function handlePointerDown(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handlePointerDown);
    return () => document.removeEventListener("mousedown", handlePointerDown);
  }, [isOpen]);

  function toggle(option: T) {
    if (value.includes(option)) {
      onChange(value.filter((v) => v !== option));
    } else {
      onChange([...value, option]);
    }
  }

  const summary =
    value.length === 0
      ? `All ${label}`
      : value.length === 1
        ? optionLabel(value[0])
        : `${value.length} ${label} selected`;

  return (
    <div ref={containerRef} className={cn("relative", className)}>
      <button
        type="button"
        onClick={() => setIsOpen((open) => !open)}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        className={cn(
          "flex h-9 w-full items-center justify-between gap-2 rounded-md border border-input bg-surface px-3 text-sm shadow-sm",
          "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
          value.length > 0 ? "text-foreground" : "text-muted-foreground"
        )}
      >
        <span className="truncate">{summary}</span>
        <ChevronDown className="size-3.5 shrink-0 text-muted-foreground" />
      </button>

      {isOpen ? (
        <div
          role="listbox"
          aria-label={label}
          className="absolute left-0 top-[calc(100%+4px)] z-20 max-h-64 w-56 overflow-y-auto rounded-md border border-border bg-surface p-1.5 shadow-lg"
        >
          {options.length === 0 ? (
            <p className="px-2 py-1.5 text-xs text-muted-foreground">Nothing to filter by yet.</p>
          ) : (
            options.map((option) => {
              const isChecked = value.includes(option);
              return (
                <button
                  key={option}
                  type="button"
                  role="option"
                  aria-selected={isChecked}
                  onClick={() => toggle(option)}
                  className={cn(
                    "flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-left text-sm transition-colors",
                    isChecked
                      ? "bg-primary/15 text-primary"
                      : "text-foreground hover:bg-white/5"
                  )}
                >
                  <span
                    className={cn(
                      "flex size-3.5 shrink-0 items-center justify-center rounded-sm border",
                      isChecked ? "border-primary bg-primary" : "border-border"
                    )}
                  >
                    {isChecked ? <span className="size-1.5 rounded-[1px] bg-white" /> : null}
                  </span>
                  <span className="truncate">{optionLabel(option)}</span>
                </button>
              );
            })
          )}
        </div>
      ) : null}
    </div>
  );
}

export function PayloadFilters({ value, onChange, payloads }: PayloadFiltersProps) {
  const owaspOptions = useMemo(() => {
    const seen = new Set<string>();
    for (const payload of payloads) {
      if (payload.owasp_mapping) seen.add(payload.owasp_mapping);
    }
    return Array.from(seen).sort();
  }, [payloads]);

  const hasAnyFilter =
    value.search.trim() !== "" ||
    value.categories.length > 0 ||
    value.severities.length > 0 ||
    value.statuses.length > 0 ||
    value.owaspMappings.length > 0 ||
    value.riskScoreMin.trim() !== "" ||
    value.riskScoreMax.trim() !== "";

  return (
    <div className="space-y-2">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={value.search}
            onChange={(e) => onChange({ ...value, search: e.target.value })}
            placeholder="Search by name, tags, OWASP ID, or source…"
            className="pl-9"
            aria-label="Search payloads"
          />
        </div>

        <MultiSelectFilter
          label="Categories"
          options={PAYLOAD_CATEGORIES}
          optionLabel={(c) => c}
          value={value.categories}
          onChange={(categories) => onChange({ ...value, categories })}
          className="sm:w-48"
        />

        <MultiSelectFilter
          label="Severities"
          options={PAYLOAD_SEVERITIES}
          optionLabel={(s) => SEVERITY_LABEL[s]}
          value={value.severities}
          onChange={(severities) => onChange({ ...value, severities })}
          className="sm:w-40"
        />

        <MultiSelectFilter
          label="Statuses"
          options={PAYLOAD_STATUSES}
          optionLabel={(s) => STATUS_LABEL[s]}
          value={value.statuses}
          onChange={(statuses) => onChange({ ...value, statuses })}
          className="sm:w-40"
        />

        <MultiSelectFilter
          label="OWASP Mappings"
          options={owaspOptions}
          optionLabel={(m) => m}
          value={value.owaspMappings}
          onChange={(owaspMappings) => onChange({ ...value, owaspMappings })}
          className="sm:w-44"
        />
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium text-muted-foreground">Risk Score</span>
        <Input
          type="number"
          inputMode="numeric"
          min={0}
          max={100}
          value={value.riskScoreMin}
          onChange={(e) => onChange({ ...value, riskScoreMin: e.target.value })}
          placeholder="Min"
          aria-label="Minimum risk score"
          className="h-8 w-20"
        />
        <span className="text-xs text-muted-foreground">to</span>
        <Input
          type="number"
          inputMode="numeric"
          min={0}
          max={100}
          value={value.riskScoreMax}
          onChange={(e) => onChange({ ...value, riskScoreMax: e.target.value })}
          placeholder="Max"
          aria-label="Maximum risk score"
          className="h-8 w-20"
        />

        {hasAnyFilter ? (
          <button
            type="button"
            onClick={() => onChange(INITIAL_PAYLOAD_FILTERS)}
            className="ml-1 flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
          >
            <X className="size-3.5" />
            Clear all filters
          </button>
        ) : null}
      </div>
    </div>
  );
}