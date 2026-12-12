"use client";

import { useState, useRef, useEffect, useCallback, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useToast } from "@/hooks/use-toast";
import { useAppStore } from "@/store/useAppStore";
import { contentApi } from "@/lib/api";
import {
  Video as VideoIcon,
  Sparkles,
  Download,
  RefreshCw,
  Play,
  Clock,
  Zap,
  Info,
  Film,
  AlertCircle,
  Eye,
  CheckCircle2,
  AlertTriangle,
  Layers,
  Wand2,
} from "lucide-react";

interface GeneratedVideo {
  id: string;
  url: string;
  thumbnailUrl?: string;
  prompt: string;
  durationSeconds: number;
  aspectRatio: string;
  modelUsed: string;
  isGenuineGenerative: boolean;
  disclosure?: string;
  provider?: string;
  createdAt?: string;
}

const BACKEND_BASE = process.env.NEXT_PUBLIC_API_URL?.replace(/\/api\/v1\/?$/, "") || "http://localhost:8000";

function resolveMediaUrl(path: string | null | undefined): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${BACKEND_BASE}${path.startsWith("/") ? "" : "/"}${path}`;
}

const SAMPLE_PROMPTS = [
  "A majestic golden eagle soaring over snow-capped mountains at sunrise with cinematic sunlight.",
  "Futuristic cyberpunk city with flying vehicles and glowing holographic neon billboards in the rain.",
  "A high-speed red sports car drifting smoothly along a winding coastal cliff highway at golden hour.",
  "Crystal clear turquoise ocean waves crashing on a pristine tropical island shore at sunset.",
];

function AiVideoStudio() {
  const searchParams = useSearchParams();
  const { toast } = useToast();
  const { recordVideoGeneration } = useAppStore();

  const [generationMode, setGenerationMode] = useState<"text_to_video" | "image_motion">("text_to_video");
  const [prompt, setPrompt] = useState<string>(
    "A majestic golden eagle soaring over snow-capped mountains at sunrise with cinematic sunlight."
  );
  const [ratio, setRatio] = useState<"16:9" | "9:16" | "1:1">("16:9");
  const [duration, setDuration] = useState<number>(6);

  const [loading, setLoading] = useState<boolean>(false);
  const [renderProgress, setRenderProgress] = useState<number>(0);
  const [statusMessage, setStatusMessage] = useState<string>("");
  const [generationError, setGenerationError] = useState<string | null>(null);
  const [currentVideo, setCurrentVideo] = useState<GeneratedVideo | null>(null);
  const [history, setHistory] = useState<GeneratedVideo[]>([]);
  const [quota, setQuota] = useState<{
    videos_used: number;
    videos_limit: number;
    videos_remaining: number;
    active_video_mode: string;
    replicate_configured: boolean;
    bytez_configured?: boolean;
  } | null>(null);

  const [selectedKeyframe, setSelectedKeyframe] = useState<string | null>(null);

  // Sync incoming search query prompt if navigated from workflow
  useEffect(() => {
    const qPrompt = searchParams.get("prompt");
    if (qPrompt && qPrompt.trim()) {
      setPrompt(qPrompt.trim());
    }
    const qKeyframe = searchParams.get("keyframe");
    if (qKeyframe && qKeyframe.trim()) {
      setSelectedKeyframe(qKeyframe.trim());
      setGenerationMode("image_motion");
    }
  }, [searchParams]);

  // Adjust duration default when mode changes
  const handleModeChange = (mode: "text_to_video" | "image_motion") => {
    setGenerationMode(mode);
    setGenerationError(null);
    if (mode === "text_to_video") {
      setDuration(6);
      if (ratio === "1:1") setRatio("16:9");
    } else {
      setDuration(5);
    }
  };

  // Load quota and past videos on mount
  const loadQuotaAndHistory = useCallback(async () => {
    try {
      const qRes = await contentApi.getQuota();
      if (qRes.data?.data) {
        setQuota(qRes.data.data);
      }
    } catch {
      // Non-blocking in dev
    }

    try {
      const hRes = await contentApi.getGenerationHistory("video", 12);
      const jobs = hRes.data?.data || [];
      const mapped: GeneratedVideo[] = jobs
        .filter((j: any) => j.status === "completed" && j.result_url)
        .map((j: any) => ({
          id: String(j.id),
          url: resolveMediaUrl(j.result_url),
          thumbnailUrl: resolveMediaUrl(j.result_json?.thumbnail_url),
          prompt: j.result_text || j.input_params?.prompt || "AI Video",
          durationSeconds: j.input_params?.duration_seconds || 6,
          aspectRatio: j.input_params?.aspect_ratio || "16:9",
          modelUsed: j.result_json?.model_used || "AI Video",
          isGenuineGenerative: j.result_json?.is_genuine_generative_video ?? false,
          disclosure: j.result_json?.disclosure,
          provider: j.result_json?.provider || "Video Engine",
          createdAt: new Date(j.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        }));
      setHistory(mapped);
      if (mapped.length > 0 && !currentVideo) {
        setCurrentVideo(mapped[0]);
      }
    } catch {
      // Non-blocking
    }
  }, [currentVideo]);

  useEffect(() => {
    loadQuotaAndHistory();
  }, [loadQuotaAndHistory]);

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      toast({
        title: "Prompt is required",
        description: "Please enter what you want to create.",
        variant: "destructive",
      });
      return;
    }

    setGenerationError(null);
    setLoading(true);
    setRenderProgress(10);

    if (generationMode === "text_to_video") {
      setStatusMessage("Step 1/2: Submitting prompt to Replicate (minimax/video-01)...");
    } else {
      setStatusMessage(
        selectedKeyframe
          ? "Step 1/2: Preparing keyframe for camera motion rendering..."
          : "Step 1/2: Synthesizing still image keyframe from prompt..."
      );
    }

    try {
      const res = await contentApi.generateVideo(
        prompt.trim(),
        duration,
        ratio,
        generationMode === "image_motion" ? selectedKeyframe || undefined : undefined,
        generationMode
      );
      const job = res.data?.data;

      if (!job || !job.id) {
        throw new Error("Invalid response from video generation service.");
      }

      setRenderProgress(25);
      if (generationMode === "text_to_video") {
        setStatusMessage("Step 2/2: Generating generative AI video frames (polling Replicate prediction)...");
      } else {
        setStatusMessage("Step 2/2: Rendering camera pan/zoom dynamics via FFmpeg...");
      }

      let finalJob = job;
      if (job.status === "queued" || job.status === "processing") {
        // Polling loop: up to 150 iterations (300 seconds max)
        for (let i = 0; i < 150; i++) {
          await new Promise((r) => setTimeout(r, 2000));
          setRenderProgress((p) => Math.min(95, p + 1));
          const poll = await contentApi.getJob(job.id);
          finalJob = poll.data?.data;
          if (finalJob?.status === "completed" || finalJob?.status === "failed") {
            break;
          }
        }
      }

      if (finalJob.status === "failed" || !finalJob.result_url) {
        throw new Error(finalJob.error_message || "Video generation failed on backend.");
      }

      setRenderProgress(100);

      const isGen = finalJob.result_json?.is_genuine_generative_video ?? false;
      const generated: GeneratedVideo = {
        id: String(finalJob.id),
        url: resolveMediaUrl(finalJob.result_url),
        thumbnailUrl: resolveMediaUrl(finalJob.result_json?.thumbnail_url),
        prompt: prompt.trim(),
        durationSeconds: duration,
        aspectRatio: ratio,
        modelUsed: finalJob.result_json?.model_used || (isGen ? "minimax/video-01" : "FFmpeg Pan/Zoom"),
        isGenuineGenerative: isGen,
        disclosure: finalJob.result_json?.disclosure,
        provider: finalJob.result_json?.provider || (isGen ? "Replicate" : "FFmpeg Engine"),
        createdAt: "Just now",
      };

      setCurrentVideo(generated);
      setHistory((prev) => [generated, ...prev.filter((v) => v.id !== generated.id)]);
      recordVideoGeneration(prompt);

      if (isGen) {
        toast({
          title: "Generative AI Video Created!",
          description: `Synthesized multi-frame diffusion video via ${generated.modelUsed}.`,
          variant: "success",
        });
      } else {
        toast({
          title: "Image Motion Video Created!",
          description: `Synthesized ${duration}s camera motion video via FFmpeg.`,
          variant: "default",
        });
      }

      loadQuotaAndHistory();
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.response?.data?.message || err.message || "Failed to generate video.";
      setGenerationError(String(msg));
      toast({
        title: "Video Generation Error",
        description: String(msg),
        variant: "destructive",
      });
    } finally {
      setLoading(false);
      setRenderProgress(0);
      setStatusMessage("");
    }
  };

  const downloadVideo = (vid: GeneratedVideo) => {
    toast({ title: "Downloading MP4 video...", variant: "success" });
    const a = document.createElement("a");
    a.href = vid.url;
    a.download = `repurpose_video_${vid.id}.mp4`;
    a.target = "_blank";
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="AI Video Studio"
          title="Video Generator"
          description="Create genuine generative AI video or smooth camera motion animations from text prompts."
        />
        <div className="flex items-center gap-2">
          {quota && (
            <Badge variant="outline" className="px-3 py-1.5 border-emerald-500/40 text-emerald-400 bg-emerald-500/10">
              <Zap className="h-3.5 w-3.5 mr-1.5 text-emerald-400" />
              Daily Quota: {quota.videos_remaining} / {quota.videos_limit} Left Today
            </Badge>
          )}
        </div>
      </div>

      {/* Mode Transparency Banner */}
      <div className="rounded-lg border border-border bg-card/60 p-4 space-y-2">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
            <Film className="h-4 w-4 text-primary" />
            <span>Active Video Backend:</span>
            <Badge variant="secondary" className="font-mono text-xs">
              {quota?.active_video_mode || "Replicate (minimax/video-01)"}
            </Badge>
          </div>
          <span className="text-xs text-muted-foreground">Genuine Generative Video & Camera Motion</span>
        </div>
        <p className="text-xs text-muted-foreground/90 leading-relaxed">
          <strong className="text-foreground">Transparency Notice:</strong> <strong>Generative AI Video</strong> synthesizes
          continuous, new frames using the state-of-the-art <code>minimax/video-01</code> diffusion model via Replicate.
          <strong> Image Motion Animation</strong> is an optional local feature that applies camera pan/zoom kinematics over an AI keyframe.
          Animated still images are strictly distinguished and never labeled as generative video.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        {/* Controls Card */}
        <Card className="lg:col-span-2 h-fit border-border">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <VideoIcon className="h-5 w-5 text-primary" /> Video Generator Settings
            </CardTitle>
            <CardDescription>Select your generation engine and specify prompt parameters</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Generation Mode Tabs */}
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-foreground block">Generation Mode</label>
              <div className="grid grid-cols-2 gap-2 p-1 bg-secondary/50 rounded-lg border border-border">
                <button
                  type="button"
                  onClick={() => handleModeChange("text_to_video")}
                  className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-md text-xs font-medium transition-all ${
                    generationMode === "text_to_video"
                      ? "bg-primary text-primary-foreground shadow"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Generative AI Video</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleModeChange("image_motion")}
                  className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-md text-xs font-medium transition-all ${
                    generationMode === "image_motion"
                      ? "bg-primary text-primary-foreground shadow"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <Layers className="h-3.5 w-3.5" />
                  <span>Image Motion</span>
                </button>
              </div>
            </div>

            {/* Mode-specific status / credentials notice */}
            {generationMode === "text_to_video" && !quota?.replicate_configured && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200 space-y-1.5">
                <div className="flex items-center gap-1.5 font-semibold text-amber-300">
                  <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0" />
                  <span>REPLICATE_API_TOKEN Required</span>
                </div>
                <p className="text-[11px] text-amber-200/90 leading-normal">
                  To generate genuine generative AI video with <code>minimax/video-01</code>, add your{" "}
                  <code className="text-white font-mono bg-amber-950/60 px-1 py-0.5 rounded">REPLICATE_API_TOKEN</code> to{" "}
                  <code className="text-white font-mono bg-amber-950/60 px-1 py-0.5 rounded">backend/.env</code>.
                  Or switch to <strong>Image Motion</strong> mode to test camera kinematics without external credentials.
                </p>
              </div>
            )}

            {/* Prompt input */}
            <div>
              <label className="text-xs font-medium text-foreground mb-1.5 block">
                {generationMode === "text_to_video" ? "Generative Video Prompt" : "Scene Description Prompt"}
              </label>
              <Textarea
                rows={4}
                placeholder="e.g. A majestic golden eagle soaring over snow-capped mountains at sunrise, 4k cinematic lighting..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
              />
            </div>

            {/* Keyframe selector (only in Image Motion mode) */}
            {generationMode === "image_motion" && selectedKeyframe && (
              <div className="flex items-center gap-3 p-2.5 rounded-lg border border-primary/30 bg-primary/5 text-xs">
                <img
                  src={resolveMediaUrl(selectedKeyframe)}
                  alt="Selected Keyframe"
                  className="h-10 w-10 object-cover rounded border border-border"
                />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-foreground truncate">Selected Keyframe Image</p>
                  <p className="text-muted-foreground text-[11px]">Direct Ken Burns animation without re-generating still</p>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-7 px-2 text-xs text-muted-foreground hover:text-foreground"
                  onClick={() => setSelectedKeyframe(null)}
                >
                  Remove
                </Button>
              </div>
            )}

            {/* Preset prompts */}
            <div className="space-y-1.5">
              <p className="text-xs font-medium text-muted-foreground">Preset Scenes</p>
              <div className="flex flex-wrap gap-1.5">
                {SAMPLE_PROMPTS.map((p, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setPrompt(p)}
                    className="rounded-full border border-border px-2.5 py-1 text-[11px] text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground text-left truncate max-w-full"
                  >
                    {p.slice(0, 36)}...
                  </button>
                ))}
              </div>
            </div>

            {/* Aspect Ratio and Duration Controls */}
            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">Aspect Ratio</label>
                <div className="grid grid-cols-3 gap-1.5">
                  {(generationMode === "text_to_video" ? (["16:9", "9:16"] as const) : (["16:9", "9:16", "1:1"] as const)).map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setRatio(r)}
                      className={`rounded border py-1.5 text-xs text-center font-medium ${
                        ratio === r
                          ? "border-primary bg-primary/10 text-primary"
                          : "border-border text-muted-foreground hover:bg-secondary"
                      }`}
                    >
                      {r}
                    </button>
                  ))}
                </div>
                {generationMode === "text_to_video" && (
                  <p className="text-[10px] text-muted-foreground mt-1">16:9 (Landscape) or 9:16 (Shorts/Reels)</p>
                )}
              </div>

              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">Duration</label>
                {generationMode === "text_to_video" ? (
                  <div>
                    <div className="rounded border border-primary bg-primary/10 py-1.5 text-xs text-center font-medium text-primary">
                      6s (Standard)
                    </div>
                    <p className="text-[10px] text-muted-foreground mt-1">MiniMax video-01 standard length</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-3 gap-1.5">
                    {[5, 10, 15].map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => setDuration(d)}
                        className={`rounded border py-1.5 text-xs text-center font-medium ${
                          duration === d
                            ? "border-primary bg-primary/10 text-primary"
                            : "border-border text-muted-foreground hover:bg-secondary"
                        }`}
                      >
                        {d}s
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Error display if generation failed */}
            {generationError && (
              <div className="rounded-lg border border-destructive/50 bg-destructive/10 p-3 text-xs text-destructive space-y-1">
                <div className="flex items-center gap-1.5 font-semibold">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>Generation Request Failed</span>
                </div>
                <p className="text-[11px] leading-relaxed text-destructive/90">{generationError}</p>
              </div>
            )}

            {/* Progress indicator */}
            {loading && (
              <div className="space-y-2 pt-2">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Rendering...</span>
                  <span>{renderProgress}%</span>
                </div>
                <Progress value={renderProgress} className="h-2" />
                <p className="text-[11px] text-primary font-medium">{statusMessage}</p>
              </div>
            )}

            {/* Submit button */}
            <Button
              className="w-full gap-2 mt-2"
              onClick={handleGenerate}
              disabled={loading || !prompt.trim()}
            >
              {loading ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  Generating Video Media...
                </>
              ) : generationMode === "text_to_video" ? (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate Generative AI Video (6s MP4)
                </>
              ) : (
                <>
                  <Layers className="h-4 w-4" />
                  Generate Motion Video ({duration}s MP4)
                </>
              )}
            </Button>
          </CardContent>
        </Card>

        {/* Video Player Display Card */}
        <div className="lg:col-span-3 space-y-6">
          <Card className="border-border">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <VideoIcon className="h-5 w-5 text-primary" /> Video Player
                </CardTitle>
                <CardDescription>
                  {currentVideo ? (
                    <span>
                      {currentVideo.modelUsed} • {currentVideo.durationSeconds}s ({currentVideo.aspectRatio})
                    </span>
                  ) : (
                    "Synthesized MP4 video will appear and play here"
                  )}
                </CardDescription>
              </div>
              {currentVideo && (
                <Button size="sm" variant="outline" className="gap-1.5" onClick={() => downloadVideo(currentVideo)}>
                  <Download className="h-4 w-4" /> Download MP4
                </Button>
              )}
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-card/40 aspect-video p-8 text-center">
                  <RefreshCw className="h-10 w-10 text-primary animate-spin mb-4" />
                  <h3 className="font-medium text-foreground text-sm">
                    {generationMode === "text_to_video"
                      ? "Generating Generative AI Video..."
                      : "Synthesizing Camera Motion Video..."}
                  </h3>
                  <p className="text-xs text-muted-foreground mt-1 max-w-sm">
                    {statusMessage || "Encoding video frames and saving MP4 to disk..."}
                  </p>
                </div>
              ) : currentVideo ? (
                <div className="space-y-4">
                  <div className="relative rounded-xl overflow-hidden border border-border bg-black aspect-video flex items-center justify-center">
                    <video
                      key={currentVideo.url}
                      src={currentVideo.url}
                      controls
                      autoPlay
                      loop
                      playsInline
                      className="w-full h-full object-contain rounded-lg"
                    />
                  </div>
                  <div className="p-3.5 bg-secondary/40 rounded-lg border border-border/60 text-xs space-y-2">
                    <div className="flex items-center justify-between font-medium gap-2">
                      <span className="text-foreground truncate max-w-md">"{currentVideo.prompt}"</span>
                      {currentVideo.isGenuineGenerative ? (
                        <Badge className="bg-purple-600/90 hover:bg-purple-600 text-white border-none shrink-0">
                          Genuine Generative AI Video
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="text-amber-400 border-amber-500/40 bg-amber-500/10 shrink-0">
                          Camera Motion (Still Keyframe)
                        </Badge>
                      )}
                    </div>

                    <div className="flex items-center gap-3 text-[11px] text-muted-foreground pt-1 border-t border-border/40">
                      <span><strong>Provider:</strong> {currentVideo.provider || "System"}</span>
                      <span>•</span>
                      <span><strong>Model:</strong> {currentVideo.modelUsed}</span>
                      <span>•</span>
                      <span><strong>Duration:</strong> {currentVideo.durationSeconds}s</span>
                    </div>

                    {currentVideo.disclosure && (
                      <p className="text-[11px] text-muted-foreground flex items-start gap-1.5 pt-1">
                        <Info className="h-3.5 w-3.5 text-primary shrink-0 mt-0.5" />
                        <span>{currentVideo.disclosure}</span>
                      </p>
                    )}
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-card/30 aspect-video p-8 text-center text-muted-foreground">
                  <Film className="h-12 w-12 text-muted-foreground/40 mb-3" />
                  <p className="text-sm font-medium">No video generated yet</p>
                  <p className="text-xs text-muted-foreground/80 mt-1">
                    Select a preset or enter your prompt and click "Generate Video"
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* History Gallery */}
          {history.length > 0 && (
            <Card className="border-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Clock className="h-4 w-4 text-primary" /> Recent Video Generations
                </CardTitle>
                <CardDescription>Click any video to play or download</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {history.map((v) => (
                    <div
                      key={v.id}
                      onClick={() => setCurrentVideo(v)}
                      className={`group relative rounded-lg overflow-hidden border cursor-pointer aspect-video bg-black/40 ${
                        currentVideo?.id === v.id ? "ring-2 ring-primary border-primary" : "border-border hover:border-primary/60"
                      }`}
                    >
                      {v.thumbnailUrl ? (
                        <img src={v.thumbnailUrl} alt={v.prompt} className="w-full h-full object-cover" />
                      ) : (
                        <video src={v.url} className="w-full h-full object-cover" />
                      )}
                      <div className="absolute top-1.5 right-1.5">
                        <span
                          className={`text-[9px] px-1.5 py-0.5 rounded font-medium ${
                            v.isGenuineGenerative ? "bg-purple-600 text-white" : "bg-amber-600/90 text-white"
                          }`}
                        >
                          {v.isGenuineGenerative ? "AI Video" : "Motion"}
                        </span>
                      </div>
                      <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity p-2 flex flex-col justify-between">
                        <Play className="h-6 w-6 text-white self-center my-auto" />
                        <p className="text-[10px] text-white line-clamp-2">{v.prompt}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

export default function AiVideoPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-muted-foreground">Loading AI Video Studio...</div>}>
      <AiVideoStudio />
    </Suspense>
  );
}
