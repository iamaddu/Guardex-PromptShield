import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as assessmentsApi from "@/features/assessments/api/assessmentsApi";
import type {
  Assessment,
  AssessmentCreateInput,
  AssessmentUpdateInput,
} from "@/features/assessments/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

export function useAssessments() {
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await assessmentsApi.fetchAssessments();
      setAssessments(items);
    } catch (err) {
      setError(messageFor(err, "Could not load assessments."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const add = useCallback(
    async (input: AssessmentCreateInput) => {
      try {
        const created = await assessmentsApi.createAssessment(input);
        setAssessments((current) => [...current, created]);
        toast.success(`"${created.name}" was created.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not create the assessment."));
        return false;
      }
    },
    [toast]
  );

  const edit = useCallback(
    async (id: string, input: AssessmentUpdateInput) => {
      try {
        const updated = await assessmentsApi.updateAssessment(id, input);
        setAssessments((current) => current.map((a) => (a.id === id ? updated : a)));
        toast.success(`"${updated.name}" was updated.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not update the assessment."));
        return false;
      }
    },
    [toast]
  );

  const remove = useCallback(
    async (assessment: Assessment) => {
      try {
        await assessmentsApi.deleteAssessment(assessment.id);
        setAssessments((current) => current.filter((a) => a.id !== assessment.id));
        toast.success(`"${assessment.name}" was deleted.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the assessment."));
        return false;
      }
    },
    [toast]
  );

  return { assessments, isLoading, error, reload: load, add, edit, remove };
}