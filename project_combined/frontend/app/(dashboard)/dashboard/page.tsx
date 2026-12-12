"use client";
import { useEffect, useState, useCallback } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { StatCard } from "@/components/dashboard/stat-card";
import { ContentAreaChart, ContentDonutChart } from "@/components/dashboard/charts";
import { ActivityFeed } from "@/components/dashboard/activity-feed";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import {
  FileText,
  Clapperboard,
  ImageIcon,
  HardDrive,
  Zap,
  Timer,
  Gauge,
  ShieldCheck,
  Plus,
  UploadCloud,
  Sparkles,
  RefreshCw,
} from "lucide-react";

import { useAppStore } from "@/store/useAppStore";
import { dashboardApi } from "@/lib/api";

interface DashboardStatsData {
  content_generated: number;
  videos_generated: number;
  images_generated: number;
  storage_used_bytes: number;
  storage_used_formatted: string;
  credits_remaining: number | null;
  avg_processing_time_seconds: number | null;
  content_quality_score: number | null;
  total_content: number;
  active_jobs: number;
  completed_today: number;
  weekly_data: Array<{ name: string; value: number }>;
  platform_split: Array<{ name: string; value: number }>;
  recent_activity: Array<{
    id: string;
    type: "upload" | "generate" | "video" | "image";
    title: string;
    time: string;
    platform?: string;
  }>;
}

export default function DashboardPage() {
  const { user, setMetrics } = useAppStore();
  const [stats, setStats] = useState<DashboardStatsData | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const fetchDashboardStats = useCallback(async () => {
    setIsLoading(true);
    const start = performance.now();
    try {
      const res = await dashboardApi.getStats();
      const duration = Math.round(performance.now() - start);
      setLatencyMs(duration);

      if (res.data?.data) {
        const data: DashboardStatsData = res.data.data;
        setStats(data);
        // Sync real values into global app store
        setMetrics({
          contentGenerated: data.content_generated,
          videosGenerated: data.videos_generated,
          imagesGenerated: data.images_generated,
          storageUsedGb: Number((data.storage_used_bytes / (1024 * 1024 * 1024)).toFixed(2)),
          creditsRemaining: data.credits_remaining ?? 0,
          activities: data.recent_activity || [],
        });
      }
    } catch (err) {
      const duration = Math.round(performance.now() - start);
      setLatencyMs(duration);
      console.error("Failed to load live dashboard statistics:", err);
    } finally {
      setIsLoading(false);
    }
  }, [setMetrics]);

  useEffect(() => {
    fetchDashboardStats();

    // Refetch on tab focus or window re-activation
    const handleFocus = () => {
      fetchDashboardStats();
    };

    window.addEventListener("focus", handleFocus);
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") {
        fetchDashboardStats();
      }
    });

    return () => {
      window.removeEventListener("focus", handleFocus);
    };
  }, [fetchDashboardStats]);

  // Real Calculated Metrics
  const contentCount = stats ? stats.content_generated.toLocaleString() : "0";
  const videoCount = stats ? stats.videos_generated.toLocaleString() : "0";
  const imageCount = stats ? stats.images_generated.toLocaleString() : "0";
  const storageStr = stats?.storage_used_formatted || "0 MB";

  // Credits: real balance if implemented; otherwise "Not configured"
  const creditsStr =
    stats?.credits_remaining !== null && stats?.credits_remaining !== undefined
      ? stats.credits_remaining.toLocaleString()
      : "Not configured";

  // Average Processing Time: real job calculations; otherwise "Not available"
  const avgProcessingTimeStr =
    stats?.avg_processing_time_seconds !== null && stats?.avg_processing_time_seconds !== undefined
      ? `${stats.avg_processing_time_seconds}s`
      : "Not available";

  // API Latency: actual measured request duration
  const latencyStr = latencyMs !== null ? `${latencyMs}ms` : "Measuring...";

  // Content Quality Score: real scoring method if exists; otherwise "Not measured"
  const qualityScoreStr =
    stats?.content_quality_score !== null && stats?.content_quality_score !== undefined
      ? `${stats.content_quality_score}/100`
      : "Not measured";

  // Weekly data from real records
  const weeklyData =
    stats?.weekly_data && stats.weekly_data.length > 0
      ? stats.weekly_data
      : [
          { name: "Mon", value: 0 },
          { name: "Tue", value: 0 },
          { name: "Wed", value: 0 },
          { name: "Thu", value: 0 },
          { name: "Fri", value: 0 },
          { name: "Sat", value: 0 },
          { name: "Sun", value: 0 },
        ];

  // Platform split from real records
  const platformSplit =
    stats?.platform_split && stats.platform_split.length > 0
      ? stats.platform_split
      : [{ name: "Direct", value: 1 }];

  const totalPlatformItems = stats?.platform_split?.reduce((acc, p) => acc + p.value, 0) || stats?.content_generated || 0;

  return (
    <div>
      <PageHeader
        eyebrow="Overview"
        title={`Good to see you, ${user?.name || "Creator"}`}
        description="Here's what's happening across your content pipeline this week."
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={fetchDashboardStats}
              disabled={isLoading}
              className="gap-1.5"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} />
              Sync
            </Button>
            <Button variant="outline" asChild>
              <Link href="/upload">
                <UploadCloud className="h-4 w-4" /> Upload
              </Link>
            </Button>
            <Button asChild>
              <Link href="/generate">
                <Sparkles className="h-4 w-4" /> Generate
              </Link>
            </Button>
          </div>
        }
      />

      {/* Primary Metrics (Real DB Data) */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
        <StatCard
          index={0}
          label="Content Generated"
          value={contentCount}
          delta={stats ? `${stats.completed_today} today` : "Live"}
          icon={FileText}
          gradient="bg-primary"
        />
        <StatCard
          index={1}
          label="Videos Generated"
          value={videoCount}
          delta="Verified outputs"
          icon={Clapperboard}
          gradient="bg-accent"
        />
        <StatCard
          index={2}
          label="Images Generated"
          value={imageCount}
          delta="Verified outputs"
          icon={ImageIcon}
          gradient="bg-pink-500"
        />
        <StatCard
          index={3}
          label="Storage Used"
          value={storageStr}
          delta="Stored files"
          icon={HardDrive}
          gradient="bg-blue-500"
        />
        <StatCard
          index={4}
          label="Credits Remaining"
          value={creditsStr}
          delta={stats?.credits_remaining !== null && stats?.credits_remaining !== undefined ? "Active" : "Unmetered"}
          icon={Zap}
          gradient="bg-warning"
        />
      </div>

      {/* Secondary Operational Metrics (Measured Values) */}
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          index={5}
          label="Avg. Processing Time"
          value={avgProcessingTimeStr}
          delta={stats?.avg_processing_time_seconds ? "Completed jobs" : "No jobs"}
          icon={Timer}
          gradient="bg-emerald-500"
        />
        <StatCard
          index={6}
          label="API Latency"
          value={latencyStr}
          delta="Live round-trip"
          icon={Gauge}
          gradient="bg-indigo-500"
        />
        <StatCard
          index={7}
          label="Content Quality Score"
          value={qualityScoreStr}
          delta="Evaluation engine"
          icon={ShieldCheck}
          gradient="bg-fuchsia-500"
        />
      </div>

      {/* Charts Section */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ContentAreaChart
            data={weeklyData}
            title="Content Generated This Week"
            description="Total AI outputs produced, by day"
          />
        </div>
        <ContentDonutChart
          data={platformSplit}
          title="Output by Platform"
          description="Share of generated content"
          centerLabel={totalPlatformItems.toLocaleString()}
        />
      </div>

      {/* Recent Activity and Quick Actions */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ActivityFeed />
        </div>
        <Card className="flex flex-col justify-between overflow-hidden">
          <CardHeader>
            <CardTitle>Quick actions</CardTitle>
            <CardDescription>Jump straight into your next piece of content</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Link
              href="/upload"
              className="flex items-center justify-between rounded-lg border border-border p-3.5 transition-colors hover:bg-secondary"
            >
              <span className="flex items-center gap-2.5 text-sm font-medium">
                <UploadCloud className="h-4 w-4 text-primary" /> Upload new content
              </span>
              <Plus className="h-4 w-4 text-muted-foreground" />
            </Link>
            <Link
              href="/ai-video"
              className="flex items-center justify-between rounded-lg border border-border p-3.5 transition-colors hover:bg-secondary"
            >
              <span className="flex items-center gap-2.5 text-sm font-medium">
                <Clapperboard className="h-4 w-4 text-accent" /> Generate AI video
              </span>
              <Badge variant="gradient">New</Badge>
            </Link>
            <Link
              href="/templates"
              className="flex items-center justify-between rounded-lg border border-border p-3.5 transition-colors hover:bg-secondary"
            >
              <span className="flex items-center gap-2.5 text-sm font-medium">
                <Sparkles className="h-4 w-4 text-warning" /> Browse templates
              </span>
              <Plus className="h-4 w-4 text-muted-foreground" />
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
