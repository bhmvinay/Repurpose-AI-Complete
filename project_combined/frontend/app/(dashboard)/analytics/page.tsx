"use client";
import { useEffect, useState, useCallback } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { StatCard } from "@/components/dashboard/stat-card";
import {
  ContentBarChart,
  ContentLineChart,
  ContentPieChart,
  ContentDonutChart,
} from "@/components/dashboard/charts";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  FileText,
  Clapperboard,
  ImageIcon,
  Sparkles,
  RefreshCw,
  Share2,
  AlertCircle,
  ExternalLink,
} from "lucide-react";
import Link from "next/link";
import { analyticsApi } from "@/lib/api";

interface AnalyticsData {
  date_range: string;
  total_content_period: number;
  videos_count_period: number;
  images_count_period: number;
  text_count_period: number;
  social_platforms_connected: boolean;
  social_analytics_message: string;
  content_volume: Array<{ name: string; value: number }>;
  uploads_vs_published: Array<{ name: string; uploads: number; published: number }>;
  content_type_breakdown: Array<{ name: string; value: number }>;
  platform_performance: Array<{ name: string; value: number }>;
}

export default function AnalyticsPage() {
  const [range, setRange] = useState("30d");
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const fetchAnalytics = useCallback(async (selectedRange: string) => {
    setIsLoading(true);
    try {
      const res = await analyticsApi.overview(selectedRange);
      if (res.data?.data) {
        setData(res.data.data);
      }
    } catch (err) {
      console.error("Failed to load real analytics data:", err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAnalytics(range);

    const handleFocus = () => {
      fetchAnalytics(range);
    };

    window.addEventListener("focus", handleFocus);
    return () => {
      window.removeEventListener("focus", handleFocus);
    };
  }, [range, fetchAnalytics]);

  const rangeLabel =
    range === "7d" ? "last 7 days" : range === "90d" ? "last 90 days" : "last 30 days";

  // Content Volume Data
  const volumeData = data?.content_volume && data.content_volume.length > 0
    ? data.content_volume
    : [{ name: "No data", value: 0 }];

  // Uploads vs Published Data
  const uploadsData = data?.uploads_vs_published && data.uploads_vs_published.length > 0
    ? data.uploads_vs_published
    : [
        { name: "Week 1", uploads: 0, published: 0 },
        { name: "Week 2", uploads: 0, published: 0 },
        { name: "Week 3", uploads: 0, published: 0 },
        { name: "Week 4", uploads: 0, published: 0 },
      ];

  // Content Type Breakdown
  const typeBreakdown = data?.content_type_breakdown && data.content_type_breakdown.some((t) => t.value > 0)
    ? data.content_type_breakdown
    : [
        { name: "Video", value: 0 },
        { name: "Image", value: 0 },
        { name: "Text", value: 0 },
      ];

  return (
    <div>
      <PageHeader
        eyebrow="Analytics"
        title="Performance analytics"
        description={`Track verified content output and platform pipeline metrics for the ${rangeLabel}.`}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => fetchAnalytics(range)}
              disabled={isLoading}
              className="gap-1.5"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
            <Select value={range} onValueChange={setRange}>
              <SelectTrigger className="w-36">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="7d">Last 7 days</SelectItem>
                <SelectItem value="30d">Last 30 days</SelectItem>
                <SelectItem value="90d">Last 90 days</SelectItem>
              </SelectContent>
            </Select>
          </div>
        }
      />

      {/* 4 Stat Cards: Real Verified Counts in Period (No Fabricated Reach/Shares) */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard
          index={0}
          label="Content Created"
          value={(data?.total_content_period ?? 0).toLocaleString()}
          delta={rangeLabel}
          icon={FileText}
          gradient="bg-primary"
        />
        <StatCard
          index={1}
          label="Videos Generated"
          value={(data?.videos_count_period ?? 0).toLocaleString()}
          delta="Verified AI videos"
          icon={Clapperboard}
          gradient="bg-accent"
        />
        <StatCard
          index={2}
          label="Images Generated"
          value={(data?.images_count_period ?? 0).toLocaleString()}
          delta="Verified AI images"
          icon={ImageIcon}
          gradient="bg-pink-500"
        />
        <StatCard
          index={3}
          label="Text & Scripts"
          value={(data?.text_count_period ?? 0).toLocaleString()}
          delta="Repurposed suites"
          icon={Sparkles}
          gradient="bg-blue-500"
        />
      </div>

      {/* First Row of Charts: Content Volume & Uploads vs Published */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ContentBarChart
          data={volumeData}
          title="Content Volume"
          description={`Total verified pieces generated in ${rangeLabel}`}
        />
        <ContentLineChart
          data={uploadsData}
          title="Uploads vs. Published"
          description="Uploaded media vs. live published content"
        />
      </div>

      {/* Second Row of Charts: Content Type Share & Platform Performance */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ContentPieChart
          data={typeBreakdown}
          title="Content Type Breakdown"
          description="Verified distribution of video, image, and text outputs"
        />

        {/* Platform Performance: Real Social Connection State */}
        {data?.social_platforms_connected && data.platform_performance.length > 0 ? (
          <ContentDonutChart
            data={data.platform_performance}
            title="Platform Performance"
            description="Verified platform metrics"
            centerLabel={(data?.total_content_period ?? 0).toLocaleString()}
          />
        ) : (
          <Card className="flex flex-col justify-between">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Share2 className="h-4 w-4 text-primary" />
                Platform Performance
              </CardTitle>
              <CardDescription>Social reach, engagement, and audience metrics</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-1 flex-col items-center justify-center py-8 text-center">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                <AlertCircle className="h-6 w-6" />
              </div>
              <h4 className="text-sm font-semibold text-foreground">
                Connect a platform to view performance analytics
              </h4>
              <p className="mt-1.5 max-w-sm text-xs text-muted-foreground leading-relaxed">
                Connect your YouTube, Instagram, TikTok, or LinkedIn accounts to sync real views,
                engagement rates, watch time, and audience reach.
              </p>
              <Button asChild size="sm" variant="default" className="mt-5 gap-1.5">
                <Link href="/settings">
                  Connect Platforms <ExternalLink className="h-3.5 w-3.5" />
                </Link>
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
