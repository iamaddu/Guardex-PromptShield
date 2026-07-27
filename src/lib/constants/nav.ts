import {
  LayoutDashboard,
  ShieldAlert,
  Crosshair,
  Library,
  CloudDownload,
  PlayCircle,
  BarChart3,
  FileText,
  Users,
  Settings,
} from "lucide-react";
import type { NavItem } from "@/types";

/**
 * Static sidebar navigation config. No routing/business logic lives
 * here — just the metadata the Sidebar renders. Entries with `roles`
 * set are only shown to users with one of those roles (see Sidebar).
 */
export const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", path: "/", icon: LayoutDashboard },
  { label: "Security Assessments", path: "/assessments", icon: ShieldAlert },
  { label: "Targets", path: "/targets", icon: Crosshair },
  { label: "Payload Library", path: "/payload-library", icon: Library },
  {
    label: "External Sources",
    path: "/ingestion-sources",
    icon: CloudDownload,
    roles: ["Admin", "Analyst"],
  },
  { label: "Executions", path: "/executions", icon: PlayCircle },
  { label: "Analytics", path: "/analytics", icon: BarChart3 },
  { label: "Reports", path: "/reports", icon: FileText },
  { label: "Users", path: "/users", icon: Users, roles: ["Admin"] },
  { label: "Settings", path: "/settings", icon: Settings },
];