import { NavLink } from "react-router-dom";
import { ShieldHalf } from "lucide-react";
import { NAV_ITEMS } from "@/lib/constants/nav";
import { cn } from "@/lib/utils";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useAuth } from "@/features/auth/context/AuthContext";

export function Sidebar() {
  const { hasRole } = useAuth();
  const visibleItems = NAV_ITEMS.filter((item) => !item.roles || hasRole(...item.roles));
  return (
    <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-surface/60 backdrop-blur-md lg:flex">
      <div className="relative flex h-16 items-center gap-2.5 overflow-hidden border-b border-border px-5">
        <div className="relative flex size-8 items-center justify-center rounded-md bg-primary/15 text-primary">
          <ShieldHalf className="size-4" />
          {/* signature scan-sweep accent */}
          <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-md">
            <div className="absolute inset-x-0 h-1/3 bg-gradient-to-b from-transparent via-primary/40 to-transparent animate-scan-sweep" />
          </div>
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-tight text-foreground">PromptShield</p>
          <p className="text-[11px] text-muted-foreground">LLM Security Testing</p>
        </div>
      </div>

      <ScrollArea className="flex-1 px-3 py-4">
        <nav className="flex flex-col gap-1">
          {visibleItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  cn(
                    "group flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-primary/12 text-primary"
                      : "text-muted-foreground hover:bg-white/5 hover:text-foreground"
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      className={cn(
                        "size-4 shrink-0",
                        isActive ? "text-primary" : "text-muted-foreground group-hover:text-foreground"
                      )}
                    />
                    <span className="truncate">{item.label}</span>
                    {item.badge ? (
                      <span className="ml-auto rounded-full bg-primary/15 px-1.5 py-0.5 text-[10px] font-semibold text-primary">
                        {item.badge}
                      </span>
                    ) : null}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>
      </ScrollArea>

      <div className="border-t border-border p-4">
        <div className="flex items-center gap-2 rounded-md border border-border bg-surface px-3 py-2.5 text-xs text-muted-foreground">
          <span className="size-1.5 rounded-full bg-accent" />
          <span>Frontend foundation build</span>
        </div>
      </div>
    </aside>
  );
}
