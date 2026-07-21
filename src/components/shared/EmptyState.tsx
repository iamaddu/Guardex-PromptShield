import type { LucideIcon } from "lucide-react";
import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";

export interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
}

/**
 * Standard "not built yet" placeholder for feature pages. Every
 * placeholder route in the app renders one of these so the shell
 * feels finished even before feature logic exists.
 */
export function EmptyState({ icon: Icon, title, description }: EmptyStateProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
    >
      <Card className="border-dashed">
        <CardContent className="flex flex-col items-center justify-center gap-4 py-20 text-center">
          <div className="rounded-full bg-primary/10 p-4 text-primary">
            <Icon className="size-7" />
          </div>
          <div className="space-y-1.5">
            <h2 className="text-lg font-medium text-foreground">{title}</h2>
            <p className="mx-auto max-w-sm text-sm text-muted-foreground">{description}</p>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
