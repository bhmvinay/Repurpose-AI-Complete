"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Sparkles,
  Copy,
  RefreshCw,
  Youtube,
  Instagram,
  Twitter,
  Linkedin,
  Facebook,
  Download,
  FileText,
  Check,
  Lightbulb,
  Video,
  Flame,
  ArrowRight,
  Send,
  Zap,
  Bookmark,
  Share2,
  BookOpen,
  Edit3,
  Clock,
  Layers,
  ShieldCheck,
  CheckSquare,
  Camera,
  Sliders,
  ExternalLink,
  Globe,
  Image as ImageIcon,
  AlertCircle,
  Wand2,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import {
  generateRepurposedContent,
  generateFullContentSuite,
  regenerateContentSection,
  type GeneratedContentResults,
  type FullContentSuite,
  type ProductionScene,
} from "@/lib/ai-generator";
import { contentApi } from "@/lib/api";
import { useAppStore } from "@/store/useAppStore";
import { cn } from "@/lib/utils";

const SAMPLE_IDEAS = [
  "How students can use AI tools to get jobs in 2026",
  "Why saving money early matters",
  "How a small business can attract more customers",
  "Why 90% of AI startups will fail in 2026",
  "The 15-minute morning routine that doubled my deep work hours",
];

const PLATFORMS_CONFIG = [
  { id: "youtube", label: "YouTube Shorts", icon: Youtube, color: "text-red-500", border: "hover:border-red-500/40" },
  { id: "instagram", label: "Instagram Reels", icon: Instagram, color: "text-pink-500", border: "hover:border-pink-500/40" },
  { id: "tiktok", label: "TikTok", icon: Flame, color: "text-emerald-400", border: "hover:border-emerald-500/40" },
  { id: "linkedin", label: "LinkedIn", icon: Linkedin, color: "text-blue-500", border: "hover:border-blue-500/40" },
  { id: "facebook", label: "Facebook", icon: Facebook, color: "text-indigo-400", border: "hover:border-indigo-500/40" },
  { id: "x", label: "X (Twitter)", icon: Twitter, color: "text-sky-400", border: "hover:border-sky-500/40" },
];

export default function GeneratePage() {
  const router = useRouter();
  const { recordContentGeneration } = useAppStore();
  const { toast } = useToast();

  // Mode switcher: 'idea' (Idea to Content Incubator) vs 'repurpose' (Repurpose Existing Content)
  const [activeMode, setActiveMode] = useState<"idea" | "repurpose">("idea");

  // Idea Incubator Input State
  const [ideaInput, setIdeaInput] = useState("");
  const [ideaAudience, setIdeaAudience] = useState("Entrepreneurs & Creators");
  const [customAudience, setCustomAudience] = useState("");
  const [ideaTone, setIdeaTone] = useState("educational");
  const [videoDuration, setVideoDuration] = useState<number>(60);
  const [customDuration, setCustomDuration] = useState<number>(45);
  const [isCustomDuration, setIsCustomDuration] = useState(false);
  const [ideaLanguage, setIdeaLanguage] = useState("en");
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([
    "youtube",
    "instagram",
    "tiktok",
    "linkedin",
    "facebook",
    "x",
  ]);
  const [videoStyle, setVideoStyle] = useState("talking_head");
  const [ideaLoading, setIdeaLoading] = useState(false);
  const [ideaResults, setIdeaResults] = useState<FullContentSuite | null>(null);
  const [ideaError, setIdeaError] = useState<string | null>(null);

  // Active section tab
  const [activeTab, setActiveTab] = useState("strategy");

  // Inline Section Editing State
  const [editingSection, setEditingSection] = useState<string | null>(null);
  const [editBuffer, setEditBuffer] = useState("");

  // Copy state
  const [copiedIndex, setCopiedIndex] = useState<string | null>(null);

  // Repurpose Source Content State
  const [input, setInput] = useState("");
  const [platform, setPlatform] = useState("instagram");
  const [tone, setTone] = useState("energetic");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<GeneratedContentResults | null>(null);
  const [selectedPlatformPreview, setSelectedPlatformPreview] = useState("instagram");

  const copy = (text: string, id: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedIndex(id);
    setTimeout(() => setCopiedIndex(null), 2000);
    toast({ title: "Copied to clipboard", variant: "success" });
  };

  // Toggle platform selection
  const togglePlatform = (pId: string) => {
    if (selectedPlatforms.includes(pId)) {
      if (selectedPlatforms.length <= 1) {
        toast({ title: "Keep at least one platform selected", variant: "destructive" });
        return;
      }
      setSelectedPlatforms(selectedPlatforms.filter((p) => p !== pId));
    } else {
      setSelectedPlatforms([...selectedPlatforms, pId]);
    }
  };

  // 1. Generate Full Content Suite Handler
  const handleGenerateIdeaSuite = async () => {
    const cleanIdea = ideaInput.trim();
    if (!cleanIdea) {
      toast({
        title: "Please enter an idea",
        description: "Type any idea or pick one of the quick suggestions below.",
        variant: "destructive",
      });
      return;
    }

    setIdeaLoading(true);
    setIdeaError(null);

    const effDuration = isCustomDuration ? customDuration : videoDuration;
    const effAudience = customAudience.trim() || ideaAudience;

    try {
      // 1. Try Backend Generation first (persisting in SQLite DB)
      let suiteData: FullContentSuite | null = null;
      try {
        const resp = await contentApi.generateIdeaSuite({
          idea: cleanIdea,
          target_audience: effAudience,
          tone: ideaTone,
          duration: effDuration,
          language: ideaLanguage,
          platforms: selectedPlatforms,
          video_style: videoStyle,
        });
        if (resp.data?.data) {
          suiteData = resp.data.data as FullContentSuite;
        }
      } catch (backendErr) {
        // Backend failure or fallback
        console.warn("Backend API fallback to client generation engine:", backendErr);
      }

      // 2. Client-side deterministic generation engine fallback
      if (!suiteData) {
        await new Promise((r) => setTimeout(r, 650));
        suiteData = generateFullContentSuite({
          idea: cleanIdea,
          targetAudience: effAudience,
          tone: ideaTone,
          duration: effDuration,
          language: ideaLanguage,
          platforms: selectedPlatforms,
          videoStyle: videoStyle,
        });
      }

      setIdeaResults(suiteData);
      setActiveTab("strategy");
      recordContentGeneration(cleanIdea);

      toast({
        title: "Full Content Suite Ready! 💡",
        description: `Generated complete package for ${selectedPlatforms.length} platforms (${effDuration}s duration).`,
        variant: "success",
      });
    } catch (err: any) {
      const msg = err?.response?.data?.message || err?.message || "Generation failed. Please try again.";
      setIdeaError(msg);
      toast({ title: "Generation Notice", description: msg, variant: "destructive" });
    } finally {
      setIdeaLoading(false);
    }
  };

  // Section Regeneration Handler
  const handleRegenerateSection = (sectionKey: string) => {
    if (!ideaResults) return;
    const updated = regenerateContentSection(ideaResults, sectionKey);
    setIdeaResults(updated);
    toast({
      title: "Section Regenerated ⚡",
      description: `Fresh content generated for ${sectionKey}.`,
      variant: "success",
    });
  };

  // Inline Section Edit Handlers
  const startEditing = (sectionKey: string, currentText: string) => {
    setEditingSection(sectionKey);
    setEditBuffer(currentText);
  };

  const saveEdit = (sectionKey: string) => {
    if (!ideaResults) return;
    const updated = { ...ideaResults };

    if (sectionKey === "script") {
      updated.script.fullSpokenScript = editBuffer;
      updated.script.wordCount = editBuffer.split(/\s+/).filter(Boolean).length;
      updated.script.estimatedDurationSeconds = Math.round(updated.script.wordCount / 2.3);
      updated.videoScript.fullScript = editBuffer;
    } else if (sectionKey === "strategy_angle") {
      updated.strategy.contentAngle = editBuffer;
      updated.angle.coreThesis = editBuffer;
    } else if (sectionKey === "linkedin") {
      if (updated.platformContent.linkedin) {
        updated.platformContent.linkedin.postCaption = editBuffer;
      }
      updated.socialPosts.linkedin = editBuffer;
    } else if (sectionKey === "instagram") {
      if (updated.platformContent.instagramReels) {
        updated.platformContent.instagramReels.caption = editBuffer;
      }
      updated.socialPosts.instagramCaption = editBuffer;
    } else if (sectionKey === "facebook") {
      if (updated.platformContent.facebook) {
        updated.platformContent.facebook.postCaption = editBuffer;
      }
    } else if (sectionKey === "tiktok") {
      if (updated.platformContent.tiktok) {
        updated.platformContent.tiktok.caption = editBuffer;
      }
    } else if (sectionKey === "youtube") {
      if (updated.platformContent.youtubeShorts) {
        updated.platformContent.youtubeShorts.description = editBuffer;
      }
      updated.socialPosts.youtubeDescription = editBuffer;
    }

    setIdeaResults(updated);
    setEditingSection(null);
    toast({ title: "Section changes saved", variant: "success" });
  };

  // Download Package as Markdown or Text
  const downloadIdeaPackage = (format: "md" | "txt" = "md") => {
    if (!ideaResults) return;
    const content = [
      `# Complete Content Package: ${ideaResults.metadata.idea}`,
      `Generated: ${ideaResults.metadata.generatedAt || new Date().toLocaleString()}`,
      `- Target Audience: ${ideaResults.metadata.targetAudience}`,
      `- Tone: ${ideaResults.metadata.contentTone}`,
      `- Video Duration: ${ideaResults.metadata.videoDuration} seconds`,
      `- Video Style: ${ideaResults.metadata.videoStyle}`,
      `- Selected Platforms: ${ideaResults.metadata.selectedPlatforms.join(", ")}`,
      `\n======================================================`,
      `## A. CONTENT STRATEGY`,
      `======================================================`,
      `- Main Topic: ${ideaResults.strategy.mainTopic}`,
      `- Central Message: ${ideaResults.strategy.centralMessage}`,
      `- Target Audience & Problem: ${ideaResults.strategy.audienceProblem}`,
      `- Unique Angle: ${ideaResults.strategy.contentAngle}`,
      `- Why They Care: ${ideaResults.strategy.whyAudienceCares}`,
      `\n### 3 Alternative Opening Hooks:`,
      ...ideaResults.strategy.alternativeHooks.map((h, i) => `${i + 1}. "${h}"`),
      `\n- Suggested Call to Action: ${ideaResults.strategy.callToAction}`,
      `\n======================================================`,
      `## B. COMPLETE SPOKEN VIDEO SCRIPT (${ideaResults.script.estimatedDurationSeconds}s · ${ideaResults.script.wordCount} words)`,
      `======================================================`,
      `### Opening Hook:\n"${ideaResults.script.openingHook}"`,
      `\n### Introduction:\n"${ideaResults.script.introduction}"`,
      `\n### Core Points:`,
      ...ideaResults.script.mainPoints.map((p, i) => `${i + 1}. ${p.title}\n   Explanation: ${p.explanation}\n   Example: ${p.practicalExample}`),
      `\n### Ending & Call to Action:\n"${ideaResults.script.endingAndCta}"`,
      `\n### Full Continuous Spoken Script:\n${ideaResults.script.fullSpokenScript}`,
      `\n======================================================`,
      `## C. SCENE-BY-SCENE VIDEO PRODUCTION GUIDE`,
      `======================================================`,
      ...ideaResults.scenes.map((s) => [
        `### SCENE ${s.sceneNumber}: [${s.timestamp}] ${s.phaseName}`,
        `- WHAT TO SHOW: ${s.whatToShow}`,
        `- WHAT TO SAY: "${s.whatToSay}"`,
        `- ON-SCREEN TEXT: ${s.onScreenText.replace(/\n/g, " | ")}`,
        `- CAMERA DIRECTION: ${s.cameraDirection}`,
        `- B-ROLL: ${s.bRoll}`,
        `- AUDIO: ${s.audio}`,
        `- EDITING NOTES: ${s.editingNotes}`,
        `- STOCK FOOTAGE SEARCH TERMS: ${s.stockFootageTerms.join(", ")}`,
        `- SCENE IMAGE PROMPT: ${s.imageGenerationPrompt}`,
        `---`,
      ].join("\n")),
      `\n======================================================`,
      `## D. PLATFORM-SPECIFIC CONTENT`,
      `======================================================`,
      ideaResults.platformContent.youtubeShorts ? [
        `### 🔴 YOUTUBE SHORTS`,
        `**Title**: ${ideaResults.platformContent.youtubeShorts.videoTitle}`,
        `**Opening Hook**: "${ideaResults.platformContent.youtubeShorts.openingHook}"`,
        `**Description**:\n${ideaResults.platformContent.youtubeShorts.description}`,
        `**Hashtags**: ${ideaResults.platformContent.youtubeShorts.hashtags.join(" ")}`,
        `**Thumbnail Concept**: ${ideaResults.platformContent.youtubeShorts.thumbnailConcept}`,
        `**Pinned Comment**: ${ideaResults.platformContent.youtubeShorts.pinnedComment}`,
      ].join("\n\n") : "",
      ideaResults.platformContent.instagramReels ? [
        `### 📸 INSTAGRAM REELS`,
        `**Reel Hook**: "${ideaResults.platformContent.instagramReels.reelHook}"`,
        `**Cover Text**: ${ideaResults.platformContent.instagramReels.coverText}`,
        `**Caption**:\n${ideaResults.platformContent.instagramReels.caption}`,
        `**Hashtags**: ${ideaResults.platformContent.instagramReels.hashtags.join(" ")}`,
        `**CTA**: ${ideaResults.platformContent.instagramReels.callToAction}`,
      ].join("\n\n") : "",
      ideaResults.platformContent.tiktok ? [
        `### 🎵 TIKTOK`,
        `**Native Hook**: "${ideaResults.platformContent.tiktok.nativeHook}"`,
        `**Visual Plan**: ${ideaResults.platformContent.tiktok.visualPlan}`,
        `**Caption**: ${ideaResults.platformContent.tiktok.caption}`,
        `**Comment Question**: ${ideaResults.platformContent.tiktok.commentQuestion}`,
        `**Hashtags**: ${ideaResults.platformContent.tiktok.hashtags.join(" ")}`,
      ].join("\n\n") : "",
      ideaResults.platformContent.linkedin ? [
        `### 💼 LINKEDIN`,
        `**Opening Line**: ${ideaResults.platformContent.linkedin.professionalOpeningLine}`,
        `**Post Caption**:\n${ideaResults.platformContent.linkedin.postCaption}`,
        `**Hashtags**: ${ideaResults.platformContent.linkedin.hashtags.join(" ")}`,
      ].join("\n\n") : "",
      ideaResults.platformContent.facebook ? [
        `### 👥 FACEBOOK`,
        `**Suggested Title**: ${ideaResults.platformContent.facebook.suggestedTitle}`,
        `**Post Caption**:\n${ideaResults.platformContent.facebook.postCaption}`,
        `**Hashtags**: ${ideaResults.platformContent.facebook.hashtags.join(" ")}`,
      ].join("\n\n") : "",
      ideaResults.platformContent.x ? [
        `### 🐦 X (TWITTER)`,
        `**Short Video Concept**: ${ideaResults.platformContent.x.concisePostText}`,
        `**Thread Breakdown**:\n${ideaResults.platformContent.x.thread.join("\n\n---\n\n")}`,
      ].join("\n\n") : "",
      `\n======================================================`,
      `## E. ADDITIONAL ASSETS & CHECKLISTS`,
      `======================================================`,
      `### Alternative Titles:`,
      ...ideaResults.additionalAssets.alternativeTitles.map((t, i) => `${i + 1}. ${t}`),
      `\n### 5 Viral Hooks:`,
      ...ideaResults.additionalAssets.alternativeHooks.map((h, i) => `${i + 1}. ${h}`),
      `\n### Thumbnail Image Prompt:`,
      ideaResults.additionalAssets.thumbnailImagePrompt,
      `\n### Props & Equipment:`,
      ...ideaResults.additionalAssets.propsAndTools.map((p) => `- ${p}`),
      `\n### Pre-Recording Checklist:`,
      ...ideaResults.additionalAssets.publishingChecklist.preRecording.map((c) => `[ ] ${c}`),
      `\n### Recording Checklist:`,
      ...ideaResults.additionalAssets.publishingChecklist.recording.map((c) => `[ ] ${c}`),
      `\n### Editing Checklist:`,
      ...ideaResults.additionalAssets.publishingChecklist.editing.map((c) => `[ ] ${c}`),
      `\n### Publishing Checklist:`,
      ...ideaResults.additionalAssets.publishingChecklist.publishing.map((c) => `[ ] ${c}`),
      `\n### Verification Notes:`,
      ...ideaResults.additionalAssets.verificationNotes.map((v) => `⚠️ ${v}`),
      `\n### Captions & Subtitles (SRT):\n${ideaResults.additionalAssets.captionsTranscript}`,
    ].filter(Boolean).join("\n\n");

    const mime = format === "md" ? "text/markdown;charset=utf-8" : "text/plain;charset=utf-8";
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `content_suite_${Date.now()}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
    toast({ title: `Downloaded Package (.${format})`, variant: "success" });
  };

  // Bridge to AI Video Studio
  const handleOpenInAiVideo = (promptText: string) => {
    const cleanPrompt = promptText.replace(/\n+/g, " ").slice(0, 300).trim();
    router.push(`/ai-video?prompt=${encodeURIComponent(cleanPrompt)}`);
  };

  // Bridge to AI Image Studio
  const handleOpenInAiImage = (imagePrompt: string) => {
    const cleanPrompt = imagePrompt.replace(/\n+/g, " ").slice(0, 400).trim();
    router.push(`/ai-image?prompt=${encodeURIComponent(cleanPrompt)}`);
  };

  // Bridge to Workflow Pipeline
  const handleSendToWorkflow = (contentSuite: string) => {
    if (typeof window !== "undefined") {
      localStorage.setItem("workflow_initial_topic", ideaInput || input);
      localStorage.setItem("workflow_initial_content", contentSuite);
    }
    toast({
      title: "Pushed to Workflow Pipeline",
      description: "Redirecting to automated execution workflow...",
      variant: "success",
    });
    router.push("/workflow");
  };

  // Repurpose Source Content Handler
  const handleRepurposeGenerate = async () => {
    if (!input.trim()) {
      toast({
        title: "Add some content first",
        description: "Paste text or a transcript to generate from.",
        variant: "destructive",
      });
      return;
    }
    setLoading(true);
    setResults(null);
    await new Promise((r) => setTimeout(r, 600));
    const generated = generateRepurposedContent(input, platform, tone);
    setResults(generated);
    setLoading(false);
    recordContentGeneration(input);
    toast({
      title: "Content generated!",
      description: "Custom summaries, captions, hashtags, and social posts are ready.",
      variant: "success",
    });
  };

  // Download Repurposed All
  const downloadRepurposedAll = () => {
    if (!results) return;
    const content = [
      `# Repurpose AI Generated Content`,
      `Source: ${input.slice(0, 100)}...`,
      `\n## Summaries\n${results.summary.join("\n\n")}`,
      `\n## Captions\n${results.caption.join("\n\n")}`,
      `\n## Hashtags\n${results.hashtags.join(" ")}`,
      `\n## Social Posts\n${results.social.join("\n\n---\n\n")}`,
      results.blog ? `\n\n${results.blog}` : "",
    ].join("\n\n");

    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `repurposed_content_${Date.now()}.md`;
    a.click();
    URL.revokeObjectURL(url);
    toast({ title: "Downloaded summary and assets bundle", variant: "success" });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Creative Engine"
        title="Content Studio"
        description="Transform any raw idea into a complete, practical content suite for all major platforms, or repurpose existing media."
      />

      {/* Mode Switcher Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
        <div className="inline-flex rounded-xl bg-secondary/60 p-1 border border-border/80">
          <button
            onClick={() => setActiveMode("idea")}
            className={cn(
              "flex items-center gap-2 rounded-lg px-4 py-2 text-xs md:text-sm font-semibold transition-all",
              activeMode === "idea"
                ? "bg-primary text-white shadow-md"
                : "text-muted-foreground hover:text-foreground hover:bg-secondary/80"
            )}
          >
            <Lightbulb className="h-4 w-4 text-amber-400" />
            <span>💡 Idea to Content Suite</span>
            <Badge variant="secondary" className="ml-1 bg-amber-500/20 text-amber-300 text-[10px] px-1.5 py-0">
              Upgraded
            </Badge>
          </button>
          <button
            onClick={() => setActiveMode("repurpose")}
            className={cn(
              "flex items-center gap-2 rounded-lg px-4 py-2 text-xs md:text-sm font-semibold transition-all",
              activeMode === "repurpose"
                ? "bg-primary text-white shadow-md"
                : "text-muted-foreground hover:text-foreground hover:bg-secondary/80"
            )}
          >
            <FileText className="h-4 w-4" />
            <span>📝 Repurpose Existing Content</span>
          </button>
        </div>

        {activeMode === "idea" && ideaResults && (
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => downloadIdeaPackage("md")} className="gap-1.5 text-xs">
              <Download className="h-3.5 w-3.5" /> Download (.md)
            </Button>
            <Button variant="outline" size="sm" onClick={() => downloadIdeaPackage("txt")} className="gap-1.5 text-xs">
              <Download className="h-3.5 w-3.5" /> Text (.txt)
            </Button>
            <Button
              size="sm"
              onClick={() => handleSendToWorkflow(ideaResults.script.fullSpokenScript)}
              className="gap-1.5 text-xs bg-gradient-to-r from-primary to-accent text-white"
            >
              <Send className="h-3.5 w-3.5" /> Push to Workflow
            </Button>
          </div>
        )}
      </div>

      {/* ========================================================= */}
      {/* MODE 1: IDEA TO FULL CONTENT SUITE */}
      {/* ========================================================= */}
      {activeMode === "idea" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Panel: Inputs & Parameter Selectors (5 columns on desktop) */}
          <Card className="lg:col-span-5 h-fit border-border">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2 text-base">
                  <Lightbulb className="h-5 w-5 text-amber-400" /> Brainstorm & Configure Suite
                </CardTitle>
                <span className="text-[11px] font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded-full border border-primary/20">
                  Concept Engine
                </span>
              </div>
              <CardDescription>
                Enter any idea to synthesize a complete spoken script, scene-by-scene guide, and platform-specific content.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Idea Textarea */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
                  <span>Your Idea or Topic</span>
                  <span className="text-[11px]">{ideaInput.length}/500 chars</span>
                </div>
                <Textarea
                  rows={3}
                  placeholder="e.g. How students can use AI tools to get jobs in 2026..."
                  value={ideaInput}
                  onChange={(e) => setIdeaInput(e.target.value)}
                  className="leading-relaxed resize-none text-sm"
                />
              </div>

              {/* Sample Idea Quick Chips */}
              <div className="space-y-1.5">
                <p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
                  Test & Quick Ideas
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {SAMPLE_IDEAS.map((sample, idx) => (
                    <button
                      key={idx}
                      onClick={() => setIdeaInput(sample)}
                      className="rounded-full border border-border bg-secondary/40 px-2.5 py-1 text-xs text-muted-foreground transition hover:border-primary hover:text-foreground hover:bg-secondary text-left truncate max-w-full"
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>

              {/* Target Audience */}
              <div className="space-y-1.5 pt-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium text-muted-foreground">Target Audience</p>
                  <button
                    type="button"
                    onClick={() => setCustomAudience(customAudience ? "" : "Students & New Grads")}
                    className="text-[10px] text-primary hover:underline"
                  >
                    {customAudience ? "Select preset" : "Custom write-in"}
                  </button>
                </div>
                {customAudience !== "" ? (
                  <Input
                    placeholder="e.g. College students seeking AI internships in 2026..."
                    value={customAudience}
                    onChange={(e) => setCustomAudience(e.target.value)}
                    className="h-9 text-xs"
                  />
                ) : (
                  <Select value={ideaAudience} onValueChange={setIdeaAudience}>
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="Entrepreneurs & Creators">Entrepreneurs &amp; Creators</SelectItem>
                      <SelectItem value="Students & Job Seekers">Students &amp; Job Seekers</SelectItem>
                      <SelectItem value="Small Business Owners">Small Business Owners</SelectItem>
                      <SelectItem value="Personal Finance Enthusiasts">Personal Finance Enthusiasts</SelectItem>
                      <SelectItem value="Tech & AI Enthusiasts">Tech &amp; AI Enthusiasts</SelectItem>
                      <SelectItem value="Corporate & Business Leaders">Corporate Leaders</SelectItem>
                      <SelectItem value="General Audience">General Audience</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              </div>

              {/* Tone & Video Style */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-muted-foreground">Content Tone</p>
                  <Select value={ideaTone} onValueChange={setIdeaTone}>
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="educational">📚 Educational &amp; Clear</SelectItem>
                      <SelectItem value="funny">😂 Funny &amp; Relatable</SelectItem>
                      <SelectItem value="motivational">🔥 Motivational &amp; Inspiring</SelectItem>
                      <SelectItem value="storytelling">📖 Storytelling &amp; Narrative</SelectItem>
                      <SelectItem value="professional">💼 Professional &amp; Strategic</SelectItem>
                      <SelectItem value="viral-style">⚡ Viral-Style &amp; Contrarian</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-muted-foreground">Video Style</p>
                  <Select value={videoStyle} onValueChange={setVideoStyle}>
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="talking_head">🎙️ Talking Head</SelectItem>
                      <SelectItem value="faceless">🎬 Faceless Video (B-Roll)</SelectItem>
                      <SelectItem value="tutorial">💻 Tutorial &amp; Walkthrough</SelectItem>
                      <SelectItem value="storytelling">🎥 Cinematic Story</SelectItem>
                      <SelectItem value="promotional">🚀 Promotional &amp; Offer</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Video Duration & Language */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-medium text-muted-foreground">Duration</p>
                    <button
                      type="button"
                      onClick={() => setIsCustomDuration(!isCustomDuration)}
                      className="text-[10px] text-primary hover:underline"
                    >
                      {isCustomDuration ? "Presets" : "Custom"}
                    </button>
                  </div>
                  {isCustomDuration ? (
                    <div className="flex items-center gap-1">
                      <Input
                        type="number"
                        min={15}
                        max={300}
                        value={customDuration}
                        onChange={(e) => setCustomDuration(Number(e.target.value))}
                        className="h-9 text-xs"
                      />
                      <span className="text-xs text-muted-foreground">sec</span>
                    </div>
                  ) : (
                    <Select
                      value={String(videoDuration)}
                      onValueChange={(v) => setVideoDuration(Number(v))}
                    >
                      <SelectTrigger className="h-9 text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="30">⏱️ 30 seconds</SelectItem>
                        <SelectItem value="60">⏱️ 60 seconds (Standard)</SelectItem>
                        <SelectItem value="90">⏱️ 90 seconds (In-depth)</SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                </div>

                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-muted-foreground">Language</p>
                  <Select value={ideaLanguage} onValueChange={setIdeaLanguage}>
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="en">🇺🇸 English</SelectItem>
                      <SelectItem value="es">🇪🇸 Español</SelectItem>
                      <SelectItem value="fr">🇫🇷 Français</SelectItem>
                      <SelectItem value="de">🇩🇪 Deutsch</SelectItem>
                      <SelectItem value="hi">🇮🇳 हिंदी (Hindi)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Platform Selector Toggles */}
              <div className="space-y-1.5 pt-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium text-muted-foreground">Target Platforms</p>
                  <span className="text-[11px] text-muted-foreground">
                    {selectedPlatforms.length} of 6 selected
                  </span>
                </div>
                <div className="grid grid-cols-3 gap-1.5">
                  {PLATFORMS_CONFIG.map((p) => {
                    const isSelected = selectedPlatforms.includes(p.id);
                    const IconComp = p.icon;
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => togglePlatform(p.id)}
                        className={cn(
                          "flex items-center gap-1.5 rounded-lg border p-2 text-xs font-medium transition text-left",
                          isSelected
                            ? "border-primary bg-primary/10 text-foreground shadow-sm"
                            : "border-border bg-secondary/20 text-muted-foreground hover:bg-secondary/40"
                        )}
                      >
                        <IconComp className={cn("h-3.5 w-3.5 shrink-0", isSelected ? p.color : "text-muted-foreground")} />
                        <span className="truncate text-[11px]">{p.label.split(" ")[0]}</span>
                        {isSelected && <Check className="h-3 w-3 ml-auto text-primary" />}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Error Alert Display */}
              {ideaError && (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive flex items-start gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                  <div>
                    <strong className="block font-semibold">Generation Notice:</strong>
                    <span>{ideaError}</span>
                  </div>
                </div>
              )}

              {/* Generate Full Content Suite Button */}
              <Button
                className="w-full font-semibold shadow-md bg-gradient-to-r from-amber-500 via-primary to-pink-500 text-white h-11"
                size="lg"
                onClick={handleGenerateIdeaSuite}
                disabled={ideaLoading || !ideaInput.trim()}
              >
                {ideaLoading ? (
                  <RefreshCw className="h-4 w-4 animate-spin mr-2" />
                ) : (
                  <Sparkles className="h-4 w-4 mr-2" />
                )}
                {ideaLoading ? "Synthesizing Complete Suite..." : "Generate Full Content Suite"}
              </Button>
            </CardContent>
          </Card>

          {/* Right Panel: Content Package Results & Organized Tabs (7 columns on desktop) */}
          <div className="space-y-4 lg:col-span-7">
            {/* Empty State */}
            {!ideaLoading && !ideaResults && (
              <Card className="border-dashed border-border bg-card/40">
                <CardContent className="flex flex-col items-center justify-center p-12 text-center text-muted-foreground space-y-3">
                  <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-500/10 text-amber-400 shadow-inner">
                    <Lightbulb className="h-8 w-8" />
                  </div>
                  <h3 className="text-base font-semibold text-foreground">Idea to Full Content Suite</h3>
                  <p className="max-w-md text-xs leading-relaxed text-muted-foreground">
                    Enter any idea on the left and click &ldquo;Generate Full Content Suite&rdquo;. You will receive a complete content package: Strategic Angle, Word-for-Word Spoken Script, Scene-by-Scene Production Guide, tailored platform content for every selected channel, captions, and publishing checklists.
                  </p>
                </CardContent>
              </Card>
            )}

            {/* Loading State with animated steps */}
            {ideaLoading && (
              <Card className="p-6 space-y-4">
                <div className="flex items-center gap-3">
                  <RefreshCw className="h-5 w-5 animate-spin text-primary" />
                  <div>
                    <p className="text-sm font-semibold text-foreground">Synthesizing Complete Content Suite...</p>
                    <p className="text-xs text-muted-foreground">Formulating script, timestamped scenes, prompts, and social adaptations.</p>
                  </div>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2 pt-2">
                  <div className="rounded-lg bg-secondary/50 p-2 text-center text-[11px] font-medium border border-border">
                    <span className="text-amber-400">1. Strategy &amp; Angle</span>
                  </div>
                  <div className="rounded-lg bg-secondary/50 p-2 text-center text-[11px] font-medium border border-border">
                    <span className="text-primary">2. Full Spoken Script</span>
                  </div>
                  <div className="rounded-lg bg-secondary/50 p-2 text-center text-[11px] font-medium border border-border">
                    <span className="text-pink-400">3. Scene Guide</span>
                  </div>
                  <div className="rounded-lg bg-secondary/50 p-2 text-center text-[11px] font-medium border border-border">
                    <span className="text-blue-400">4. Platform Adaptations</span>
                  </div>
                </div>
                <Skeleton className="h-14 w-full rounded-lg" />
                <Skeleton className="h-32 w-full rounded-lg" />
                <Skeleton className="h-20 w-full rounded-lg" />
              </Card>
            )}

            {/* Generated Results Area */}
            {!ideaLoading && ideaResults && (
              <div className="space-y-4">
                {/* Meta Header Badge Banner */}
                <Card className="border-amber-500/30 bg-amber-500/5">
                  <CardContent className="p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge className="bg-amber-500/20 text-amber-300 border-amber-500/40 text-[11px]">
                          Topic: {ideaResults.metadata.idea}
                        </Badge>
                        <Badge variant="outline" className="text-[11px]">
                          Audience: {ideaResults.metadata.targetAudience}
                        </Badge>
                        <Badge variant="outline" className="text-[11px] font-mono">
                          {ideaResults.metadata.videoDuration}s Video
                        </Badge>
                        <Badge variant="outline" className="text-[11px] capitalize">
                          {ideaResults.metadata.contentTone}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => downloadIdeaPackage("md")}
                          className="h-7 text-xs text-muted-foreground hover:text-foreground gap-1"
                        >
                          <Download className="h-3 w-3" /> Export .md
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Primary Organized Tabs */}
                <Tabs value={activeTab} onValueChange={setActiveTab}>
                  <div className="flex items-center overflow-x-auto border-b border-border pb-1">
                    <TabsList className="h-9 justify-start bg-secondary/50 p-1 flex-nowrap w-max">
                      <TabsTrigger value="strategy" className="text-xs gap-1">
                        <Lightbulb className="h-3.5 w-3.5 text-amber-400" /> Strategy
                      </TabsTrigger>
                      <TabsTrigger value="script" className="text-xs gap-1">
                        <BookOpen className="h-3.5 w-3.5 text-primary" /> Spoken Script
                      </TabsTrigger>
                      <TabsTrigger value="scenes" className="text-xs gap-1">
                        <Video className="h-3.5 w-3.5 text-emerald-400" /> Scene-by-Scene ({ideaResults.scenes.length})
                      </TabsTrigger>

                      {/* Platform Tabs: Only displayed if selected */}
                      {selectedPlatforms.includes("youtube") && (
                        <TabsTrigger value="youtube" className="text-xs gap-1">
                          <Youtube className="h-3.5 w-3.5 text-red-500" /> YouTube
                        </TabsTrigger>
                      )}
                      {selectedPlatforms.includes("instagram") && (
                        <TabsTrigger value="instagram" className="text-xs gap-1">
                          <Instagram className="h-3.5 w-3.5 text-pink-500" /> Instagram
                        </TabsTrigger>
                      )}
                      {selectedPlatforms.includes("tiktok") && (
                        <TabsTrigger value="tiktok" className="text-xs gap-1">
                          <Flame className="h-3.5 w-3.5 text-amber-500" /> TikTok
                        </TabsTrigger>
                      )}
                      {selectedPlatforms.includes("linkedin") && (
                        <TabsTrigger value="linkedin" className="text-xs gap-1">
                          <Linkedin className="h-3.5 w-3.5 text-blue-500" /> LinkedIn
                        </TabsTrigger>
                      )}
                      {selectedPlatforms.includes("facebook") && (
                        <TabsTrigger value="facebook" className="text-xs gap-1">
                          <Facebook className="h-3.5 w-3.5 text-indigo-400" /> Facebook
                        </TabsTrigger>
                      )}
                      {selectedPlatforms.includes("x") && (
                        <TabsTrigger value="x" className="text-xs gap-1">
                          <Twitter className="h-3.5 w-3.5 text-sky-400" /> X
                        </TabsTrigger>
                      )}

                      <TabsTrigger value="captions" className="text-xs gap-1">
                        <FileText className="h-3.5 w-3.5 text-teal-400" /> Captions
                      </TabsTrigger>
                      <TabsTrigger value="prompts" className="text-xs gap-1">
                        <ImageIcon className="h-3.5 w-3.5 text-purple-400" /> Visual Prompts
                      </TabsTrigger>
                      <TabsTrigger value="checklist" className="text-xs gap-1">
                        <CheckSquare className="h-3.5 w-3.5 text-green-400" /> Checklist
                      </TabsTrigger>
                    </TabsList>
                  </div>

                  {/* ========================================================= */}
                  {/* TAB 1: CONTENT STRATEGY */}
                  {/* ========================================================= */}
                  <TabsContent value="strategy" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <Lightbulb className="h-4 w-4 text-amber-400" /> Strategic Architecture &amp; Core Positioning
                          </CardTitle>
                          <CardDescription className="text-xs">
                            Central thesis, audience problem, why they care, and alternative hooks
                          </CardDescription>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleRegenerateSection("strategy")}
                            className="text-xs h-8 gap-1"
                          >
                            <RefreshCw className="h-3 w-3" /> Regenerate Strategy
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              copy(
                                `TOPIC: ${ideaResults.strategy.mainTopic}\nTHESIS: ${ideaResults.strategy.centralMessage}\nPROBLEM: ${ideaResults.strategy.audienceProblem}\nANGLE: ${ideaResults.strategy.contentAngle}\nWHY CARE: ${ideaResults.strategy.whyAudienceCares}\nCTA: ${ideaResults.strategy.callToAction}`,
                                "strategy-copy"
                              )
                            }
                            className="text-xs h-8 gap-1"
                          >
                            {copiedIndex === "strategy-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                            Copy Strategy
                          </Button>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-3 text-xs leading-relaxed">
                        <div className="rounded-lg bg-secondary/40 p-3 border border-border">
                          <span className="font-semibold text-amber-400 block mb-0.5">Central Message &amp; Big Idea:</span>
                          <p className="text-foreground">{ideaResults.strategy.centralMessage}</p>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                            <span className="font-semibold text-muted-foreground block mb-0.5">Target Audience &amp; Problem:</span>
                            <p className="text-foreground">{ideaResults.strategy.audienceProblem}</p>
                          </div>
                          <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                            <span className="font-semibold text-muted-foreground block mb-0.5">Why The Audience Cares:</span>
                            <p className="text-foreground">{ideaResults.strategy.whyAudienceCares}</p>
                          </div>
                        </div>

                        <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                          <div className="flex items-center justify-between mb-1">
                            <span className="font-semibold text-primary">Content Angle:</span>
                            <button
                              onClick={() => startEditing("strategy_angle", ideaResults.strategy.contentAngle)}
                              className="text-[11px] text-muted-foreground hover:text-foreground flex items-center gap-1"
                            >
                              <Edit3 className="h-3 w-3" /> Edit Angle
                            </button>
                          </div>
                          {editingSection === "strategy_angle" ? (
                            <div className="space-y-2 mt-2">
                              <Textarea
                                value={editBuffer}
                                onChange={(e) => setEditBuffer(e.target.value)}
                                rows={2}
                                className="text-xs"
                              />
                              <div className="flex gap-2">
                                <Button size="sm" onClick={() => saveEdit("strategy_angle")} className="h-7 text-xs">
                                  Save
                                </Button>
                                <Button size="sm" variant="ghost" onClick={() => setEditingSection(null)} className="h-7 text-xs">
                                  Cancel
                                </Button>
                              </div>
                            </div>
                          ) : (
                            <p className="text-foreground">{ideaResults.strategy.contentAngle}</p>
                          )}
                        </div>

                        {/* 3 Alternative Hooks */}
                        <div className="space-y-2 pt-1">
                          <span className="font-semibold text-foreground flex items-center gap-1.5">
                            <Flame className="h-3.5 w-3.5 text-amber-500" /> Three Alternative Opening Hooks:
                          </span>
                          {ideaResults.strategy.alternativeHooks.map((h, i) => (
                            <div
                              key={i}
                              className="flex items-center justify-between gap-2 rounded-lg bg-secondary/20 p-2.5 border border-border"
                            >
                              <div className="flex items-center gap-2">
                                <Badge variant="outline" className="text-[10px] font-mono shrink-0">
                                  Hook {i + 1}
                                </Badge>
                                <p className="text-xs text-foreground italic">&ldquo;{h}&rdquo;</p>
                              </div>
                              <button
                                onClick={() => copy(h, `hook-alt-${i}`)}
                                className="shrink-0 text-muted-foreground hover:text-foreground p-1"
                                title="Copy hook"
                              >
                                {copiedIndex === `hook-alt-${i}` ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                              </button>
                            </div>
                          ))}
                        </div>

                        {/* Suggested CTA */}
                        <div className="rounded-lg bg-primary/10 p-3 border border-primary/20 flex items-center justify-between gap-2">
                          <div>
                            <span className="font-semibold text-primary block text-[11px] uppercase tracking-wider">Suggested Call To Action:</span>
                            <p className="text-xs text-foreground">{ideaResults.strategy.callToAction}</p>
                          </div>
                          <button
                            onClick={() => copy(ideaResults.strategy.callToAction, "cta-copy")}
                            className="shrink-0 text-muted-foreground hover:text-foreground p-1.5"
                          >
                            {copiedIndex === "cta-copy" ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                          </button>
                        </div>
                      </CardContent>
                    </Card>
                  </TabsContent>

                  {/* ========================================================= */}
                  {/* TAB 2: COMPLETE SPOKEN VIDEO SCRIPT */}
                  {/* ========================================================= */}
                  <TabsContent value="script" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <BookOpen className="h-4 w-4 text-primary" /> {ideaResults.script.title}
                          </CardTitle>
                          <CardDescription className="text-xs flex items-center gap-2 mt-0.5">
                            <span>{ideaResults.script.estimatedDurationSeconds}s Estimated Speaking Time</span>
                            <span>&middot;</span>
                            <span>{ideaResults.script.wordCount} Words ({ideaResults.script.speakingRateWpm} WPM Pacing)</span>
                          </CardDescription>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => startEditing("script", ideaResults.script.fullSpokenScript)}
                            className="text-xs h-8 gap-1"
                          >
                            <Edit3 className="h-3 w-3" /> Edit
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleRegenerateSection("script")}
                            className="text-xs h-8 gap-1"
                          >
                            <RefreshCw className="h-3 w-3" /> Regenerate
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => copy(ideaResults.script.fullSpokenScript, "script-full")}
                            className="text-xs h-8 gap-1"
                          >
                            {copiedIndex === "script-full" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                            Copy Full Script
                          </Button>
                          <Button
                            size="sm"
                            onClick={() => handleOpenInAiVideo(ideaResults.script.fullSpokenScript)}
                            className="text-xs h-8 gap-1 bg-gradient-to-r from-primary to-accent text-white"
                          >
                            <Video className="h-3 w-3" /> Send to AI Video
                          </Button>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-3 text-xs leading-relaxed">
                        {editingSection === "script" ? (
                          <div className="space-y-2">
                            <Textarea
                              value={editBuffer}
                              onChange={(e) => setEditBuffer(e.target.value)}
                              rows={10}
                              className="font-mono text-xs leading-relaxed"
                            />
                            <div className="flex gap-2">
                              <Button size="sm" onClick={() => saveEdit("script")} className="h-8 text-xs">
                                Save Changes
                              </Button>
                              <Button size="sm" variant="ghost" onClick={() => setEditingSection(null)} className="h-8 text-xs">
                                Cancel
                              </Button>
                            </div>
                          </div>
                        ) : (
                          <>
                            {/* Pacing Advice Banner */}
                            <div className="rounded-lg bg-amber-500/10 p-2.5 border border-amber-500/20 text-foreground flex items-center gap-2">
                              <Clock className="h-4 w-4 text-amber-400 shrink-0" />
                              <span className="text-[11px]">{ideaResults.script.pacingNotes}</span>
                            </div>

                            {/* Section breakdown */}
                            <div className="space-y-2">
                              <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                                <span className="font-semibold text-amber-400 block mb-0.5">Opening Hook:</span>
                                <p className="font-medium text-foreground">&ldquo;{ideaResults.script.openingHook}&rdquo;</p>
                              </div>

                              <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                                <span className="font-semibold text-muted-foreground block mb-0.5">Introduction:</span>
                                <p className="text-foreground">&ldquo;{ideaResults.script.introduction}&rdquo;</p>
                              </div>

                              {ideaResults.script.mainPoints.map((pt, pIdx) => (
                                <div key={pIdx} className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                                  <span className="font-semibold text-primary">{pt.title}</span>
                                  <p className="text-foreground">{pt.explanation}</p>
                                  <p className="text-muted-foreground italic text-[11px]">👉 {pt.practicalExample}</p>
                                </div>
                              ))}

                              <div className="rounded-lg bg-secondary/30 p-3 border border-border">
                                <span className="font-semibold text-emerald-400 block mb-0.5">Ending &amp; Call To Action:</span>
                                <p className="text-foreground">&ldquo;{ideaResults.script.endingAndCta}&rdquo;</p>
                              </div>
                            </div>

                            {/* Continuous Teleprompter Narration */}
                            <div className="rounded-xl border border-primary/30 bg-card p-4 space-y-2 mt-4">
                              <div className="flex items-center justify-between">
                                <span className="font-semibold text-foreground text-xs flex items-center gap-1.5">
                                  <BookOpen className="h-3.5 w-3.5 text-primary" /> Continuous Teleprompter Script (Word-for-Word)
                                </span>
                                <span className="text-[11px] text-muted-foreground font-mono">
                                  ~{ideaResults.script.estimatedDurationSeconds}s runtime
                                </span>
                              </div>
                              <pre className="whitespace-pre-wrap font-sans text-xs text-foreground/90 leading-relaxed bg-secondary/40 p-3.5 rounded-lg border border-border">
                                {ideaResults.script.fullSpokenScript}
                              </pre>
                            </div>
                          </>
                        )}
                      </CardContent>
                    </Card>
                  </TabsContent>

                  {/* ========================================================= */}
                  {/* TAB 3: SCENE-BY-SCENE VIDEO PRODUCTION GUIDE */}
                  {/* ========================================================= */}
                  <TabsContent value="scenes" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <Video className="h-4 w-4 text-emerald-400" /> Complete Video Production Guide
                          </CardTitle>
                          <CardDescription className="text-xs">
                            {ideaResults.scenes.length} timestamped scenes totaling {ideaResults.metadata.videoDuration}s with exact spoken words and visual directions
                          </CardDescription>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleRegenerateSection("scenes")}
                            className="text-xs h-8 gap-1"
                          >
                            <RefreshCw className="h-3 w-3" /> Regenerate Scenes
                          </Button>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        {ideaResults.scenes.map((scene, sIdx) => (
                          <div
                            key={sIdx}
                            className="rounded-xl border border-border bg-secondary/20 p-4 transition hover:border-primary/40 space-y-3"
                          >
                            {/* Scene Header */}
                            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/60 pb-2.5">
                              <div className="flex items-center gap-2">
                                <Badge className="bg-primary/20 text-primary border-primary/30 font-mono text-[11px]">
                                  {scene.timestamp}
                                </Badge>
                                <span className="font-bold text-foreground text-xs">
                                  Scene {scene.sceneNumber}: {scene.phaseName}
                                </span>
                              </div>
                              <div className="flex items-center gap-1.5">
                                <button
                                  onClick={() =>
                                    copy(
                                      `[SCENE ${scene.sceneNumber}: ${scene.timestamp}]\n\nWHAT TO SHOW: ${scene.whatToShow}\n\nWHAT TO SAY:\n"${scene.whatToSay}"\n\nON-SCREEN TEXT: ${scene.onScreenText}\nCAMERA: ${scene.cameraDirection}\nB-ROLL: ${scene.bRoll}\nAUDIO: ${scene.audio}\nEDITING: ${scene.editingNotes}`,
                                      `scene-${sIdx}`
                                    )
                                  }
                                  className="text-[11px] text-muted-foreground hover:text-foreground flex items-center gap-1 bg-secondary/60 px-2 py-0.5 rounded border border-border"
                                >
                                  {copiedIndex === `scene-${sIdx}` ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                                  Copy Scene
                                </button>
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  onClick={() => handleOpenInAiVideo(scene.whatToShow)}
                                  className="h-6 text-[11px] px-2 text-primary hover:text-primary gap-1"
                                >
                                  <Video className="h-3 w-3" /> Send to Video
                                </Button>
                              </div>
                            </div>

                            {/* 2-Column Scene Details */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1 text-xs">
                              {/* Left: What to Show & Visual Directions */}
                              <div className="rounded-lg border border-border/80 bg-background/60 p-3 space-y-2">
                                <span className="font-bold text-amber-400 text-[11px] uppercase tracking-wider flex items-center gap-1.5">
                                  🎬 WHAT TO SHOW (Visual &amp; Camera)
                                </span>
                                <div className="space-y-1.5 text-foreground/90">
                                  <p>
                                    <strong className="text-muted-foreground">Action &amp; Subject:</strong> {scene.whatToShow}
                                  </p>
                                  <p>
                                    <strong className="text-muted-foreground">Camera Direction:</strong> {scene.cameraDirection}
                                  </p>
                                  <p>
                                    <strong className="text-muted-foreground">On-Screen Graphic:</strong>{" "}
                                    <span className="text-primary font-semibold">{scene.onScreenText}</span>
                                  </p>
                                  <p>
                                    <strong className="text-muted-foreground">B-Roll Footage:</strong> {scene.bRoll}
                                  </p>
                                </div>
                              </div>

                              {/* Right: What to Say & Audio */}
                              <div className="rounded-lg border border-primary/30 bg-primary/5 p-3 space-y-2">
                                <span className="font-bold text-primary text-[11px] uppercase tracking-wider flex items-center gap-1.5">
                                  🎙️ WHAT TO SAY (Exact Spoken Words)
                                </span>
                                <div className="space-y-1.5">
                                  <blockquote className="rounded bg-card/80 p-2.5 font-medium text-foreground text-xs leading-relaxed border-l-2 border-primary italic">
                                    &ldquo;{scene.whatToSay}&rdquo;
                                  </blockquote>
                                  <p className="text-muted-foreground text-[11px]">
                                    <strong className="text-foreground">Audio &amp; Music:</strong> {scene.audio}
                                  </p>
                                  <p className="text-muted-foreground text-[11px]">
                                    <strong className="text-foreground">Editing Notes:</strong> {scene.editingNotes}
                                  </p>
                                </div>
                              </div>
                            </div>

                            {/* Faceless Assets & AI Prompt (Crucial for Faceless & Creator Execution) */}
                            <div className="rounded-lg border border-border/60 bg-secondary/30 p-2.5 space-y-1.5 text-xs">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <span className="font-semibold text-muted-foreground text-[11px]">
                                  Stock Footage Search Terms:
                                </span>
                                <div className="flex flex-wrap gap-1">
                                  {scene.stockFootageTerms.map((term, tIdx) => (
                                    <Badge key={tIdx} variant="secondary" className="text-[10px] bg-secondary/80">
                                      {term}
                                    </Badge>
                                  ))}
                                </div>
                              </div>
                              <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-border/40">
                                <p className="text-[11px] text-muted-foreground truncate max-w-md">
                                  <strong className="text-purple-400">Scene Image Prompt:</strong> {scene.imageGenerationPrompt}
                                </p>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  onClick={() => handleOpenInAiImage(scene.imageGenerationPrompt)}
                                  className="h-6 text-[10px] gap-1 text-purple-400 hover:text-purple-300"
                                >
                                  <ImageIcon className="h-2.5 w-2.5" /> Open in AI Image
                                </Button>
                              </div>
                            </div>
                          </div>
                        ))}
                      </CardContent>
                    </Card>
                  </TabsContent>

                  {/* ========================================================= */}
                  {/* TAB 4: YOUTUBE SHORTS */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("youtube") && ideaResults.platformContent.youtubeShorts && (
                    <TabsContent value="youtube" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-red-500">
                            <Youtube className="h-4 w-4" /> YouTube Shorts Package
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("youtubeShorts")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() =>
                                copy(
                                  `TITLE: ${ideaResults.platformContent.youtubeShorts?.videoTitle}\n\nHOOK: "${ideaResults.platformContent.youtubeShorts?.openingHook}"\n\nDESCRIPTION:\n${ideaResults.platformContent.youtubeShorts?.description}\n\nHASHTAGS: ${ideaResults.platformContent.youtubeShorts?.hashtags.join(" ")}\n\nPINNED COMMENT: ${ideaResults.platformContent.youtubeShorts?.pinnedComment}`,
                                  "yt-all"
                                )
                              }
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "yt-all" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy YouTube Package
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 space-y-1">
                            <span className="font-semibold text-red-400 text-xs block">Optimized Video Title:</span>
                            <p className="text-sm font-medium text-foreground">{ideaResults.platformContent.youtubeShorts.videoTitle}</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <span className="font-semibold text-muted-foreground text-xs block">Opening Hook:</span>
                            <p className="text-foreground italic">&ldquo;{ideaResults.platformContent.youtubeShorts.openingHook}&rdquo;</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-muted-foreground text-xs">Video Description &amp; Chapters:</span>
                              <button
                                onClick={() => startEditing("youtube", ideaResults.platformContent.youtubeShorts?.description || "")}
                                className="text-[11px] text-muted-foreground hover:text-foreground flex items-center gap-1"
                              >
                                <Edit3 className="h-3 w-3" /> Edit Description
                              </button>
                            </div>
                            {editingSection === "youtube" ? (
                              <div className="space-y-2 mt-2">
                                <Textarea
                                  value={editBuffer}
                                  onChange={(e) => setEditBuffer(e.target.value)}
                                  rows={6}
                                  className="text-xs"
                                />
                                <div className="flex gap-2">
                                  <Button size="sm" onClick={() => saveEdit("youtube")} className="h-7 text-xs">
                                    Save
                                  </Button>
                                  <Button size="sm" variant="ghost" onClick={() => setEditingSection(null)} className="h-7 text-xs">
                                    Cancel
                                  </Button>
                                </div>
                              </div>
                            ) : (
                              <pre className="whitespace-pre-wrap font-sans text-xs text-foreground/90 bg-secondary/40 p-3 rounded border border-border">
                                {ideaResults.platformContent.youtubeShorts.description}
                              </pre>
                            )}
                          </div>

                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                              <span className="font-semibold text-muted-foreground text-xs block">Thumbnail Concept:</span>
                              <p className="text-foreground">{ideaResults.platformContent.youtubeShorts.thumbnailConcept}</p>
                            </div>
                            <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                              <span className="font-semibold text-muted-foreground text-xs block">Pinned Comment:</span>
                              <p className="text-foreground">{ideaResults.platformContent.youtubeShorts.pinnedComment}</p>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 5: INSTAGRAM REELS */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("instagram") && ideaResults.platformContent.instagramReels && (
                    <TabsContent value="instagram" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-pink-500">
                            <Instagram className="h-4 w-4" /> Instagram Reels Package
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("instagramReels")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() =>
                                copy(
                                  `COVER TEXT: ${ideaResults.platformContent.instagramReels?.coverText}\n\nHOOK: "${ideaResults.platformContent.instagramReels?.reelHook}"\n\nCAPTION:\n${ideaResults.platformContent.instagramReels?.caption}\n\nHASHTAGS: ${ideaResults.platformContent.instagramReels?.hashtags.join(" ")}`,
                                  "ig-all"
                                )
                              }
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "ig-all" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy Reel Package
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div className="rounded-lg border border-pink-500/20 bg-pink-500/5 p-3 space-y-1">
                              <span className="font-semibold text-pink-400 text-xs block">Reels Cover Text:</span>
                              <p className="text-sm font-bold text-foreground">{ideaResults.platformContent.instagramReels.coverText}</p>
                            </div>
                            <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                              <span className="font-semibold text-muted-foreground text-xs block">Reel Opening Hook:</span>
                              <p className="text-foreground italic">&ldquo;{ideaResults.platformContent.instagramReels.reelHook}&rdquo;</p>
                            </div>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-muted-foreground text-xs">Caption &amp; Hashtags:</span>
                              <button
                                onClick={() => startEditing("instagram", ideaResults.platformContent.instagramReels?.caption || "")}
                                className="text-[11px] text-muted-foreground hover:text-foreground flex items-center gap-1"
                              >
                                <Edit3 className="h-3 w-3" /> Edit Caption
                              </button>
                            </div>
                            {editingSection === "instagram" ? (
                              <div className="space-y-2 mt-2">
                                <Textarea
                                  value={editBuffer}
                                  onChange={(e) => setEditBuffer(e.target.value)}
                                  rows={8}
                                  className="text-xs"
                                />
                                <div className="flex gap-2">
                                  <Button size="sm" onClick={() => saveEdit("instagram")} className="h-7 text-xs">
                                    Save
                                  </Button>
                                  <Button size="sm" variant="ghost" onClick={() => setEditingSection(null)} className="h-7 text-xs">
                                    Cancel
                                  </Button>
                                </div>
                              </div>
                            ) : (
                              <pre className="whitespace-pre-wrap font-sans text-xs text-foreground/90 bg-secondary/40 p-3.5 rounded border border-border">
                                {ideaResults.platformContent.instagramReels.caption}
                              </pre>
                            )}
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 6: TIKTOK */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("tiktok") && ideaResults.platformContent.tiktok && (
                    <TabsContent value="tiktok" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-emerald-400">
                            <Flame className="h-4 w-4 text-emerald-400" /> TikTok Native Suite
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("tiktok")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() =>
                                copy(
                                  `TIKTOK HOOK: "${ideaResults.platformContent.tiktok?.nativeHook}"\n\nCAPTION: ${ideaResults.platformContent.tiktok?.caption}\n\nCOMMENT QUESTION: ${ideaResults.platformContent.tiktok?.commentQuestion}`,
                                  "tt-all"
                                )
                              }
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "tt-all" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy TikTok Content
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 space-y-1">
                            <span className="font-semibold text-emerald-400 text-xs block">Native TikTok Hook:</span>
                            <p className="text-sm font-medium text-foreground">&ldquo;{ideaResults.platformContent.tiktok.nativeHook}&rdquo;</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <span className="font-semibold text-muted-foreground text-xs block">Visual &amp; Filming Plan:</span>
                            <p className="text-foreground">{ideaResults.platformContent.tiktok.visualPlan}</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <span className="font-semibold text-muted-foreground text-xs block">Caption &amp; Tags:</span>
                            <p className="text-foreground">{ideaResults.platformContent.tiktok.caption}</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <span className="font-semibold text-primary text-xs block">Comment-Engagement Question:</span>
                            <p className="text-foreground font-medium">{ideaResults.platformContent.tiktok.commentQuestion}</p>
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 7: LINKEDIN */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("linkedin") && ideaResults.platformContent.linkedin && (
                    <TabsContent value="linkedin" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-blue-500">
                            <Linkedin className="h-4 w-4" /> LinkedIn Authority Post
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("linkedin")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => copy(ideaResults.platformContent.linkedin?.postCaption || "", "li-copy")}
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "li-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy LinkedIn Post
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="rounded-lg border border-blue-500/20 bg-blue-500/5 p-3 space-y-1">
                            <span className="font-semibold text-blue-400 text-xs block">Professional Opening Line:</span>
                            <p className="text-sm font-medium text-foreground">{ideaResults.platformContent.linkedin.professionalOpeningLine}</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-muted-foreground text-xs">Insightful Post Content:</span>
                              <button
                                onClick={() => startEditing("linkedin", ideaResults.platformContent.linkedin?.postCaption || "")}
                                className="text-[11px] text-muted-foreground hover:text-foreground flex items-center gap-1"
                              >
                                <Edit3 className="h-3 w-3" /> Edit Post
                              </button>
                            </div>
                            {editingSection === "linkedin" ? (
                              <div className="space-y-2 mt-2">
                                <Textarea
                                  value={editBuffer}
                                  onChange={(e) => setEditBuffer(e.target.value)}
                                  rows={10}
                                  className="text-xs"
                                />
                                <div className="flex gap-2">
                                  <Button size="sm" onClick={() => saveEdit("linkedin")} className="h-7 text-xs">
                                    Save
                                  </Button>
                                  <Button size="sm" variant="ghost" onClick={() => setEditingSection(null)} className="h-7 text-xs">
                                    Cancel
                                  </Button>
                                </div>
                              </div>
                            ) : (
                              <pre className="whitespace-pre-wrap font-sans text-xs text-foreground leading-relaxed bg-secondary/40 p-4 rounded-xl border border-border">
                                {ideaResults.platformContent.linkedin.postCaption}
                              </pre>
                            )}
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 8: FACEBOOK */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("facebook") && ideaResults.platformContent.facebook && (
                    <TabsContent value="facebook" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-indigo-400">
                            <Facebook className="h-4 w-4" /> Facebook Content &amp; Caption
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("facebook")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() =>
                                copy(
                                  `TITLE: ${ideaResults.platformContent.facebook?.suggestedTitle}\n\nPOST:\n${ideaResults.platformContent.facebook?.postCaption}`,
                                  "fb-copy"
                                )
                              }
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "fb-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy Facebook Post
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="rounded-lg border border-indigo-500/20 bg-indigo-500/5 p-3 space-y-1">
                            <span className="font-semibold text-indigo-400 text-xs block">Suggested Facebook Title:</span>
                            <p className="text-sm font-medium text-foreground">{ideaResults.platformContent.facebook.suggestedTitle}</p>
                          </div>

                          <div className="rounded-lg bg-secondary/30 p-3 border border-border space-y-1">
                            <span className="font-semibold text-muted-foreground text-xs block">Post Caption:</span>
                            <pre className="whitespace-pre-wrap font-sans text-xs text-foreground leading-relaxed bg-secondary/40 p-4 rounded-xl border border-border">
                              {ideaResults.platformContent.facebook.postCaption}
                            </pre>
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 9: X (TWITTER) */}
                  {/* ========================================================= */}
                  {selectedPlatforms.includes("x") && ideaResults.platformContent.x && (
                    <TabsContent value="x" className="space-y-4 pt-2">
                      <Card className="border-border">
                        <CardHeader className="pb-3 flex flex-row items-center justify-between">
                          <CardTitle className="text-sm font-semibold flex items-center gap-2 text-sky-400">
                            <Twitter className="h-4 w-4" /> X Thread &amp; Video Concept
                          </CardTitle>
                          <div className="flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleRegenerateSection("x")}
                              className="text-xs h-8 gap-1"
                            >
                              <RefreshCw className="h-3 w-3" /> Regenerate
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() =>
                                copy(
                                  ideaResults.platformContent.x?.thread.join("\n\n---\n\n") || "",
                                  "x-thread-all"
                                )
                              }
                              className="text-xs h-8 gap-1"
                            >
                              {copiedIndex === "x-thread-all" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                              Copy Full Thread
                            </Button>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-3 text-xs leading-relaxed">
                          <div className="rounded-lg border border-sky-400/20 bg-sky-400/5 p-3 space-y-1">
                            <span className="font-semibold text-sky-400 text-xs block">Concise Post Text:</span>
                            <p className="text-xs text-foreground">{ideaResults.platformContent.x.concisePostText}</p>
                          </div>

                          <div className="space-y-2 pt-1">
                            <span className="font-semibold text-foreground text-xs block">
                              5-Tweet Educational Thread:
                            </span>
                            {ideaResults.platformContent.x.thread.map((tweet, tIdx) => (
                              <div
                                key={tIdx}
                                className="flex items-start justify-between gap-3 rounded-lg border border-border bg-secondary/30 p-3.5 transition hover:border-sky-400/40"
                              >
                                <div className="space-y-1">
                                  <Badge variant="outline" className="text-[10px] text-sky-400 border-sky-400/30">
                                    Tweet {tIdx + 1}/5
                                  </Badge>
                                  <p className="whitespace-pre-line text-xs leading-relaxed text-foreground pt-1">
                                    {tweet}
                                  </p>
                                </div>
                                <button
                                  onClick={() => copy(tweet, `tweet-${tIdx}`)}
                                  className="shrink-0 rounded p-1.5 text-muted-foreground transition hover:bg-secondary hover:text-foreground"
                                  title="Copy tweet"
                                >
                                  {copiedIndex === `tweet-${tIdx}` ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                                </button>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  )}

                  {/* ========================================================= */}
                  {/* TAB 10: CAPTIONS & SUBTITLES */}
                  {/* ========================================================= */}
                  <TabsContent value="captions" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <FileText className="h-4 w-4 text-teal-400" /> Captions &amp; Subtitle Transcript
                          </CardTitle>
                          <CardDescription className="text-xs">
                            Standard SRT formatted timecoded subtitles for CapCut, Premiere, and social uploads
                          </CardDescription>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => copy(ideaResults.additionalAssets.captionsTranscript, "srt-copy")}
                            className="text-xs h-8 gap-1"
                          >
                            {copiedIndex === "srt-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                            Copy SRT Subtitles
                          </Button>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-3 text-xs leading-relaxed">
                        <pre className="whitespace-pre-wrap font-mono text-[11px] text-foreground/90 bg-secondary/40 p-4 rounded-xl border border-border max-h-96 overflow-y-auto">
                          {ideaResults.additionalAssets.captionsTranscript}
                        </pre>
                      </CardContent>
                    </Card>
                  </TabsContent>

                  {/* ========================================================= */}
                  {/* TAB 11: THUMBNAIL & VISUAL PROMPTS */}
                  {/* ========================================================= */}
                  <TabsContent value="prompts" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <ImageIcon className="h-4 w-4 text-purple-400" /> Thumbnail &amp; AI Image Prompts
                          </CardTitle>
                          <CardDescription className="text-xs">
                            Detailed visual prompts ready for AI Image generation and creative design
                          </CardDescription>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-4 text-xs leading-relaxed">
                        {/* Thumbnail Concept Prompt */}
                        <div className="rounded-xl border border-purple-500/30 bg-purple-500/5 p-4 space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-purple-400 text-xs flex items-center gap-1.5">
                              <Sparkles className="h-3.5 w-3.5" /> High-Impact YouTube / Reel Thumbnail Prompt
                            </span>
                            <div className="flex items-center gap-1.5">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => copy(ideaResults.additionalAssets.thumbnailImagePrompt, "thumb-copy")}
                                className="h-7 text-[11px] gap-1"
                              >
                                {copiedIndex === "thumb-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                                Copy Prompt
                              </Button>
                              <Button
                                size="sm"
                                onClick={() => handleOpenInAiImage(ideaResults.additionalAssets.thumbnailImagePrompt)}
                                className="h-7 text-[11px] gap-1 bg-gradient-to-r from-purple-500 to-indigo-500 text-white"
                              >
                                <ImageIcon className="h-3 w-3" /> Generate in AI Image
                              </Button>
                            </div>
                          </div>
                          <p className="text-foreground leading-relaxed bg-background/60 p-3 rounded-lg border border-border">
                            {ideaResults.additionalAssets.thumbnailImagePrompt}
                          </p>
                        </div>

                        {/* 3 Alternative Titles */}
                        <div className="space-y-2">
                          <span className="font-semibold text-foreground text-xs block">
                            Three High-CTR Alternative Video Titles:
                          </span>
                          {ideaResults.additionalAssets.alternativeTitles.map((t, i) => (
                            <div
                              key={i}
                              className="flex items-center justify-between gap-2 rounded-lg bg-secondary/30 p-2.5 border border-border"
                            >
                              <div className="flex items-center gap-2">
                                <Badge variant="outline" className="text-[10px] font-mono">Title {i + 1}</Badge>
                                <span className="font-medium text-foreground">{t}</span>
                              </div>
                              <button
                                onClick={() => copy(t, `title-${i}`)}
                                className="text-muted-foreground hover:text-foreground p-1"
                              >
                                {copiedIndex === `title-${i}` ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                              </button>
                            </div>
                          ))}
                        </div>

                        {/* 5 Alternative Hooks */}
                        <div className="space-y-2">
                          <span className="font-semibold text-foreground text-xs block">
                            Five Alternative Viral Hooks:
                          </span>
                          {ideaResults.additionalAssets.alternativeHooks.map((h, i) => (
                            <div
                              key={i}
                              className="flex items-center justify-between gap-2 rounded-lg bg-secondary/30 p-2.5 border border-border"
                            >
                              <div className="flex items-center gap-2">
                                <Badge variant="outline" className="text-[10px] font-mono text-amber-400 border-amber-400/30">Hook {i + 1}</Badge>
                                <span className="text-foreground italic">&ldquo;{h}&rdquo;</span>
                              </div>
                              <button
                                onClick={() => copy(h, `v-hook-${i}`)}
                                className="text-muted-foreground hover:text-foreground p-1"
                              >
                                {copiedIndex === `v-hook-${i}` ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                              </button>
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  </TabsContent>

                  {/* ========================================================= */}
                  {/* TAB 12: PUBLISHING CHECKLIST */}
                  {/* ========================================================= */}
                  <TabsContent value="checklist" className="space-y-4 pt-2">
                    <Card className="border-border">
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <div>
                          <CardTitle className="text-sm font-semibold flex items-center gap-2">
                            <CheckSquare className="h-4 w-4 text-green-400" /> Equipment &amp; Publishing Checklist
                          </CardTitle>
                          <CardDescription className="text-xs">
                            Step-by-step verification before recording, editing, and publishing
                          </CardDescription>
                        </div>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            copy(
                              `EQUIPMENT:\n${ideaResults.additionalAssets.propsAndTools.map((p) => `• ${p}`).join("\n")}\n\nPRE-RECORDING:\n${ideaResults.additionalAssets.publishingChecklist.preRecording.map((c) => `[ ] ${c}`).join("\n")}\n\nRECORDING:\n${ideaResults.additionalAssets.publishingChecklist.recording.map((c) => `[ ] ${c}`).join("\n")}\n\nEDITING:\n${ideaResults.additionalAssets.publishingChecklist.editing.map((c) => `[ ] ${c}`).join("\n")}\n\nPUBLISHING:\n${ideaResults.additionalAssets.publishingChecklist.publishing.map((c) => `[ ] ${c}`).join("\n")}`,
                              "chk-copy"
                            )
                          }
                          className="text-xs h-8 gap-1"
                        >
                          {copiedIndex === "chk-copy" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                          Copy Checklist
                        </Button>
                      </CardHeader>
                      <CardContent className="space-y-4 text-xs leading-relaxed">
                        {/* Props and Equipment */}
                        <div className="rounded-lg bg-secondary/30 p-3.5 border border-border space-y-2">
                          <span className="font-semibold text-foreground flex items-center gap-1.5">
                            <Camera className="h-4 w-4 text-primary" /> Recording Gear &amp; Tool Requirements:
                          </span>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                            {ideaResults.additionalAssets.propsAndTools.map((item, i) => (
                              <div key={i} className="flex items-center gap-2 text-foreground/90">
                                <span className="h-1.5 w-1.5 rounded-full bg-primary shrink-0" />
                                <span>{item}</span>
                              </div>
                            ))}
                          </div>
                        </div>

                        {/* Interactive Checklist Phases */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div className="rounded-lg bg-secondary/20 p-3 border border-border space-y-2">
                            <span className="font-bold text-amber-400 text-[11px] uppercase tracking-wider block">
                              1. Pre-Recording Prep
                            </span>
                            <div className="space-y-1.5">
                              {ideaResults.additionalAssets.publishingChecklist.preRecording.map((item, i) => (
                                <label key={i} className="flex items-start gap-2 text-foreground cursor-pointer">
                                  <input type="checkbox" className="mt-0.5 rounded border-border" />
                                  <span>{item}</span>
                                </label>
                              ))}
                            </div>
                          </div>

                          <div className="rounded-lg bg-secondary/20 p-3 border border-border space-y-2">
                            <span className="font-bold text-primary text-[11px] uppercase tracking-wider block">
                              2. During Recording
                            </span>
                            <div className="space-y-1.5">
                              {ideaResults.additionalAssets.publishingChecklist.recording.map((item, i) => (
                                <label key={i} className="flex items-start gap-2 text-foreground cursor-pointer">
                                  <input type="checkbox" className="mt-0.5 rounded border-border" />
                                  <span>{item}</span>
                                </label>
                              ))}
                            </div>
                          </div>

                          <div className="rounded-lg bg-secondary/20 p-3 border border-border space-y-2">
                            <span className="font-bold text-pink-400 text-[11px] uppercase tracking-wider block">
                              3. Post-Production &amp; Editing
                            </span>
                            <div className="space-y-1.5">
                              {ideaResults.additionalAssets.publishingChecklist.editing.map((item, i) => (
                                <label key={i} className="flex items-start gap-2 text-foreground cursor-pointer">
                                  <input type="checkbox" className="mt-0.5 rounded border-border" />
                                  <span>{item}</span>
                                </label>
                              ))}
                            </div>
                          </div>

                          <div className="rounded-lg bg-secondary/20 p-3 border border-border space-y-2">
                            <span className="font-bold text-emerald-400 text-[11px] uppercase tracking-wider block">
                              4. Platform Publishing
                            </span>
                            <div className="space-y-1.5">
                              {ideaResults.additionalAssets.publishingChecklist.publishing.map((item, i) => (
                                <label key={i} className="flex items-start gap-2 text-foreground cursor-pointer">
                                  <input type="checkbox" className="mt-0.5 rounded border-border" />
                                  <span>{item}</span>
                                </label>
                              ))}
                            </div>
                          </div>
                        </div>

                        {/* Verification & Safety Notes */}
                        <div className="rounded-lg bg-amber-500/10 border border-amber-500/30 p-3 space-y-1.5">
                          <span className="font-semibold text-amber-400 text-xs flex items-center gap-1.5">
                            <ShieldCheck className="h-4 w-4" /> Fact-Checking &amp; Accuracy Verification Notes:
                          </span>
                          <div className="space-y-1">
                            {ideaResults.additionalAssets.verificationNotes.map((v, i) => (
                              <p key={i} className="text-foreground/90 text-xs">
                                {v}
                              </p>
                            ))}
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  </TabsContent>
                </Tabs>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ========================================================= */}
      {/* MODE 2: REPURPOSE EXISTING CONTENT (Preserved) */}
      {/* ========================================================= */}
      {activeMode === "repurpose" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
          <Card className="lg:col-span-2 h-fit border-border">
            <CardHeader>
              <CardTitle className="text-base">Source content</CardTitle>
              <CardDescription>Text, transcript, or a draft to transform into social posts</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea
                rows={10}
                placeholder="Paste your transcript, blog draft, or a quick script..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
              />
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-muted-foreground">Target platform</p>
                  <Select
                    value={platform}
                    onValueChange={(v) => {
                      setPlatform(v);
                      setSelectedPlatformPreview(v);
                    }}
                  >
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="instagram">Instagram</SelectItem>
                      <SelectItem value="youtube">YouTube</SelectItem>
                      <SelectItem value="twitter">X / Twitter</SelectItem>
                      <SelectItem value="linkedin">LinkedIn</SelectItem>
                      <SelectItem value="blog">Blog</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <p className="text-xs font-medium text-muted-foreground">Tone</p>
                  <Select value={tone} onValueChange={setTone}>
                    <SelectTrigger className="h-9 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="energetic">Energetic 🔥</SelectItem>
                      <SelectItem value="professional">Professional 👔</SelectItem>
                      <SelectItem value="witty">Witty 💡</SelectItem>
                      <SelectItem value="calm">Calm 🌿</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <Button className="w-full font-semibold" size="lg" onClick={handleRepurposeGenerate} disabled={loading}>
                {loading ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : <Sparkles className="h-4 w-4 mr-2" />}
                {loading ? "Generating..." : "Generate content"}
              </Button>
            </CardContent>
          </Card>

          <div className="space-y-6 lg:col-span-3">
            <Tabs defaultValue="summary">
              <div className="flex items-center justify-between gap-2 overflow-x-auto border-b border-border pb-2">
                <TabsList className="w-full justify-start overflow-x-auto bg-secondary/50">
                  <TabsTrigger value="summary">Summary</TabsTrigger>
                  <TabsTrigger value="caption">Captions</TabsTrigger>
                  <TabsTrigger value="hashtags">Hashtags</TabsTrigger>
                  <TabsTrigger value="social">Social Posts</TabsTrigger>
                  <TabsTrigger value="blog">Blog Draft</TabsTrigger>
                </TabsList>
                {results && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={downloadRepurposedAll}
                    className="shrink-0 gap-1.5 text-xs h-8"
                  >
                    <Download className="h-3.5 w-3.5" /> Export All
                  </Button>
                )}
              </div>

              {(["summary", "caption", "hashtags", "social"] as const).map((key) => (
                <TabsContent key={key} value={key}>
                  <Card>
                    <CardContent className="space-y-3 p-5">
                      {loading &&
                        Array.from({ length: 3 }).map((_, i) => (
                          <Skeleton key={i} className="h-16 w-full rounded-lg" />
                        ))}
                      {!loading && !results && (
                        <p className="py-12 text-center text-sm text-muted-foreground">
                          Your generated {key} based on your source text will appear here.
                        </p>
                      )}
                      {!loading && results && key === "hashtags" && (
                        <div className="space-y-4">
                          <div className="flex flex-wrap gap-2">
                            {results.hashtags.map((tag, i) => (
                              <Badge
                                key={i}
                                variant="secondary"
                                className="cursor-pointer text-xs transition hover:bg-primary/20 hover:text-primary py-1 px-2.5"
                                onClick={() => copy(tag, `tag-${i}`)}
                              >
                                {tag}
                              </Badge>
                            ))}
                          </div>
                          <Button
                            variant="outline"
                            size="sm"
                            className="text-xs"
                            onClick={() => copy(results.hashtags.join(" "), "all-tags")}
                          >
                            {copiedIndex === "all-tags" ? <Check className="h-3.5 w-3.5 text-success mr-1" /> : <Copy className="h-3.5 w-3.5 mr-1" />}
                            Copy All Hashtags
                          </Button>
                        </div>
                      )}
                      {!loading && results && key !== "hashtags" && (
                        <div className="space-y-3">
                          {results[key]?.map((item, i) => (
                            <div
                              key={i}
                              className="group relative rounded-lg border border-border bg-secondary/30 p-4 transition hover:border-primary/40"
                            >
                              <pre className="whitespace-pre-wrap font-sans text-xs md:text-sm text-foreground leading-relaxed pr-8">
                                {item}
                              </pre>
                              <button
                                onClick={() => copy(item, `${key}-${i}`)}
                                className="absolute right-3 top-3 rounded p-1 text-muted-foreground transition hover:text-foreground"
                                title="Copy"
                              >
                                {copiedIndex === `${key}-${i}` ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </TabsContent>
              ))}

              <TabsContent value="blog">
                <Card>
                  <CardContent className="p-5">
                    {loading && <Skeleton className="h-48 w-full rounded-lg" />}
                    {!loading && !results && (
                      <p className="py-12 text-center text-sm text-muted-foreground">
                        Your generated blog draft will appear here.
                      </p>
                    )}
                    {!loading && results && results.blog && (
                      <div className="space-y-3">
                        <div className="flex justify-end">
                          <Button
                            variant="outline"
                            size="sm"
                            className="text-xs"
                            onClick={() => copy(results.blog || "", "blog-copy")}
                          >
                            {copiedIndex === "blog-copy" ? <Check className="h-3.5 w-3.5 text-success mr-1" /> : <Copy className="h-3.5 w-3.5 mr-1" />}
                            Copy Blog Article
                          </Button>
                        </div>
                        <pre className="whitespace-pre-wrap font-sans text-xs md:text-sm text-foreground leading-relaxed bg-secondary/30 p-4 rounded-xl border border-border">
                          {results.blog}
                        </pre>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      )}
    </div>
  );
}
