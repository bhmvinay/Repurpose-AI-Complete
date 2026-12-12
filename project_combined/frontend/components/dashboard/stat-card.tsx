"use client";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { ArrowUpRight, ArrowDownRight, LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";

export function StatCard({
  label, value, delta, trend = "up", icon: Icon, gradient, index = 0,
}: {
  label: string;
  value: string;
  delta?: string;
  trend?: "up" | "down";
  icon: LucideIcon;
  gradient?: string;
  index?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.06 }}
    >
      <Card className="card-hover relative overflow-hidden p-5">
        <div className={cn("absolute -right-6 -top-6 h-24 w-24 rounded-full opacity-20 blur-2xl", gradient || "bg-primary")} />
        <div className="flex items-start justify-between">
          <div className={cn("flex h-10 w-10 items-center justify-center rounded-lg", gradient ? gradient : "bg-primary/10")}>
            <Icon className="h-5 w-5 text-white" />
          </div>
          {delta && (
            <span className={cn("flex items-center gap-0.5 rounded-full px-2 py-0.5 text-xs font-medium", trend === "up" ? "bg-success/10 text-success" : "bg-destructive/10 text-destructive")}>
              {trend === "up" ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
              {delta}
            </span>
          )}
        </div>
        <p className="mt-4 font-display text-2xl font-bold tracking-tight">{value}</p>
        <p className="mt-0.5 text-sm text-muted-foreground">{label}</p>
      </Card>
    </motion.div>
  );
}
