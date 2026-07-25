import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { RegisterPage } from "@/features/auth/pages/RegisterPage";
import { DashboardPage } from "@/features/dashboard/pages/DashboardPage";
import { AssessmentsPage } from "@/features/assessments/pages/AssessmentsPage";
import { TargetsPage } from "@/features/targets/pages/TargetsPage";
import { PayloadLibraryPage } from "@/features/payload-library/pages/PayloadLibraryPage";
import { ExecutionsPage } from "@/features/execution/pages/ExecutionsPage";
import { AnalyticsPage } from "@/features/analytics/pages/AnalyticsPage";
import { ReportsPage } from "@/features/reports/pages/ReportsPage";
import { SettingsPage } from "@/features/settings/pages/SettingsPage";

/**
 * `/login` and `/register` are public. Everything else sits behind
 * `ProtectedRoute`, which redirects to `/login` if there's no
 * authenticated user (see `AuthContext`).
 */
export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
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
          { path: "settings", element: <SettingsPage /> },
        ],
      },
    ],
  },
]);