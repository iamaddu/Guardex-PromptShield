import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { DashboardPage } from "@/features/dashboard/pages/DashboardPage";
import { AssessmentsPage } from "@/features/assessments/pages/AssessmentsPage";
import { TargetsPage } from "@/features/targets/pages/TargetsPage";
import { PayloadLibraryPage } from "@/features/payload-library/pages/PayloadLibraryPage";
import { ExecutionsPage } from "@/features/execution/pages/ExecutionsPage";
import { AnalyticsPage } from "@/features/analytics/pages/AnalyticsPage";
import { ReportsPage } from "@/features/reports/pages/ReportsPage";
import { SettingsPage } from "@/features/settings/pages/SettingsPage";

/**
 * Central route table. To add a new feature page:
 *   1. Create `src/features/<feature>/pages/<Feature>Page.tsx`.
 *   2. Import it here and add a { path, element } entry below.
 *   3. Add a matching entry to `src/lib/constants/nav.ts` if it
 *      should appear in the sidebar.
 */
export const router = createBrowserRouter([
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
]); 