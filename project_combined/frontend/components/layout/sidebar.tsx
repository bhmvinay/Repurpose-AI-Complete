"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Sparkles, UploadCloud, Workflow, Clapperboard, Scissors, Image as ImageIcon,
  LayoutTemplate, FolderOpen, BarChart3, History, Crown, CreditCard, Settings,
  ShieldCheck, ChevronsLeft, Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Logo } from "@/components/shared/logo";
import { useAppStore } from "@/store/useAppStore";
import { NAV_ITEMS, NAV_ITEMS_BOTTOM } from "@/lib/constants";
import { Progress } from "@/components/ui/progress";

const ICONS: Record<string, any> = {
  LayoutDashboard, Sparkles, UploadCloud, Workflow, Clapperboard, Scissors, ImageIcon,
  LayoutTemplate, FolderOpen, BarChart3, History, Crown, CreditCard, Settings, ShieldCheck,
};

function NavLink({ item, collapsed }: { item: { label: string; href: string; icon: string }; collapsed: boolean }) {
  const pathname = usePathname();
  const active = pathname === item.href;
  const Icon = ICONS[item.icon];
  return (
    <Link
      href={item.href}
      className={cn(
        "group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-200",
        active ? "bg-grad-brand text-white shadow-md shadow-primary/25" : "text-muted-foreground hover:bg-secondary hover:text-foreground"
      )}
    >
      <Icon className={cn("h-[18px] w-[18px] shrink-0", active && "drop-shadow")} />
      {!collapsed && <span className="truncate">{item.label}</span>}
      {collapsed && (
        <span className="pointer-events-none absolute left-full ml-2 whitespace-nowrap rounded-md glass-strong px-2.5 py-1.5 text-xs opacity-0 shadow-lg transition-opacity group-hover:opacity-100 z-50">
          {item.label}
        </span>
      )}
    </Link>
  );
}

export function Sidebar() {
  const { sidebarCollapsed, toggleSidebar, user } = useAppStore();

  return (
    <aside
      className={cn(
        "sticky top-0 hidden h-screen shrink-0 flex-col border-r border-border bg-card/60 backdrop-blur-xl transition-all duration-300 lg:flex",
        sidebarCollapsed ? "w-[76px]" : "w-[264px]"
      )}
    >
      <div className={cn("flex h-16 items-center border-b border-border px-4", sidebarCollapsed && "justify-center px-0")}>
        <Logo showWordmark={!sidebarCollapsed} />
      </div>

      <nav className="no-scrollbar flex-1 space-y-6 overflow-y-auto px-3 py-5">
        <div className="space-y-1">
          {!sidebarCollapsed && <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/70">Workspace</p>}
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.href} item={item} collapsed={sidebarCollapsed} />
          ))}
        </div>
        <div className="space-y-1">
          {NAV_ITEMS_BOTTOM.map((item) => {
            if (item.href === "/admin" && !user.isAdmin) {
              return (
                <Link
                  key={item.href}
                  href="/admin"
                  className="group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-muted-foreground hover:bg-secondary hover:text-foreground"
                >
                  <ShieldCheck className="h-[18px] w-[18px] shrink-0 text-muted-foreground/70" />
                  {!sidebarCollapsed && (
                    <span className="flex items-center justify-between flex-1 truncate">
                      <span>Admin</span>
                      <span className="text-[10px] bg-secondary px-1.5 py-0.5 rounded text-muted-foreground border border-border">Locked</span>
                    </span>
                  )}
                  {sidebarCollapsed && (
                    <span className="pointer-events-none absolute left-full ml-2 whitespace-nowrap rounded-md glass-strong px-2.5 py-1.5 text-xs opacity-0 shadow-lg transition-opacity group-hover:opacity-100 z-50">
                      Admin (Password Required)
                    </span>
                  )}
                </Link>
              );
            }
            return <NavLink key={item.href} item={item} collapsed={sidebarCollapsed} />;
          })}
        </div>
      </nav>

      <button
        onClick={toggleSidebar}
        className="flex h-12 items-center justify-center gap-2 border-t border-border text-xs text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
      >
        <ChevronsLeft className={cn("h-4 w-4 transition-transform", sidebarCollapsed && "rotate-180")} />
        {!sidebarCollapsed && "Collapse"}
      </button>
    </aside>
  );
}
