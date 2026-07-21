import { motion } from "framer-motion";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import type { StatCardData } from "@/types";
import { cn } from "@/lib/utils";

const trendIcon = {
  up: TrendingUp,
  down: TrendingDown,
  flat: Minus,
} as const;

const trendColor = {
  up: "text-accent",
  down: "text-destructive",
  flat: "text-muted-foreground",
} as const;

export function StatCard({ data, index = 0 }: { data: StatCardData; index?: number }) {
  const Icon = data.icon;
  const TrendIcon = data.trend ? trendIcon[data.trend] : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.05, ease: "easeOut" }}
    >
      <Card className="h-full">
        <CardContent className="flex items-start justify-between p-6">
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">{data.label}</p>
            <p className="font-mono text-2xl font-semibold tracking-tight text-foreground">
              {data.value}
            </p>
            {data.helpText ? (
              <div className="flex items-center gap-1 text-xs text-muted-foreground">
                {TrendIcon ? (
                  <TrendIcon
                    className={cn("size-3.5", data.trend ? trendColor[data.trend] : "")}
                  />
                ) : null}
                <span>{data.helpText}</span>
              </div>
            ) : null}
          </div>
          <div className="rounded-md bg-primary/10 p-2.5 text-primary">
            <Icon className="size-5" />
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
