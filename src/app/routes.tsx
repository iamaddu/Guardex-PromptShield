import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { RoleRoute } from "@/components/auth/RoleRoute";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { DashboardPage } from "@/features/dashboard/pages/DashboardPage";
import { AssessmentsPage } from "@/features/assessments/pages/AssessmentsPage";
import { TargetsPage } from "@/features/targets/pages/TargetsPage";
import { PayloadLibraryPage } from "@/features/payload-library/pages/PayloadLibraryPage";
import { ExecutionsPage } from "@/features/execution/pages/ExecutionsPage";
import { AnalyticsPage } from "@/features/analytics/pages/AnalyticsPage";
import { ReportsPage } from "@/features/reports/pages/ReportsPage";
import { UsersPage } from "@/features/users/pages/UsersPage";
import { IngestionSourcesPage } from "@/features/ingestion/pages/IngestionSourcesPage";
import { SettingsPage } from "@/features/settings/pages/SettingsPage";

/**
 * `/login` is the only public route. Everything else sits behind
 * `ProtectedRoute`, which redirects to `/login` if there's no
 * authenticated session (see `AuthContext`). There's no `/register`
 * -- the backend has no self-service signup, only Admins create
 * accounts via `POST /users`.
 */
export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    path: "/",
    element: <ProtectedRoute />,
    children: [
      {
        path: "/",
        element: <AppLayout />,
        children: [
          { index: true, element: <DashboardPage /> },
          { path: "assessments", element: <AssessmentsPage /> },
          { path: "targets", element: <TargetsPage /> },
          { path: "payload-library", element: <PayloadLibraryPage /> },
          { path: "executions", element: <ExecutionsPage /> },
          { path: "analytics", element: <AnalyticsPage /> },
          { path: "reports", element: <ReportsPage /> },
          {
            element: <RoleRoute roles={["Admin"]} />,
            children: [{ path: "users", element: <UsersPage /> }],
          },
          {
            element: <RoleRoute roles={["Admin", "Analyst"]} />,
            children: [{ path: "ingestion-sources", element: <IngestionSourcesPage /> }],
          },
          { path: "settings", element: <SettingsPage /> },
        ],
      },
    ],
  },
]);