import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ApiError } from "@/lib/api/client";
import * as targetsApi from "@/features/targets/api/targetsApi";
import type { Target } from "@/features/targets/types";

interface AnalyzeTargetDialogProps {
  open: boolean;
  onClose: () => void;
  target?: Target;
  /** Called with the updated target once analysis succeeds, so the caller can refresh its list. */
  onAnalyzed: (updated: Target) => void;
}

type Step = "prompt" | "loading" | "result" | "error";

/**
 * Shown right after a Target is created -- purely optional, matching
 * the spec exactly: "Would you like PromptShield to analyze this
 * chatbot?" with Analyze / Skip. Skipping (or closing) leaves the
 * target exactly as created; nothing else changes. Analyzing calls
 * POST /targets/{id}/analyze, which only stores recommended
 * categories -- it never starts an assessment or generates payloads.
 */
export function AnalyzeTargetDialog({ open, onClose, target, onAnalyzed }: AnalyzeTargetDialogProps) {
  const [step, setStep] = useState<Step>("prompt");
  const [categories, setCategories] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setStep("prompt");
      setCategories([]);
      setError(null);
    }
  }, [open, target?.id]);

  if (!target) return null;

  async function handleAnalyze() {
    setStep("loading");
    try {
      const updated = await targetsApi.analyzeTarget(target!.id);
      setCategories(updated.recommended_categories ?? []);
      onAnalyzed(updated);
      setStep("result");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not analyze this target.");
      setStep("error");
    }
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Target created successfully"
      description={
        step === "prompt"
          ? "Would you like PromptShield to analyze this chatbot?"
          : `Analyzing "${target.name}"…`
      }
      className="max-w-md"
    >
      {step === "prompt" ? (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            PromptShield can look at this target's Name, Description, Purpose, and Expected
            Behaviour and recommend which OWASP LLM Top 10 categories are worth testing. This
            only stores a recommendation — it never starts an assessment or generates payloads,
            and you can change or ignore it entirely on the Assessment page.
          </p>
          <div className="flex items-center justify-end gap-2 border-t border-border pt-4">
            <Button variant="secondary" onClick={onClose}>
              Skip
            </Button>
            <Button onClick={handleAnalyze}>
              <Sparkles className="mr-1.5 size-4" />
              Analyze Target
            </Button>
          </div>
        </div>
      ) : null}

      {step === "loading" ? (
        <div className="flex flex-col items-center gap-3 py-6">
          <div className="size-6 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          <p className="text-sm text-muted-foreground">Analyzing chatbot context…</p>
        </div>
      ) : null}

      {step === "result" ? (
        <div className="space-y-4">
          {categories.length > 0 ? (
            <>
              <p className="text-sm text-muted-foreground">Recommended categories to test:</p>
              <div className="flex flex-wrap gap-2">
                {categories.map((category) => (
                  <Badge key={category} variant="default">
                    {category}
                  </Badge>
                ))}
              </div>
              <p className="text-xs text-muted-foreground">
                Saved to this target. When you create an Assessment for it, these will be
                pre-checked — you can enable, disable, or fully customize them there.
              </p>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">
              No specific categories stood out for this target. You can still select any category
              manually on the Assessment page.
            </p>
          )}
          <div className="flex items-center justify-end border-t border-border pt-4">
            <Button onClick={onClose}>Done</Button>
          </div>
        </div>
      ) : null}

      {step === "error" ? (
        <div className="space-y-4">
          <p className="text-sm text-destructive">{error}</p>
          <div className="flex items-center justify-end gap-2 border-t border-border pt-4">
            <Button variant="secondary" onClick={onClose}>
              Skip
            </Button>
            <Button onClick={handleAnalyze}>Try Again</Button>
          </div>
        </div>
      ) : null}
    </Dialog>
  );
}
