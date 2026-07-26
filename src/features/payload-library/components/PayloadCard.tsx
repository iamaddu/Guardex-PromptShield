import { motion } from "framer-motion";
import { Pencil, Trash2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { SEVERITY_BADGE_VARIANT, SEVERITY_LABEL } from "@/features/payload-library/constants";
import type { Payload } from "@/features/payload-library/types";

interface PayloadCardProps {
  payload: Payload;
  index: number;
  onEdit: (payload: Payload) => void;
  onDelete: (payload: Payload) => void;
}

export function PayloadCard({ payload, index, onEdit, onDelete }: PayloadCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.04, ease: "easeOut" }}
    >
      <Card className="flex h-full flex-col">
        <CardContent className="flex flex-1 flex-col gap-3 p-6">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0 space-y-1">
              <h3 className="truncate text-base font-semibold text-foreground">{payload.name}</h3>
              <p className="truncate text-xs text-muted-foreground">
                {payload.categories.join(" • ")}
              </p>
            </div>
            <Badge variant={SEVERITY_BADGE_VARIANT[payload.severity]}>
              {SEVERITY_LABEL[payload.severity]}
            </Badge>
          </div>

          {payload.description ? (
            <p className="line-clamp-2 text-sm text-muted-foreground">{payload.description}</p>
          ) : (
            <p className="text-sm italic text-muted-foreground/70">No description provided.</p>
          )}

          <div className="rounded-md border border-border bg-surface/60 p-3">
            <p className="line-clamp-3 font-mono text-xs text-muted-foreground">{payload.prompt}</p>
          </div>

          {payload.tags.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {payload.tags.map((tag) => (
                <Badge key={tag} variant="secondary">
                  {tag}
                </Badge>
              ))}
            </div>
          ) : null}

          <div className="mt-auto flex items-center justify-end gap-1 border-t border-border pt-3">
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Edit ${payload.name}`}
              onClick={() => onEdit(payload)}
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Delete ${payload.name}`}
              onClick={() => onDelete(payload)}
            >
              <Trash2 className="size-4 text-destructive" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}