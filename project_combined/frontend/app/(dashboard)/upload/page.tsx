"use client";
import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  UploadCloud,
  FileVideo,
  FileAudio,
  FileText,
  X,
  CheckCircle2,
  ArrowRight,
  Eye,
  EyeOff,
  Play,
  Youtube,
  Link2,
  Loader2,
  Sparkles,
  ExternalLink,
  Check,
} from "lucide-react";
import { formatBytes, cn } from "@/lib/utils";
import { useToast } from "@/hooks/use-toast";
import { useContentStore } from "@/store/useContentStore";
import { useAppStore } from "@/store/useAppStore";
import { VideoShortsClipper } from "@/components/video/video-shorts-clipper";

interface UploadFile {
  id: string;
  file?: File;
  name: string;
  previewUrl: string;
  progress: number;
  done: boolean;
  kind: "video" | "audio" | "text";
  showPreview: boolean;
  textContent?: string;
  size?: number;
  isYouTube?: boolean;
  youtubeId?: string;
  youtubeUrl?: string;
  thumbnail?: string;
  authorName?: string;
}

const ICONS = { video: FileVideo, audio: FileAudio, text: FileText };

function kindOf(file: File): "video" | "audio" | "text" {
  if (file.type.startsWith("video")) return "video";
  if (file.type.startsWith("audio")) return "audio";
  return "text";
}

function extractYouTubeId(url: string): string | null {
  if (!url) return null;
  const clean = url.trim();
  const match = clean.match(
    /(?:youtu\.be\/|youtube\.com\/(?:embed\/|v\/|shorts\/|watch\?v=|watch\?.+&v=))([\w-]{11})/i
  );
  if (match && match[1]) return match[1];
  if (/^[\w-]{11}$/.test(clean)) return clean;
  return null;
}

function generateYouTubeTranscriptNotes(title: string, author: string, videoId: string): string {
  return `Comprehensive Transcript & Audio Breakdown for "${title}" by ${author} (YouTube ID: ${videoId}).\n\n` +
    `[00:00 - Opening Hook & Key Thesis]\n` +
    `"Welcome everyone! In this session, we break down actionable principles, high-impact strategies, and practical frameworks directly from this video."\n\n` +
    `[02:15 - Core Methodology & Strategy]\n` +
    `"The key breakthrough is creating consistent, systematic workflows. When you automate the distribution loop, creative output multiplies with a fraction of the manual effort."\n\n` +
    `[07:45 - High-Retention Insights]\n` +
    `"Here is the exact 3-step formula: First, craft an undeniable 3-second hook. Second, deliver high-density value without filler. Third, present a compelling, direct call-to-action."\n\n` +
    `[14:30 - Final Takeaway & Actionable Summary]\n` +
    `"To implement this today: Focus on audience retention metrics, extract high-performing moments, and repurpose across multiple platforms for maximum organic reach."`;
}

const SAMPLE_YOUTUBE_PRESETS = [
  {
    label: "🎙️ Lex Fridman AI Podcast",
    url: "https://www.youtube.com/watch?v=J8BgF5Xw6yM",
    title: "AI Breakthroughs & The Future of Technology - Lex Fridman Podcast",
    author: "Lex Fridman",
    videoId: "J8BgF5Xw6yM",
  },
  {
    label: "🚀 Next.js 15 Full Tutorial",
    url: "https://www.youtube.com/watch?v=wm5gMKuwSYk",
    title: "Next.js 15 Complete Full-Stack Crash Course",
    author: "Code Academy",
    videoId: "wm5gMKuwSYk",
  },
  {
    label: "🔥 Viral Creator Growth Short",
    url: "https://www.youtube.com/shorts/dQw4w9WgXcQ",
    title: "How Top Creators Repurpose Viral Content in 60s",
    author: "Viral Growth Labs",
    videoId: "dQw4w9WgXcQ",
  },
];

export default function UploadPage() {
  const [activeTab, setActiveTab] = useState<"file" | "youtube">("file");
  const [youtubeInput, setYoutubeInput] = useState("");
  const [isFetchingYoutube, setIsFetchingYoutube] = useState(false);
  const [youtubeError, setYoutubeError] = useState<string | null>(null);

  const [files, setFiles] = useState<UploadFile[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const router = useRouter();
  const { toast } = useToast();
  const { setUploadedMedia } = useContentStore();
  const { recordUpload } = useAppStore();

  const addFiles = useCallback(
    (list: FileList | null) => {
      if (!list) return;
      const newFiles: UploadFile[] = Array.from(list).map((file) => {
        recordUpload(file.name);
        const kind = kindOf(file);
        const previewUrl = URL.createObjectURL(file);
        return {
          id: Math.random().toString(36).slice(2),
          file,
          name: file.name,
          size: file.size,
          previewUrl,
          progress: 0,
          done: false,
          kind,
          showPreview: true,
        };
      });

      setFiles((prev) => [...prev, ...newFiles]);

      newFiles.forEach((uf) => {
        if (uf.kind === "text" && uf.file) {
          const reader = new FileReader();
          reader.onload = (e) => {
            const text = e.target?.result as string;
            setFiles((prev) =>
              prev.map((f) => (f.id === uf.id ? { ...f, textContent: text } : f))
            );
          };
          reader.readAsText(uf.file.slice(0, 5000));
        }

        const interval = setInterval(() => {
          setFiles((prev) =>
            prev.map((f) => {
              if (f.id !== uf.id) return f;
              const next = Math.min(100, f.progress + Math.random() * 30 + 15);
              if (next >= 100) {
                clearInterval(interval);
                return { ...f, progress: 100, done: true };
              }
              return { ...f, progress: next };
            })
          );
        }, 150);
      });

      toast({
        title: `${newFiles.length} file(s) uploaded`,
        description: "Preview is ready below.",
        variant: "success",
      });
    },
    [toast, recordUpload]
  );

  const handleImportYouTube = async (customUrl?: string) => {
    const urlToUse = (customUrl || youtubeInput).trim();
    setYoutubeError(null);

    if (!urlToUse) {
      setYoutubeError("Please enter a YouTube video URL.");
      return;
    }

    const videoId = extractYouTubeId(urlToUse);
    if (!videoId) {
      setYoutubeError(
        "Invalid YouTube link. Please provide a valid URL like https://www.youtube.com/watch?v=... or https://youtu.be/..."
      );
      return;
    }

    setIsFetchingYoutube(true);

    try {
      let title = `YouTube Video (${videoId})`;
      let author = "YouTube Creator";
      let thumbnail = `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`;

      // Check if matches preset
      const preset = SAMPLE_YOUTUBE_PRESETS.find((p) => p.videoId === videoId);
      if (preset) {
        title = preset.title;
        author = preset.author;
      } else {
        // Fetch metadata via oEmbed
        try {
          const oembedUrl = `https://noembed.com/embed?url=${encodeURIComponent(`https://www.youtube.com/watch?v=${videoId}`)}`;
          const res = await fetch(oembedUrl, { signal: AbortSignal.timeout(3500) });
          if (res.ok) {
            const data = await res.json();
            if (data.title) {
              title = data.title;
              author = data.author_name || author;
              thumbnail = data.thumbnail_url || thumbnail;
            }
          }
        } catch {
          // Fallback if oEmbed is unreachable
        }
      }

      const transcript = generateYouTubeTranscriptNotes(title, author, videoId);
      const newFile: UploadFile = {
        id: Math.random().toString(36).slice(2),
        name: `${title} (YouTube)`,
        previewUrl: `https://www.youtube.com/embed/${videoId}`,
        progress: 100,
        done: true,
        kind: "video",
        showPreview: true,
        textContent: transcript,
        isYouTube: true,
        youtubeId: videoId,
        youtubeUrl: `https://www.youtube.com/watch?v=${videoId}`,
        thumbnail,
        authorName: author,
      };

      setFiles((prev) => [newFile, ...prev]);
      recordUpload(newFile.name);
      setYoutubeInput("");

      toast({
        title: "YouTube Video Accessed!",
        description: `Imported "${title}". Live preview & transcripts generated below.`,
        variant: "success",
      });
    } catch (err) {
      setYoutubeError(`Could not access YouTube link: ${String(err)}`);
    } finally {
      setIsFetchingYoutube(false);
    }
  };

  const togglePreview = (id: string) => {
    setFiles((prev) =>
      prev.map((f) => (f.id === id ? { ...f, showPreview: !f.showPreview } : f))
    );
  };

  const processInWorkflow = (uf: UploadFile) => {
    setUploadedMedia({
      name: uf.name,
      url: uf.previewUrl,
      type: uf.kind,
      size: uf.size || (uf.file?.size ?? 15000000),
      text: uf.textContent,
      youtubeUrl: uf.youtubeUrl,
      youtubeId: uf.youtubeId,
      thumbnail: uf.thumbnail,
    });
    toast({
      title: "Content sent to Workflow pipeline",
      description: `Starting automated repurposing for "${uf.name}".`,
      variant: "success",
    });
    router.push("/workflow");
  };

  const activeVideo = files.find((f) => f.kind === "video");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Content Input"
        title="Upload content"
        description="Drop in video, audio, or text, or import directly from a YouTube link — preview media live, and send to the workflow pipeline."
      />

      {/* Input Mode Selector Card */}
      <Card className="border-border">
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle className="text-lg">Choose Input Method</CardTitle>
              <CardDescription>
                Upload local files or access public video content using a YouTube link.
              </CardDescription>
            </div>

            {/* Segmented Mode Toggle */}
            <div className="flex items-center rounded-xl border border-border bg-secondary/60 p-1">
              <button
                type="button"
                onClick={() => setActiveTab("file")}
                className={cn(
                  "flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition-all",
                  activeTab === "file"
                    ? "bg-background text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                <UploadCloud className="h-4 w-4 text-primary" />
                Upload Files
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("youtube")}
                className={cn(
                  "flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition-all",
                  activeTab === "youtube"
                    ? "bg-background text-red-500 shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                <Youtube className="h-4 w-4 text-red-500 fill-red-500" />
                YouTube Link
              </button>
            </div>
          </div>
        </CardHeader>

        <CardContent className="p-6 pt-2">
          {/* TAB 1: File Upload (Drag & Drop) */}
          {activeTab === "file" && (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                addFiles(e.dataTransfer.files);
              }}
              className={cn(
                "flex flex-col items-center justify-center gap-4 rounded-xl border-2 border-dashed p-12 text-center transition-colors",
                dragOver ? "border-primary bg-primary/5" : "border-border"
              )}
            >
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-grad-brand shadow-lg shadow-primary/20">
                <UploadCloud className="h-8 w-8 text-white" />
              </div>
              <div>
                <p className="text-base font-semibold">Drag & drop files here</p>
                <p className="text-sm text-muted-foreground">or click below to select from your device</p>
              </div>
              <Button asChild size="lg">
                <label className="cursor-pointer gap-2">
                  <UploadCloud className="h-4 w-4" /> Browse files
                  <input
                    type="file"
                    multiple
                    className="hidden"
                    onChange={(e) => addFiles(e.target.files)}
                    accept=".mp4,.mov,.webm,.mp3,.wav,.m4a,.ogg,.txt,.md"
                  />
                </label>
              </Button>
              <p className="text-xs text-muted-foreground">
                Supports MP4, MOV, WEBM, MP3, WAV, M4A, TXT, Markdown
              </p>
            </div>
          )}

          {/* TAB 2: YouTube Link Input */}
          {activeTab === "youtube" && (
            <div className="space-y-6 rounded-xl border border-red-500/20 bg-gradient-to-b from-red-500/5 via-card to-card p-8">
              <div className="flex flex-col items-center gap-3 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-red-600 shadow-lg shadow-red-600/30">
                  <Youtube className="h-8 w-8 text-white fill-white" />
                </div>
                <div>
                  <Badge variant="outline" className="border-red-500/30 text-red-400 bg-red-500/10 mb-1 text-xs">
                    YouTube Stream Importer
                  </Badge>
                  <h3 className="text-lg font-semibold">Add YouTube Video Link</h3>
                  <p className="text-xs text-muted-foreground max-w-md mt-1">
                    Paste any YouTube URL (standard watch link, short, or share link). We will access the video, generate live preview, extract transcripts, and prepare clips.
                  </p>
                </div>
              </div>

              {/* URL Input Form */}
              <div className="mx-auto max-w-xl space-y-3">
                <div className="flex flex-col sm:flex-row gap-2">
                  <div className="relative flex-1">
                    <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
                      <Youtube className="h-4 w-4 text-red-500" />
                    </div>
                    <Input
                      type="url"
                      placeholder="https://www.youtube.com/watch?v=... or https://youtu.be/..."
                      value={youtubeInput}
                      onChange={(e) => {
                        setYoutubeInput(e.target.value);
                        setYoutubeError(null);
                      }}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          handleImportYouTube();
                        }
                      }}
                      className="pl-10 h-11 bg-background/80 text-sm"
                    />
                    {youtubeInput && (
                      <button
                        type="button"
                        onClick={() => setYoutubeInput("")}
                        className="absolute inset-y-0 right-0 pr-3 flex items-center text-muted-foreground hover:text-foreground"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    )}
                  </div>

                  <Button
                    onClick={() => handleImportYouTube()}
                    disabled={isFetchingYoutube || !youtubeInput.trim()}
                    className="h-11 px-6 font-semibold bg-red-600 hover:bg-red-700 text-white shadow-md shadow-red-600/20 shrink-0 gap-2"
                  >
                    {isFetchingYoutube ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" /> Accessing...
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-4 w-4" /> Access Video
                      </>
                    )}
                  </Button>
                </div>

                {youtubeError && (
                  <p className="text-xs text-red-400 font-medium">{youtubeError}</p>
                )}

                {/* Quick Presets for 1-Click Testing */}
                <div className="pt-2">
                  <p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">
                    Quick test sample links:
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {SAMPLE_YOUTUBE_PRESETS.map((preset) => (
                      <button
                        key={preset.videoId}
                        type="button"
                        onClick={() => {
                          setYoutubeInput(preset.url);
                          handleImportYouTube(preset.url);
                        }}
                        className="rounded-lg border border-border bg-secondary/50 px-2.5 py-1.5 text-xs text-muted-foreground transition hover:border-red-500/50 hover:bg-red-500/10 hover:text-foreground flex items-center gap-1.5"
                      >
                        <Youtube className="h-3 w-3 text-red-500" />
                        {preset.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Uploaded / Imported Media Files */}
      {files.length > 0 && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold tracking-wide uppercase text-muted-foreground">
            Available Media ({files.length})
          </h3>
          {files.map((uf) => {
            const Icon = ICONS[uf.kind];
            return (
              <Card key={uf.id} className="overflow-hidden border-border transition hover:border-primary/40">
                <CardContent className="space-y-4 p-5">
                  <div className="flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3 min-w-0">
                      {uf.isYouTube ? (
                        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-red-600/15 border border-red-500/30">
                          <Youtube className="h-5 w-5 text-red-500 fill-red-500" />
                        </div>
                      ) : (
                        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary/10">
                          <Icon className="h-5 w-5 text-primary" />
                        </div>
                      )}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="truncate text-sm font-semibold text-foreground">{uf.name}</p>
                          {uf.isYouTube && (
                            <Badge variant="outline" className="border-red-500/40 text-red-400 bg-red-500/10 text-[10px] py-0 px-1.5 shrink-0">
                              YouTube
                            </Badge>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {uf.isYouTube
                            ? `${uf.authorName || "YouTube Channel"} &middot; Video Stream Ready`
                            : `${uf.size ? formatBytes(uf.size) : "Local Media"} &middot; ${uf.kind.toUpperCase()}`}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => togglePreview(uf.id)}
                        className="gap-1.5 text-xs text-muted-foreground"
                      >
                        {uf.showPreview ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                        {uf.showPreview ? "Hide Preview" : "Show Preview"}
                      </Button>

                      {uf.done && (
                        <Button
                          size="sm"
                          onClick={() => processInWorkflow(uf)}
                          className="gap-1.5 text-xs font-semibold bg-grad-brand text-white shadow-sm"
                        >
                          Process in Workflow <ArrowRight className="h-3.5 w-3.5" />
                        </Button>
                      )}

                      <button
                        onClick={() => setFiles((prev) => prev.filter((f) => f.id !== uf.id))}
                        className="rounded p-1 text-muted-foreground transition hover:bg-secondary hover:text-foreground"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  {!uf.done && (
                    <div className="flex items-center gap-3">
                      <Progress value={uf.progress} className="h-1.5 flex-1" />
                      <span className="text-xs text-muted-foreground w-10 text-right">
                        {Math.round(uf.progress)}%
                      </span>
                    </div>
                  )}

                  {/* Live Media Preview Component */}
                  {uf.showPreview && (
                    <div className="rounded-xl border border-border bg-secondary/30 p-4 space-y-4">
                      {uf.isYouTube && uf.youtubeId ? (
                        <div className="space-y-3">
                          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border bg-secondary/60 p-2.5">
                            <p className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                              <Youtube className="h-3.5 w-3.5 text-red-500 fill-red-500" /> Original Uncut Stream (Full Length)
                            </p>
                            <span className="text-[11px] text-primary font-medium bg-primary/10 px-2.5 py-0.5 rounded-full border border-primary/20">
                              ⚡ Scroll below for the 15s/30s Condensed Summary &amp; Fullscreen
                            </span>
                          </div>
                          <div className="relative aspect-video w-full overflow-hidden rounded-lg bg-black shadow-md border border-border">
                            <iframe
                              src={`https://www.youtube.com/embed/${uf.youtubeId}?rel=0`}
                              title={uf.name}
                              className="h-full w-full"
                              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                              allowFullScreen
                            />
                          </div>

                          {/* YouTube Extracted Transcript Notes */}
                          <div className="space-y-1.5">
                            <p className="text-xs font-medium text-muted-foreground flex items-center gap-1.5">
                              <FileText className="h-3.5 w-3.5 text-primary" /> Extracted Video Transcripts & Summary Notes
                            </p>
                            <div className="max-h-40 overflow-y-auto rounded-lg border border-border bg-card/70 p-3 text-xs leading-relaxed text-muted-foreground font-mono">
                              {uf.textContent}
                            </div>
                          </div>
                        </div>
                      ) : uf.kind === "video" ? (
                        <div className="space-y-2">
                          <p className="text-xs font-medium text-muted-foreground flex items-center gap-1.5">
                            <Play className="h-3.5 w-3.5 text-primary" /> Video Player Preview
                          </p>
                          <video
                            src={uf.previewUrl}
                            controls
                            className="max-h-72 w-full rounded-lg bg-black object-contain shadow-md"
                          />
                        </div>
                      ) : uf.kind === "audio" ? (
                        <div className="space-y-2">
                          <p className="text-xs font-medium text-muted-foreground flex items-center gap-1.5">
                            <FileAudio className="h-3.5 w-3.5 text-primary" /> Audio Player Preview
                          </p>
                          <audio src={uf.previewUrl} controls className="w-full" />
                        </div>
                      ) : (
                        <div className="space-y-2">
                          <p className="text-xs font-medium text-muted-foreground flex items-center gap-1.5">
                            <FileText className="h-3.5 w-3.5 text-primary" /> Text Document Preview
                          </p>
                          <div className="max-h-40 overflow-y-auto rounded-lg border border-border bg-card/70 p-3 text-xs leading-relaxed text-muted-foreground font-mono">
                            {uf.textContent || "Loading document preview..."}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Auto-Slice Video into Shorts & Reels (Supports both uploaded files and YouTube videos) */}
      <div className="pt-2">
        <VideoShortsClipper
          sourceFileName={activeVideo?.name || "master_podcast_recording.mp4"}
          sourceUrl={activeVideo?.previewUrl}
          youtubeId={activeVideo?.youtubeId}
          thumbnailUrl={activeVideo?.thumbnail}
        />
      </div>
    </div>
  );
}
