import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import type { UserCreateInput, UserRole } from "@/features/users/types";

interface UserFormValues {
  email: string;
  password: string;
  role: UserRole;
}

interface UserFormProps {
  submitLabel: string;
  onSubmit: (values: UserCreateInput) => Promise<boolean>;
  onCancel: () => void;
}

// Mirrors _PASSWORD_MIN_LENGTH in app/schemas/auth.py.
const PASSWORD_MIN_LENGTH = 10;

// Mirrors the backend's _validate_email in app/schemas/auth.py.
function isValidEmail(value: string): boolean {
  if (!value || value.startsWith("@") || value.endsWith("@")) return false;
  const [local, domain] = value.split("@");
  if (!local || !domain) return false;
  return domain.includes(".") && !domain.startsWith(".") && !domain.endsWith(".");
}

export function UserForm({ submitLabel, onSubmit, onCancel }: UserFormProps) {
  const [values, setValues] = useState<UserFormValues>({ email: "", password: "", role: "Viewer" });
  const [errors, setErrors] = useState<Partial<Record<keyof UserFormValues, string>>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  function validate(current: UserFormValues): Partial<Record<keyof UserFormValues, string>> {
    const next: Partial<Record<keyof UserFormValues, string>> = {};

    if (!isValidEmail(current.email.trim())) {
      next.email = "Enter a valid email address.";
    }
    if (current.password.length < PASSWORD_MIN_LENGTH) {
      next.password = `Password must be at least ${PASSWORD_MIN_LENGTH} characters long.`;
    } else if (current.password.trim() !== current.password) {
      next.password = "Password cannot start or end with whitespace.";
    }

    return next;
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const validationErrors = validate(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setIsSubmitting(true);
    const success = await onSubmit({
      email: values.email.trim().toLowerCase(),
      password: values.password,
      role: values.role,
    });
    setIsSubmitting(false);
    if (success) onCancel();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-1.5">
        <label htmlFor="user-email" className="text-sm font-medium text-foreground">
          Email
        </label>
        <Input
          id="user-email"
          type="email"
          autoComplete="off"
          value={values.email}
          onChange={(e) => setValues((v) => ({ ...v, email: e.target.value }))}
          placeholder="name@company.com"
          aria-invalid={Boolean(errors.email)}
        />
        {errors.email ? <p className="text-xs text-destructive">{errors.email}</p> : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="user-password" className="text-sm font-medium text-foreground">
          Temporary Password
        </label>
        <Input
          id="user-password"
          type="text"
          autoComplete="off"
          value={values.password}
          onChange={(e) => setValues((v) => ({ ...v, password: e.target.value }))}
          placeholder="At least 10 characters"
          aria-invalid={Boolean(errors.password)}
        />
        {errors.password ? (
          <p className="text-xs text-destructive">{errors.password}</p>
        ) : (
          <p className="text-xs text-muted-foreground">
            Share this with them directly -- there's no email invite flow yet, so pass it along
            and have them sign in with it.
          </p>
        )}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="user-role" className="text-sm font-medium text-foreground">
          Role
        </label>
        <Select
          id="user-role"
          value={values.role}
          onChange={(e) => setValues((v) => ({ ...v, role: e.target.value as UserRole }))}
        >
          <option value="Viewer">Viewer -- read-only</option>
          <option value="Analyst">Analyst -- can run assessments</option>
          <option value="Admin">Admin -- full access, including user management</option>
        </Select>
      </div>

      <div className="flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button type="button" variant="secondary" onClick={onCancel} disabled={isSubmitting}>
          Cancel
        </Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Creating…" : submitLabel}
        </Button>
      </div>
    </form>
  );
}
