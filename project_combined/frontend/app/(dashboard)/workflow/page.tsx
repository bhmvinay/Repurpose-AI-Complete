"use client";
import { useState } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { useContentGeneration } from "@/hooks/use-content-generation";
import { WORKFLOW_STEPS, useContentStore, type WorkflowStep } from "@/store/useContentStore";
import { generateRepurposedContent } from "@/lib/ai-generator";
import { cn } from "@/lib/utils";
import { useToast } from "@/hooks/use-toast";
import JSZip from "jszip";
import { VideoShortsClipper } from "@/components/video/video-shorts-clipper";
import {
  UploadCloud,
  Mic,
  FileText,
  MessageSquare,
  Hash,
  Send,
  Languages,
  Clapperboard,
  Download,
  Check,
  RefreshCw,
  Play,
  Eye,
  FileAudio,
  FileVideo,
  Copy,
  ExternalLink,
  Youtube,
  Loader2,
  Sparkles,
  X,
} from "lucide-react";
import { Input } from "@/components/ui/input";

const ICONS: Record<string, any> = {
  upload: UploadCloud,
  transcribe: Mic,
  summary: FileText,
  caption: MessageSquare,
  hashtags: Hash,
  social: Send,
  translate: Languages,
  video: Clapperboard,
  export: Download,
};

export default function WorkflowPage() {
  const { activeStep, isProcessing, progress, completedSteps, runStep } = useContentGeneration();
  const {
    fileName,
    fileUrl,
    fileType,
    sourceText,
    generatedContent,
    youtubeId,
    youtubeUrl,
    thumbnail,
    setUploadedMedia,
    setActiveStep,
    setGeneratedContent,
  } = useContentStore();

  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [downloadingZip, setDownloadingZip] = useState(false);
  const [showYoutubeInput, setShowYoutubeInput] = useState(false);
  const [youtubeUrlInput, setYoutubeUrlInput] = useState("");
  const [isImportingYoutube, setIsImportingYoutube] = useState(false);
  const { toast } = useToast();

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    const type = file.type.startsWith("video")
      ? "video"
      : file.type.startsWith("audio")
      ? "audio"
      : "text";

    if (type === "text") {
      const reader = new FileReader();
      reader.onload = (evt) => {
        const text = evt.target?.result as string;
        setUploadedMedia({ name: file.name, url, type, size: file.size, text });
      };
      reader.readAsText(file.slice(0, 10000));
    } else {
      setUploadedMedia({ name: file.name, url, type, size: file.size });
    }

    toast({
      title: "File attached to workflow",
      description: `Ready to transcribe and repurpose "${file.name}".`,
      variant: "success",
    });
  };

  const handleSimulateDemo = () => {
    const demoText =
      "In this episode, we break down how top creators and media companies automate content repurposing. By taking a single long-form video or podcast, AI can extract transcripts, craft viral hooks, write platform-optimized captions, and format social posts for LinkedIn, YouTube, and X in under 60 seconds.";
    setUploadedMedia({
      name: "podcast_ep42_growth_loops.mp3",
      url: null,
      type: "audio",
      size: 14500000,
      text: demoText,
    });
    setGeneratedContent(generateRepurposedContent(demoText));
    toast({ title: "Demo audio loaded", variant: "success" });
  };

  const handleImportWorkflowYouTube = async () => {
    const raw = youtubeUrlInput.trim();
    if (!raw) return;
    const match = raw.match(/(?:youtu\.be\/|youtube\.com\/(?:embed\/|v\/|shorts\/|watch\?v=|watch\?.+&v=))([\w-]{11})/i);
    const videoId = (match && match[1]) || (/^[\w-]{11}$/.test(raw) ? raw : null);
    if (!videoId) {
      toast({
        title: "Invalid YouTube link",
        description: "Please enter a valid YouTube video URL.",
        variant: "destructive",
      });
      return;
    }

    setIsImportingYoutube(true);
    let title = `YouTube Video (${videoId})`;
    let author = "YouTube Creator";
    let thumbnail = `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`;

    try {
      const res = await fetch(`https://noembed.com/embed?url=${encodeURIComponent(`https://www.youtube.com/watch?v=${videoId}`)}`, {
        signal: AbortSignal.timeout(3500),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.title) {
          title = data.title;
          author = data.author_name || author;
          thumbnail = data.thumbnail_url || thumbnail;
        }
      }
    } catch {}

    const transcript =
      `Comprehensive Transcript & Notes for "${title}" by ${author} (YouTube ID: ${videoId}).\n\n` +
      `[00:00 - Introduction & Hook]\n"Welcome back! In this deep dive, we explore core strategic insights, audience engagement frameworks, and actionable creative workflows."\n\n` +
      `[04:20 - Core Breakthrough Strategy]\n"Automate multi-platform publishing across LinkedIn, X, and YouTube with specialized formats to maximize organic reach."\n\n` +
      `[12:10 - Actionable Takeaways]\n"Build scalable content systems using high-density value and structured automated repurposing pipelines."`;

    setUploadedMedia({
      name: `${title} (YouTube)`,
      url: `https://www.youtube.com/embed/${videoId}`,
      type: "video",
      size: 15000000,
      text: transcript,
      youtubeUrl: `https://www.youtube.com/watch?v=${videoId}`,
      youtubeId: videoId,
      thumbnail,
    });
    setGeneratedContent(generateRepurposedContent(transcript));
    setShowYoutubeInput(false);
    setYoutubeUrlInput("");
    setIsImportingYoutube(false);
    toast({
      title: "YouTube Video Attached to Workflow",
      description: `Loaded "${title}". Ready to proceed through the repurposing steps.`,
      variant: "success",
    });
  };

  const ensureContent = () => {
    if (!generatedContent) {
      const text =
        sourceText ||
        "Content repurposing is the practice of taking a single pillar piece of media—such as a podcast, webinar, or YouTube video—and systematically adapting it into multiple high-impact formats across LinkedIn, X, Instagram, and blog channels.";
      const gen = generateRepurposedContent(text);
      setGeneratedContent(gen);
      return gen;
    }
    return generatedContent;
  };

  const handleDownloadBundle = async () => {
    setDownloadingZip(true);
    try {
      const content = ensureContent();
      const zip = new JSZip();

      zip.file(
        "transcript.txt",
        sourceText ||
          "Transcript of recording:\n" +
            "Welcome back. In this session we discuss core audience growth pillars, high-engagement hooks, and automated repurposing."
      );
      zip.file("summary.md", `# Summary & Takeaways\n\n${content.summary.join("\n\n")}`);
      zip.file("captions.txt", content.caption.join("\n\n---\n\n"));
      zip.file("hashtags.txt", content.hashtags.join(" "));
      zip.file(
        "social_posts.json",
        JSON.stringify(
          {
            twitter: content.social[0],
            linkedin: content.social[1],
            youtube: content.social[2],
          },
          null,
          2
        )
      );
      if (content.blog) {
        zip.file("blog_post.md", content.blog);
      }
      zip.file(
        "metadata.json",
        JSON.stringify(
          {
            project: "Repurpose AI",
            source_file: fileName || "input_media",
            exported_at: new Date().toISOString(),
            status: "complete",
          },
          null,
          2
        )
      );

      const blob = await zip.generateAsync({ type: "blob" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(fileName || "repurpose_bundle").replace(/\.[^/.]+$/, "")}_assets.zip`;
      a.click();
      URL.revokeObjectURL(url);

      toast({
        title: "Export bundle downloaded!",
        description: "ZIP file containing transcript, summaries, captions, and posts saved.",
        variant: "success",
      });
    } catch (err) {
      toast({
        title: "Export failed",
        description: String(err),
        variant: "destructive",
      });
    } finally {
      setDownloadingZip(false);
    }
  };

  const content = ensureContent();

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Pipeline"
        title="Content workflow"
        description="Watch a single upload move through transcription, generation, translation, and export."
      />

      {/* Stepper Navigation */}
      <Card className="border-border">
        <CardContent className="overflow-x-auto p-6">
          <div className="flex min-w-max items-center">
            {WORKFLOW_STEPS.map((step, i) => {
              const Icon = ICONS[step.id];
              const done = completedSteps.includes(step.id);
              const active = activeStep === step.id;
              return (
                <div key={step.id} className="flex items-center">
                  <button
                    onClick={() => setActiveStep(step.id)}
                    className="flex flex-col items-center gap-2 text-left group focus:outline-none"
                  >
                    <div
                      className={cn(
                        "flex h-11 w-11 items-center justify-center rounded-full border-2 transition-all",
                        done
                          ? "border-success bg-success text-white"
                          : active
                          ? "border-primary bg-grad-brand text-white shadow-lg shadow-primary/30"
                          : "border-border bg-secondary text-muted-foreground group-hover:border-primary/50"
                      )}
                    >
                      {done ? <Check className="h-5 w-5" /> : <Icon className="h-[18px] w-[18px]" />}
                    </div>
                    <span
                      className={cn(
                        "w-20 text-center text-[11px] font-medium transition-colors",
                        active ? "text-foreground font-semibold" : "text-muted-foreground"
                      )}
                    >
                      {step.label}
                    </span>
                  </button>
                  {i < WORKFLOW_STEPS.length - 1 && (
                    <div
                      className={cn(
                        "mx-1 h-0.5 w-7 sm:w-10 transition-colors",
                        done ? "bg-success" : "bg-border"
                      )}
                    />
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Active Step Workspace */}
      <Card className="border-border">
        <CardContent className="p-8">
          {/* 1. Upload Step */}
          {activeStep === "upload" && (
            <div className="space-y-6">
              <div className="flex flex-col items-center gap-4 text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-grad-brand shadow-lg shadow-primary/20">
                  <UploadCloud className="h-8 w-8 text-white" />
                </div>
                <div>
                  <h3 className="text-xl font-semibold">Upload Source Media</h3>
                  <p className="text-sm text-muted-foreground mt-1">
                    {fileName
                      ? `Active media: "${fileName}"`
                      : "Choose a video, audio, or text file to begin the workflow pipeline."}
                  </p>
                </div>

                <div className="flex flex-wrap items-center justify-center gap-3">
                  <Button asChild size="lg">
                    <label className="cursor-pointer gap-2">
                      <UploadCloud className="h-4 w-4" /> Choose Local File
                      <input
                        type="file"
                        className="hidden"
                        onChange={handleFileUpload}
                        accept=".mp4,.mov,.webm,.mp3,.wav,.m4a,.txt,.md"
                      />
                    </label>
                  </Button>

                  <Button
                    variant={showYoutubeInput ? "default" : "outline"}
                    size="lg"
                    onClick={() => setShowYoutubeInput(!showYoutubeInput)}
                    className="gap-2 border-red-500/30 hover:border-red-500/60 hover:bg-red-500/10"
                  >
                    <Youtube className="h-4 w-4 text-red-500 fill-red-500" />
                    {showYoutubeInput ? "Close YouTube Link" : "Import YouTube Link"}
                  </Button>

                  {!fileName && (
                    <Button variant="outline" size="lg" onClick={handleSimulateDemo}>
                      Use Sample Audio
                    </Button>
                  )}
                </div>

                {/* Inline YouTube Link Input Box */}
                {showYoutubeInput && (
                  <div className="mx-auto max-w-lg w-full rounded-xl border border-red-500/30 bg-card/90 p-4 space-y-3 shadow-lg">
                    <div className="flex items-center gap-2">
                      <Youtube className="h-4 w-4 text-red-500 fill-red-500" />
                      <span className="text-xs font-semibold text-foreground">Import YouTube Video</span>
                    </div>
                    <div className="flex gap-2">
                      <Input
                        type="url"
                        placeholder="Paste YouTube link (e.g. https://youtu.be/...)"
                        value={youtubeUrlInput}
                        onChange={(e) => setYoutubeUrlInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            handleImportWorkflowYouTube();
                          }
                        }}
                        className="h-10 text-xs"
                      />
                      <Button
                        onClick={handleImportWorkflowYouTube}
                        disabled={isImportingYoutube || !youtubeUrlInput.trim()}
                        className="h-10 text-xs px-4 bg-red-600 hover:bg-red-700 text-white shrink-0 gap-1.5"
                      >
                        {isImportingYoutube ? (
                          <>
                            <Loader2 className="h-3.5 w-3.5 animate-spin" /> Loading...
                          </>
                        ) : (
                          <>
                            <Sparkles className="h-3.5 w-3.5" /> Attach
                          </>
                        )}
                      </Button>
                    </div>
                  </div>
                )}
              </div>

              {/* Uploaded Media Live Preview */}
              {fileName && (
                <div className="rounded-xl border border-border bg-secondary/20 p-6 space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      {youtubeId ? (
                        <Youtube className="h-4 w-4 text-red-500 fill-red-500" />
                      ) : (
                        <Eye className="h-4 w-4 text-primary" />
                      )}
                      Media Preview: {fileName}
                    </span>
                    <Badge variant={youtubeId ? "destructive" : "outline"}>
                      {youtubeId ? "YOUTUBE VIDEO" : (fileType?.toUpperCase() || "AUDIO")}
                    </Badge>
                  </div>

                  {youtubeId ? (
                    <div className="space-y-3">
                      <div className="relative aspect-video w-full overflow-hidden rounded-lg bg-black shadow-md border border-border">
                        <iframe
                          src={`https://www.youtube.com/embed/${youtubeId}?rel=0`}
                          title={fileName || "YouTube Video"}
                          className="h-full w-full"
                          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                          allowFullScreen
                        />
                      </div>
                      <div className="rounded-lg border border-border bg-card/60 p-3 text-xs text-muted-foreground font-mono leading-relaxed max-h-36 overflow-y-auto">
                        {sourceText}
                      </div>
                    </div>
                  ) : fileType === "video" && fileUrl ? (
                    <video
                      src={fileUrl}
                      controls
                      className="max-h-80 w-full rounded-lg bg-black object-contain shadow-md"
                    />
                  ) : null}

                  {!youtubeId && fileType === "audio" && (
                    <div className="rounded-lg border border-border bg-card/60 p-4 space-y-3">
                      {fileUrl ? (
                        <audio src={fileUrl} controls className="w-full" />
                      ) : (
                        <div className="flex items-center gap-3 text-sm text-muted-foreground">
                          <FileAudio className="h-5 w-5 text-primary" /> Sample Audio Clip Active (podcast_ep42_growth_loops.mp3)
                        </div>
                      )}
                    </div>
                  )}

                  {!youtubeId && fileType === "text" && (
                    <div className="max-h-48 overflow-y-auto rounded-lg border border-border bg-card/60 p-4 text-xs font-mono text-muted-foreground leading-relaxed whitespace-pre-wrap">
                      {sourceText || "Text document loaded."}
                    </div>
                  )}

                  <div className="pt-2 flex justify-end">
                    <Button onClick={() => runStep("upload")} className="gap-2">
                      Proceed to Speech to Text <Check className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Steps 2-8: Generating & Output Views */}
          {activeStep !== "upload" && activeStep !== "export" && (
            <div className="space-y-6">
              <div className="flex flex-col items-center gap-4 text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-grad-brand shadow-lg shadow-primary/20">
                  {(() => {
                    const Icon = ICONS[activeStep];
                    return <Icon className="h-7 w-7 text-white" />;
                  })()}
                </div>
                <div>
                  <h3 className="text-xl font-semibold">
                    {WORKFLOW_STEPS.find((s) => s.id === activeStep)?.label}
                  </h3>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {fileName ? `Processing "${fileName}"` : "Active step in pipeline"}
                  </p>
                </div>

                {isProcessing ? (
                  <div className="w-full max-w-sm space-y-2">
                    <Progress value={progress} />
                    <p className="text-xs text-muted-foreground">{Math.round(progress)}% processing...</p>
                  </div>
                ) : (
                  <div className="flex items-center gap-3">
                    <Button onClick={() => runStep(activeStep)} className="gap-2">
                      <RefreshCw className="h-4 w-4" /> Run this step
                    </Button>
                    {completedSteps.includes(activeStep) && (
                      <Badge variant="success" className="gap-1">
                        <Check className="h-3 w-3" /> Ready
                      </Badge>
                    )}
                  </div>
                )}
              </div>

              {/* Dynamic Content Preview for Current Step */}
              <div className="rounded-xl border border-border bg-secondary/20 p-6 space-y-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Step Output
                </p>

                {activeStep === "transcribe" && (
                  <div className="rounded-lg border border-border bg-card/60 p-4 text-sm leading-relaxed whitespace-pre-wrap">
                    {sourceText ||
                      "Transcript: Today we are examining key audience growth engines, cross-platform video workflows, and automated distribution frameworks."}
                  </div>
                )}

                {activeStep === "summary" && (
                  <div className="space-y-3">
                    {content.summary.map((s, i) => (
                      <div key={i} className="rounded-lg border border-border bg-card/60 p-4 text-sm whitespace-pre-line">
                        {s}
                      </div>
                    ))}
                  </div>
                )}

                {activeStep === "caption" && (
                  <div className="space-y-3">
                    {content.caption.map((c, i) => (
                      <div key={i} className="rounded-lg border border-border bg-card/60 p-4 text-sm whitespace-pre-line">
                        {c}
                      </div>
                    ))}
                  </div>
                )}

                {activeStep === "hashtags" && (
                  <div className="flex flex-wrap gap-2">
                    {content.hashtags.map((h, i) => (
                      <Badge key={i} variant="secondary" className="text-xs">
                        {h}
                      </Badge>
                    ))}
                  </div>
                )}

                {activeStep === "social" && (
                  <div className="space-y-3">
                    {content.social.map((post, i) => (
                      <div key={i} className="rounded-lg border border-border bg-card/60 p-4 text-sm whitespace-pre-line">
                        {post}
                      </div>
                    ))}
                  </div>
                )}

                {activeStep === "translate" && (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {Object.entries(content.translation || {}).map(([lang, val]) => (
                      <div key={lang} className="rounded-lg border border-border bg-card/60 p-3 text-xs leading-relaxed">
                        <span className="font-semibold uppercase text-primary block mb-1">{lang}</span>
                        {val}
                      </div>
                    ))}
                  </div>
                )}

                {activeStep === "video" && (
                  <div className="pt-2">
                    <VideoShortsClipper
                      sourceFileName={fileName || "workflow_recording.mp4"}
                      sourceUrl={fileUrl}
                    />
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 9. Export Step */}
          {activeStep === "export" && (
            <div className="flex flex-col items-center gap-6 py-6 text-center">
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-grad-brand shadow-lg shadow-primary/20">
                <Download className="h-7 w-7 text-white" />
              </div>
              <div>
                <h3 className="text-xl font-semibold">Export Repurposed Bundle</h3>
                <p className="mt-1 text-sm text-muted-foreground">
                  All multi-platform assets are ready for {fileName || "your content"}.
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-center gap-4">
                <Button
                  size="lg"
                  onClick={handleDownloadBundle}
                  disabled={downloadingZip}
                  className="gap-2 font-semibold shadow-lg shadow-primary/25"
                >
                  {downloadingZip ? (
                    <RefreshCw className="h-4 w-4 animate-spin" />
                  ) : (
                    <Download className="h-4 w-4" />
                  )}
                  {downloadingZip ? "Zipping Assets..." : "Download bundle (.ZIP)"}
                </Button>

                <Button
                  variant="outline"
                  size="lg"
                  onClick={() => setPreviewModalOpen(true)}
                  className="gap-2"
                >
                  <Eye className="h-4 w-4" /> Preview output
                </Button>
              </div>

              {/* Summary of what is included */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 w-full max-w-2xl text-left mt-4">
                {[
                  { title: "Transcript", desc: "Full text audio transcript" },
                  { title: "Summaries", desc: "Executive & bullet breakdown" },
                  { title: "Captions", desc: "Instagram & TikTok ready" },
                  { title: "Social Posts", desc: "Twitter threads & LinkedIn" },
                ].map((item, idx) => (
                  <div key={idx} className="rounded-lg border border-border bg-secondary/30 p-3">
                    <p className="text-xs font-semibold text-foreground flex items-center gap-1">
                      <Check className="h-3 w-3 text-success" /> {item.title}
                    </p>
                    <p className="text-[11px] text-muted-foreground mt-1">{item.desc}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Preview Output Full Modal */}
      {previewModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
          <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-border bg-card p-6 shadow-2xl space-y-6">
            <div className="flex items-center justify-between border-b border-border pb-4">
              <div>
                <h3 className="text-lg font-bold text-foreground">Repurposed Content Bundle Preview</h3>
                <p className="text-xs text-muted-foreground">Source: {fileName || "Uploaded Media"}</p>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setPreviewModalOpen(false)}>
                Close
              </Button>
            </div>

            <div className="space-y-4 text-left">
              <div>
                <h4 className="text-xs font-semibold uppercase text-primary mb-1">Summaries</h4>
                <div className="rounded-lg border border-border bg-secondary/30 p-3 text-xs leading-relaxed whitespace-pre-line">
                  {content.summary[0]}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase text-primary mb-1">Captions</h4>
                <div className="rounded-lg border border-border bg-secondary/30 p-3 text-xs leading-relaxed whitespace-pre-line">
                  {content.caption[0]}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase text-primary mb-1">Hashtags</h4>
                <div className="flex flex-wrap gap-1.5">
                  {content.hashtags.map((h, i) => (
                    <Badge key={i} variant="secondary" className="text-xs">
                      {h}
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase text-primary mb-1">Social Posts</h4>
                <div className="space-y-2">
                  <div className="rounded-lg border border-border bg-secondary/30 p-3 text-xs leading-relaxed whitespace-pre-line">
                    <span className="font-semibold text-sky-400 block mb-1">X / Twitter</span>
                    {content.social[0]}
                  </div>
                  <div className="rounded-lg border border-border bg-secondary/30 p-3 text-xs leading-relaxed whitespace-pre-line">
                    <span className="font-semibold text-blue-500 block mb-1">LinkedIn</span>
                    {content.social[1]}
                  </div>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 border-t border-border pt-4">
              <Button variant="outline" onClick={() => setPreviewModalOpen(false)}>
                Close Preview
              </Button>
              <Button onClick={handleDownloadBundle} disabled={downloadingZip} className="gap-2">
                <Download className="h-4 w-4" /> Download ZIP
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
