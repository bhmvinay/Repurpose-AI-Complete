"use client";
import { AnimatePresence, motion } from "framer-motion";
import { useToastStore } from "@/hooks/use-toast";
import { CheckCircle2, XCircle, Info } from "lucide-react";
import { cn } from "@/lib/utils";

export function Toaster() {
  const toasts = useToastStore((s) => s.toasts);
  return (
    <div className="pointer-events-none fixed bottom-5 right-5 z-[100] flex w-full max-w-sm flex-col gap-2">
      <AnimatePresence>
        {toasts.map((t) => (
          <motion.div
            key={t.id}
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, x: 40 }}
            className={cn("glass-strong pointer-events-auto flex items-start gap-3 rounded-xl p-4 shadow-2xl")}
          >
            {t.variant === "success" && <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-success" />}
            {t.variant === "destructive" && <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-destructive" />}
            {(!t.variant || t.variant === "default") && <Info className="mt-0.5 h-5 w-5 shrink-0 text-primary" />}
            <div>
              <p className="text-sm font-semibold">{t.title}</p>
              {t.description && <p className="text-xs text-muted-foreground">{t.description}</p>}
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
