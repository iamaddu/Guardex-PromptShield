import {
  LayoutDashboard,
  ShieldAlert,
  Crosshair,
  Library,
  PlayCircle,
  BarChart3,
  FileText,
  Settings,
} from "lucide-react";
import type { NavItem } from "@/types";

/**
 * Static sidebar navigation config. No routing/business logic lives
 * here — just the metadata the Sidebar renders.
 */
export const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", path: "/", icon: LayoutDashboard },
  { label: "Security Assessments", path: "/assessments", icon: ShieldAlert },
  { label: "Targets", path: "/targets", icon: Crosshair },
  { label: "Payload Library", path: "/payload-library", icon: Library },
  { label: "Executions", path: "/executions", icon: PlayCircle },
  { label: "Analytics", path: "/analytics", icon: BarChart3 },
  { label: "Reports", path: "/reports", icon: FileText },
  { label: "Settings", path: "/settings", icon: Settings },
];