import { motion } from "framer-motion";
import { Pencil, Trash2, Lock, LockOpen, ExternalLink, ShieldCheck } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { Target } from "@/features/targets/types";

interface TargetCardProps {
  target: Target;
  index: number;
  onEdit?: (target: Target) => void;
  onDelete?: (target: Target) => void;
  onManageGoldenSource?: (target: Target) => void;
}

export function TargetCard({ target, index, onEdit, onDelete, onManageGoldenSource }: TargetCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.04, ease: "easeOut" }}
    >
      <Card className="flex h-full flex-col">
        <CardContent className="flex flex-1 flex-col gap-4 p-6">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0 space-y-1">
              <h3 className="truncate text-base font-semibold text-foreground">{target.name}</h3>
              <a
                href={target.chatbot_url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1 truncate text-xs text-muted-foreground hover:text-primary"
              >
                <span className="truncate">{target.chatbot_url}</span>
                <ExternalLink className="size-3 shrink-0" />
              </a>
            </div>
            <Badge variant={target.status === "active" ? "low" : "info"}>
              {target.status === "active" ? "Active" : "Inactive"}
            </Badge>
          </div>

          {target.description ? (
            <p className="line-clamp-2 text-sm text-muted-foreground">{target.description}</p>
          ) : (
            <p className="text-sm italic text-muted-foreground/70">No description provided.</p>
          )}

          {(target.recommended_categories ?? []).length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {(target.recommended_categories ?? []).slice(0, 4).map((category) => (
                <Badge key={category} variant="secondary" className="text-[10px]">
                  {category}
                </Badge>
              ))}
              {(target.recommended_categories ?? []).length > 4 ? (
                <Badge variant="secondary" className="text-[10px]">
                  +{(target.recommended_categories ?? []).length - 4} more
                </Badge>
              ) : null}
            </div>
          ) : null}

          <div className="mt-auto flex items-center justify-between border-t border-border pt-4">
            <Badge variant="outline" className="gap-1.5">
              {target.auth_required ? (
                <Lock className="size-3" />
              ) : (
                <LockOpen className="size-3" />
              )}
              {target.auth_required ? "Auth required" : "No auth"}
            </Badge>
            {(onEdit || onDelete || onManageGoldenSource) && (
              <div className="flex items-center gap-1">
                {onManageGoldenSource && (
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Golden Source for ${target.name}`}
                    onClick={() => onManageGoldenSource(target)}
                  >
                    <ShieldCheck className="size-4" />
                  </Button>
                )}
                {onEdit && (
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Edit ${target.name}`}
                    onClick={() => onEdit(target)}
                  >
                    <Pencil className="size-4" />
                  </Button>
                )}
                {onDelete && (
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${target.name}`}
                    onClick={() => onDelete(target)}
                  >
                    <Trash2 className="size-4 text-destructive" />
                  </Button>
                )}
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
