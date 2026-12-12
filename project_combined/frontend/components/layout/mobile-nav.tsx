"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { useAppStore } from "@/store/useAppStore";
import { NAV_ITEMS, NAV_ITEMS_BOTTOM } from "@/lib/constants";
import { Logo } from "@/components/shared/logo";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard, Sparkles, UploadCloud, Workflow, Clapperboard, Scissors, Image as ImageIcon,
  LayoutTemplate, FolderOpen, BarChart3, History, Crown, CreditCard, Settings, ShieldCheck,
} from "lucide-react";

const ICONS: Record<string, any> = {
  LayoutDashboard, Sparkles, UploadCloud, Workflow, Clapperboard, Scissors, ImageIcon,
  LayoutTemplate, FolderOpen, BarChart3, History, Crown, CreditCard, Settings, ShieldCheck,
};

export function MobileNav() {
  const { mobileNavOpen, setMobileNavOpen } = useAppStore();
  const pathname = usePathname();
  const all = [...NAV_ITEMS, ...NAV_ITEMS_BOTTOM];

  return (
    <AnimatePresence>
      {mobileNavOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden"
            onClick={() => setMobileNavOpen(false)}
          />
          <motion.div
            initial={{ x: "-100%" }} animate={{ x: 0 }} exit={{ x: "-100%" }}
            transition={{ type: "spring", damping: 28, stiffness: 260 }}
            className="fixed left-0 top-0 z-50 h-screen w-[80%] max-w-[300px] glass-strong lg:hidden"
          >
            <div className="flex h-16 items-center justify-between border-b border-border px-4">
              <Logo />
              <button onClick={() => setMobileNavOpen(false)}><X className="h-5 w-5" /></button>
            </div>
            <nav className="space-y-1 overflow-y-auto p-3">
              {all.map((item) => {
                const Icon = ICONS[item.icon];
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileNavOpen(false)}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium",
                      active ? "bg-grad-brand text-white" : "text-muted-foreground hover:bg-secondary hover:text-foreground"
                    )}
                  >
                    <Icon className="h-[18px] w-[18px]" /> {item.label}
                  </Link>
                );
              })}
            </nav>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
