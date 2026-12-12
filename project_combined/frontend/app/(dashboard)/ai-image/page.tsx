"use client";

import { useState, useEffect, useCallback, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import {
  ImageIcon,
  Sparkles,
  Download,
  RefreshCw,
  Eye,
  Camera,
  CheckCircle2,
  Clock,
  Layers,
  Zap,
  Info,
  Film,
  AlertCircle,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { useAppStore } from "@/store/useAppStore";
import { contentApi } from "@/lib/api";

const STYLES = [
  "Photorealistic (8K)",
  "Cinematic 35mm",
  "National Geographic",
  "Studio Portrait",
  "3D Character (Pixar)",
  "Anime / Concept Art",
];

const IMAGE_PRESETS = [
  "Virat Kohli playing cricket in an Indian cricket stadium.",
  "A red sports car driving on a mountain road.",
  "A cute white cat sitting beside a window.",
  "Futuristic astronaut walking on a glowing crystalline alien landscape in ultra-detailed 8K.",
];

interface GeneratedImage {
  id: string;
  url: string;
  prompt: string;
  style?: string;
  provider?: string;
  width?: number;
  height?: number;
  createdAt?: string;
  isFreeTier?: boolean;
}

const BACKEND_BASE = process.env.NEXT_PUBLIC_API_URL?.replace(/\/api\/v1\/?$/, "") || "http://localhost:8000";

function resolveMediaUrl(path: string | null | undefined): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${BACKEND_BASE}${path.startsWith("/") ? "" : "/"}${path}`;
}

function AiImageStudio() {
  const searchParams = useSearchParams();
  const [prompt, setPrompt] = useState("");
  const [negativePrompt, setNegativePrompt] = useState("");
  const [style, setStyle] = useState("");
  const [aspectRatio, setAspectRatio] = useState("16:9");
  const [loading, setLoading] = useState(false);
  const [currentImage, setCurrentImage] = useState<GeneratedImage | null>(null);
  const [history, setHistory] = useState<GeneratedImage[]>([]);
  const [selectedImage, setSelectedImage] = useState<GeneratedImage | null>(null);
  const [errorState, setErrorState] = useState<{ message: string; prompt: string } | null>(null);
  const [quota, setQuota] = useState<{
    images_used: number;
    images_limit: number;
    images_remaining: number;
    active_image_provider: string;
    openai_configured: boolean;
    bytez_configured?: boolean;
    is_paid_provider?: boolean;
  } | null>(null);

  const { recordImageGeneration } = useAppStore();
  const { toast } = useToast();

  // Load quota and past generations on mount
  const loadQuotaAndHistory = useCallback(async () => {
    try {
      const quotaRes = await contentApi.getQuota();
      if (quotaRes.data?.data) {
        setQuota(quotaRes.data.data);
      }
    } catch {
      // Non-blocking in dev
    }

    try {
      const histRes = await contentApi.getGenerationHistory("image", 12);
      const jobs = histRes.data?.data || [];
      const mapped: GeneratedImage[] = jobs
        .filter((j: any) => j.status === "completed" && j.result_url)
        .map((j: any) => ({
          id: String(j.id),
          url: resolveMediaUrl(j.result_url),
          prompt: j.input_params?.prompt || j.result_text || "AI Generated Image",
          provider: j.result_json?.provider || "OpenAI",
          width: j.result_json?.width || 1024,
          height: j.result_json?.height || 720,
          createdAt: new Date(j.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
          isFreeTier: j.result_json?.is_free_tier ?? false,
        }));
      setHistory(mapped);
    } catch {
      // Non-blocking
    }
  }, []);

  useEffect(() => {
    loadQuotaAndHistory();
  }, [loadQuotaAndHistory]);

  useEffect(() => {
    const qPrompt = searchParams.get("prompt");
    if (qPrompt && qPrompt.trim()) {
      setPrompt(qPrompt.trim());
    }
  }, [searchParams]);

  const handleGenerate = async () => {
    const cleanPrompt = prompt.trim();
    if (!cleanPrompt) {
      toast({
        title: "Prompt is required",
        description: "Please enter a descriptive prompt for your image.",
        variant: "destructive",
      });
      return;
    }

    if (loading) return; // Prevent duplicate clicks

    setLoading(true);
    setErrorState(null);

    try {
      // Pass the user's exact prompt to the model (optionally append style only if user selected one)
      const exactPrompt = style ? `${cleanPrompt}, ${style}` : cleanPrompt;

      toast({
        title: "Generating AI Visual...",
        description: `Dispatching exact prompt to ${quota?.active_image_provider || "AI Model"}...`,
      });

      const res = await contentApi.generateImage(exactPrompt, aspectRatio, negativePrompt);
      const job = res.data?.data;

      if (!job || !job.id) {
        throw new Error("Invalid response from generation service.");
      }

      // Poll the job status until completion
      let finalJob = job;
      if (job.status === "queued" || job.status === "processing") {
        for (let i = 0; i < 60; i++) {
          await new Promise((r) => setTimeout(r, 2000));
          const poll = await contentApi.getJob(job.id);
          finalJob = poll.data?.data;
          if (finalJob?.status === "completed" || finalJob?.status === "failed") {
            break;
          }
        }
      }

      if (finalJob.status === "failed" || !finalJob.result_url) {
        throw new Error(finalJob.error_message || "Image generation did not return a valid result. Please try again.");
      }

      const generated: GeneratedImage = {
        id: String(finalJob.id),
        url: resolveMediaUrl(finalJob.result_url),
        prompt: cleanPrompt,
        style: style || undefined,
        provider: finalJob.result_json?.provider || "FLUX.1 Diffusion (Black Forest Labs)",
        width: finalJob.result_json?.width || 1024,
        height: finalJob.result_json?.height || 1024,
        createdAt: "Just now",
        isFreeTier: finalJob.result_json?.is_free_tier ?? true,
      };

      setCurrentImage(generated);
      setHistory((prev) => [generated, ...prev.filter((item) => item.id !== generated.id)]);
      recordImageGeneration(cleanPrompt, 1);

      toast({
        title: "Image Generated Successfully!",
        description: `Synthesized by ${generated.provider} matching your exact prompt.`,
        variant: "success",
      });

      // Refresh quota
      loadQuotaAndHistory();
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.response?.data?.message || err.message || "Failed to generate image.";
      const errorStr = String(msg);
      setErrorState({ message: errorStr, prompt: cleanPrompt });
      toast({
        title: "Image Generation Failed",
        description: errorStr,
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  const downloadImage = async (img: GeneratedImage) => {
    toast({ title: "Downloading image...", variant: "success" });
    try {
      const res = await fetch(img.url);
      const blob = await res.blob();
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `repurpose_ai_${img.id}.png`;
      a.click();
      URL.revokeObjectURL(blobUrl);
    } catch {
      window.open(img.url, "_blank");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="AI Image Studio"
          title="Text-to-Image Generation"
          description="Synthesize high-fidelity visuals directly from your exact prompts with authentic AI media models."
        />
        <div className="flex items-center gap-2">
          {quota && (
            <Badge variant="outline" className="px-3 py-1.5 border-primary/40 text-primary bg-primary/10">
              <Zap className="h-3.5 w-3.5 mr-1.5 text-primary" />
              Daily Limit: {quota.images_remaining} / {quota.images_limit} Remaining Today
            </Badge>
          )}
        </div>
      </div>



      {quota && quota.active_image_provider.includes("Bytez") && !quota.bytez_configured && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3.5 flex items-start gap-3 text-xs text-amber-200">
          <AlertCircle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <strong className="text-amber-300 font-medium">Bytez API Key Missing:</strong> Set <code>BYTEZ_API_KEY</code> in <code>backend/.env</code> to generate images via Bytez.
            Free tier includes a $1 credit allowance refreshed every 4 weeks.
          </div>
        </div>
      )}

      {quota && quota.active_image_provider.includes("OpenAI") && !quota.openai_configured && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3.5 flex items-start gap-3 text-xs text-amber-200">
          <AlertCircle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <strong className="text-amber-300 font-medium">OpenAI API Key Missing:</strong> Set <code>OPENAI_API_KEY</code> in <code>backend/.env</code> to generate images via OpenAI.
            OpenAI API usage requires active platform credits and is billed separately from a ChatGPT subscription.
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        {/* Controls Card */}
        <Card className="lg:col-span-2 h-fit border-border">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Camera className="h-5 w-5 text-primary" /> Prompt & Settings
            </CardTitle>
            <CardDescription>Enter a detailed prompt describing composition, subject, and lighting</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-xs font-medium text-foreground mb-1.5 block">Image Prompt</label>
              <Textarea
                rows={4}
                placeholder="e.g. Virat Kohli playing cricket in an Indian cricket stadium..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
              />
            </div>



            <div className="space-y-1.5">
              <p className="text-xs font-medium text-muted-foreground">Style (Optional)</p>
              <div className="flex flex-wrap gap-2">
                {STYLES.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setStyle(style === s ? "" : s)}
                    className={`rounded-md border px-2.5 py-1 text-xs transition-colors ${
                      style === s
                        ? "border-primary bg-primary text-primary-foreground font-medium"
                        : "border-border text-muted-foreground hover:bg-secondary"
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">Aspect Ratio</label>
                <div className="grid grid-cols-3 gap-1.5">
                  {["16:9", "1:1", "9:16"].map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setAspectRatio(r)}
                      className={`rounded border py-1.5 text-xs text-center font-medium ${
                        aspectRatio === r
                          ? "border-primary bg-primary/10 text-primary"
                          : "border-border text-muted-foreground hover:bg-secondary"
                      }`}
                    >
                      {r}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <Button
              className="w-full gap-2 mt-2"
              onClick={handleGenerate}
              disabled={loading || !prompt.trim()}
            >
              {loading ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  Generating AI Visual...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate Image ({quota?.active_image_provider ? quota.active_image_provider.split(" ")[0] : "AI"})
                </>
              )}
            </Button>
          </CardContent>
        </Card>

        {/* Display Canvas Card */}
        <div className="lg:col-span-3 space-y-6">
          <Card className="border-border">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <ImageIcon className="h-5 w-5 text-primary" /> Generated Visual
                </CardTitle>
                <CardDescription>
                  {currentImage ? (
                    <span>
                      Synthesized via <strong className="text-foreground">{currentImage.provider}</strong> • {currentImage.createdAt}
                    </span>
                  ) : (
                    "Ready to generate visual from your prompt"
                  )}
                </CardDescription>
              </div>
              {currentImage && (
                <div className="flex items-center gap-2">
                  <Link href={`/ai-video?keyframe=${encodeURIComponent(currentImage.url)}&prompt=${encodeURIComponent(currentImage.prompt)}`}>
                    <Button size="sm" variant="outline" className="gap-1.5 border-primary/40 text-primary hover:bg-primary/10">
                      <Film className="h-4 w-4" /> Animate Video
                    </Button>
                  </Link>
                  <Button size="sm" variant="outline" className="gap-1.5" onClick={() => downloadImage(currentImage)}>
                    <Download className="h-4 w-4" /> Download PNG
                  </Button>
                </div>
              )}
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-card/40 aspect-video p-8 text-center">
                  <RefreshCw className="h-10 w-10 text-primary animate-spin mb-4" />
                  <h3 className="font-medium text-foreground text-sm">Synthesizing Prompt with OpenAI...</h3>
                  <p className="text-xs text-muted-foreground mt-1 max-w-sm">
                    Connecting to OpenAI Images API and downloading result to server storage.
                  </p>
                </div>
              ) : errorState ? (
                <div className="flex flex-col items-center justify-center rounded-xl border border-destructive/40 bg-destructive/10 aspect-video p-8 text-center space-y-3">
                  <AlertCircle className="h-10 w-10 text-destructive" />
                  <h3 className="font-semibold text-foreground text-sm">Image Generation Failed</h3>
                  <div className="text-xs text-muted-foreground max-w-lg font-mono bg-card/80 p-3 rounded-lg border border-border text-left break-words">
                    {errorState.message}
                  </div>
                  <p className="text-[11px] text-muted-foreground/80 max-w-md">
                    Prompt attempted: &ldquo;{errorState.prompt}&rdquo;
                  </p>
                  <div className="flex items-center gap-2 pt-1">
                    <Button size="sm" variant="outline" className="gap-1.5" onClick={() => setErrorState(null)}>
                      Dismiss
                    </Button>
                    <Button size="sm" className="gap-1.5" onClick={handleGenerate}>
                      <RefreshCw className="h-3.5 w-3.5" /> Try Again
                    </Button>
                  </div>
                </div>
              ) : currentImage ? (
                <div className="space-y-4">
                  <div
                    className="relative rounded-xl overflow-hidden border border-border bg-black/40 group cursor-pointer"
                    onClick={() => setSelectedImage(currentImage)}
                  >
                    <img
                      src={currentImage.url}
                      alt={currentImage.prompt}
                      className="w-full h-auto object-contain max-h-[460px] mx-auto rounded-lg"
                    />
                    <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-3">
                      <Button size="sm" variant="secondary" className="gap-1.5">
                        <Eye className="h-4 w-4" /> Fullscreen View
                      </Button>
                    </div>
                  </div>
                  <div className="p-3 bg-secondary/40 rounded-lg border border-border/60 text-xs space-y-1">
                    <p className="text-foreground font-medium line-clamp-2">"{currentImage.prompt}"</p>
                    <div className="flex items-center justify-between text-muted-foreground pt-1">
                      <span>Resolution: {currentImage.width}x{currentImage.height}</span>
                      <span className="text-primary font-medium">{currentImage.provider}</span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-card/30 aspect-video p-8 text-center text-muted-foreground">
                  <ImageIcon className="h-12 w-12 text-muted-foreground/40 mb-3" />
                  <p className="text-sm font-medium">No image generated in this session yet</p>
                  <p className="text-xs text-muted-foreground/80 mt-1">
                    Enter your prompt and click &ldquo;Generate Image with OpenAI&rdquo;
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
                  <Clock className="h-4 w-4 text-primary" /> Recent Generations
                </CardTitle>
                <CardDescription>Click any image to view or download</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {history.map((img) => (
                    <div
                      key={img.id}
                      onClick={() => setCurrentImage(img)}
                      className={`group relative rounded-lg overflow-hidden border cursor-pointer aspect-video bg-black/20 ${
                        currentImage?.id === img.id ? "ring-2 ring-primary border-primary" : "border-border hover:border-primary/60"
                      }`}
                    >
                      <img src={img.url} alt={img.prompt} className="w-full h-full object-cover" />
                      <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity p-2 flex flex-col justify-end">
                        <p className="text-[10px] text-white line-clamp-2">{img.prompt}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      {/* Fullscreen Preview Modal */}
      {selectedImage && (
        <div
          className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setSelectedImage(null)}
        >
          <div
            className="relative max-w-4xl max-h-[90vh] bg-card border border-border rounded-xl overflow-hidden p-3"
            onClick={(e) => e.stopPropagation()}
          >
            <img src={selectedImage.url} alt={selectedImage.prompt} className="max-h-[75vh] w-auto mx-auto rounded-lg" />
            <div className="mt-3 flex items-center justify-between gap-4">
              <p className="text-xs text-muted-foreground line-clamp-1">{selectedImage.prompt}</p>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => downloadImage(selectedImage)}>
                  <Download className="h-4 w-4 mr-1.5" /> Download
                </Button>
                <Button size="sm" variant="secondary" onClick={() => setSelectedImage(null)}>
                  Close
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AiImagePage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-muted-foreground">Loading AI Image Studio...</div>}>
      <AiImageStudio />
    </Suspense>
  );
}

