"use client";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Sparkles, UploadCloud, Download, Send, Clapperboard } from "lucide-react";
import { cn } from "@/lib/utils";

const HISTORY = [
  { id: 1, type: "generate", icon: Sparkles, title: "Generated captions & hashtags", detail: "Q3 Product Launch Recap", time: "Today, 10:42 AM", credits: -12 },
  { id: 2, type: "video", icon: Clapperboard, title: "AI video generated", detail: "\"Founder AMA teaser\" — 30s, 9:16", time: "Today, 9:15 AM", credits: -120 },
  { id: 3, type: "publish", icon: Send, title: "Published to LinkedIn", detail: "Thought leadership post", time: "Yesterday, 4:20 PM", credits: 0 },
  { id: 4, type: "upload", icon: UploadCloud, title: "Uploaded audio file", detail: "Growth Loops — Podcast Ep. 42.mp3", time: "Yesterday, 2:05 PM", credits: 0 },
  { id: 5, type: "export", icon: Download, title: "Exported hashtag set", detail: "Customer Story Carousel", time: "Jul 30, 11:00 AM", credits: -4 },
  { id: 6, type: "generate", icon: Sparkles, title: "Generated blog summary", detail: "\"Beyond the Store\" long-form article", time: "Jul 29, 6:30 PM", credits: -8 },
];

const COLORS: Record<string, string> = { generate: "bg-primary", video: "bg-accent", publish: "bg-success", upload: "bg-blue-500", export: "bg-warning" };

export default function HistoryPage() {
  return (
    <div>
      <PageHeader eyebrow="Activity Log" title="History" description="A full audit trail of every generation, upload, and export." />

      <Card>
        <CardContent className="divide-y divide-border p-0">
          {HISTORY.map((h) => (
            <div key={h.id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <div className={cn("mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full", COLORS[h.type])}>
                  <h.icon className="h-4 w-4 text-white" />
                </div>
                <div>
                  <p className="text-sm font-medium">{h.title}</p>
                  <p className="text-xs text-muted-foreground">{h.detail}</p>
                </div>
              </div>
              <div className="flex items-center gap-4 pl-12 sm:pl-0">
                <span className="text-xs text-muted-foreground">{h.time}</span>
                {h.credits !== 0 && <Badge variant="secondary" className="font-mono">{h.credits} credits</Badge>}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
      <div className="mt-6 flex justify-center">
        <Button variant="outline">Load more</Button>
      </div>
    </div>
  );
}
