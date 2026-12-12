"use client";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { UploadCloud, Sparkles, Clapperboard, ImageIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";
import { useAppStore } from "@/store/useAppStore";

const ICONS: Record<string, any> = { upload: UploadCloud, generate: Sparkles, video: Clapperboard, image: ImageIcon };
const COLORS: Record<string, string> = { upload: "bg-blue-500", generate: "bg-primary", video: "bg-accent", image: "bg-pink-500" };

export function ActivityFeed() {
  const { metrics } = useAppStore();
  const activities = metrics?.activities || [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent Activity</CardTitle>
        <CardDescription>Live real-time activity from your content creation</CardDescription>
      </CardHeader>
      <CardContent className="space-y-1">
        {activities.length === 0 ? (
          <p className="text-xs text-muted-foreground py-4 text-center">No recent activities yet. Start generating content!</p>
        ) : (
          activities.map((a, i) => {
            const Icon = ICONS[a.type] || Sparkles;
            const color = COLORS[a.type] || "bg-primary";
            return (
              <motion.div
                key={a.id || i}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.04 }}
                className="flex items-start gap-3 rounded-lg px-2 py-2.5 transition-colors hover:bg-secondary/60"
              >
                <div className={cn("mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full", color)}>
                  <Icon className="h-4 w-4 text-white" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{a.title}</p>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span>{a.time}</span>
                    {a.platform && <span className="font-semibold text-primary/80">&middot; {a.platform}</span>}
                  </div>
                </div>
              </motion.div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
