import { cn } from "@/lib/utils";

export interface ToggleGroupOption<T extends string> {
  label: string;
  value: T;
}

export interface ToggleGroupProps<T extends string> {
  options: ToggleGroupOption<T>[];
  value: T;
  onChange: (value: T) => void;
  name: string;
}

/**
 * Segmented control used for small enum choices (Yes/No, Active/Inactive)
 * in forms — a lighter-weight alternative to a native <select> that
 * fits the existing button-driven design language.
 */
export function ToggleGroup<T extends string>({
  options,
  value,
  onChange,
  name,
}: ToggleGroupProps<T>) {
  return (
    <div
      role="radiogroup"
      aria-label={name}
      className="inline-flex rounded-md border border-border bg-surface p-1"
    >
      {options.map((option) => {
        const isActive = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={isActive}
            onClick={() => onChange(option.value)}
            className={cn(
              "rounded-sm px-3 py-1.5 text-sm font-medium transition-colors",
              isActive
                ? "bg-primary/15 text-primary"
                : "text-muted-foreground hover:bg-white/5 hover:text-foreground"
            )}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}
