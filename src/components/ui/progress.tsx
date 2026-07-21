import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

/**
 * Plain div-based progress bar — deliberately not Radix-based since
 * `@radix-ui/react-progress` isn't an installed dependency and this
 * project avoids adding new npm packages for a simple filled track.
 */
const progressFillVariants = cva("h-full rounded-full transition-all duration-500 ease-out", {
  variants: {
    variant: {
      default: "bg-primary",
      info: "bg-muted-foreground/60",
      medium: "bg-warning",
      low: "bg-accent",
      critical: "bg-destructive",
    },
  },
  defaultVariants: {
    variant: "default",
  },
});

export interface ProgressProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof progressFillVariants> {
  /** 0-100 */
  value: number;
}

const Progress = React.forwardRef<HTMLDivElement, ProgressProps>(
  ({ className, value, variant, ...props }, ref) => {
    const clamped = Math.min(100, Math.max(0, value));
    return (
      <div
        ref={ref}
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        className={cn(
          "h-2 w-full overflow-hidden rounded-full border border-border bg-white/5",
          className
        )}
        {...props}
      >
        <div
          className={cn(progressFillVariants({ variant }))}
          style={{ width: `${clamped}%` }}
        />
      </div>
    );
  }
);
Progress.displayName = "Progress";

export { Progress };