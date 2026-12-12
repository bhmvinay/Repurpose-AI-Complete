"use client";
import { create } from "zustand";
import type { GeneratedContentResults } from "@/lib/ai-generator";

export type WorkflowStep =
  | "upload"
  | "transcribe"
  | "summary"
  | "caption"
  | "hashtags"
  | "social"
  | "translate"
  | "video"
  | "export";

interface ContentState {
  activeStep: WorkflowStep;
  completedSteps: WorkflowStep[];
  isProcessing: boolean;
  fileName: string | null;
  fileUrl: string | null;
  fileType: "video" | "audio" | "text" | null;
  fileSize: number | null;
  sourceText: string;
  generatedContent: GeneratedContentResults | null;
  videoUrl: string | null;
  youtubeUrl?: string | null;
  youtubeId?: string | null;
  thumbnail?: string | null;

  setActiveStep: (step: WorkflowStep) => void;
  completeStep: (step: WorkflowStep) => void;
  setProcessing: (v: boolean) => void;
  setFileName: (name: string | null) => void;
  setSourceText: (text: string) => void;
  setGeneratedContent: (content: GeneratedContentResults) => void;
  setVideoUrl: (url: string | null) => void;
  setUploadedMedia: (media: {
    name: string;
    url?: string | null;
    type?: "video" | "audio" | "text" | null;
    size?: number | null;
    text?: string;
    youtubeUrl?: string | null;
    youtubeId?: string | null;
    thumbnail?: string | null;
  }) => void;
  reset: () => void;
}

export const WORKFLOW_STEPS: { id: WorkflowStep; label: string }[] = [
  { id: "upload", label: "Upload" },
  { id: "transcribe", label: "Speech to Text" },
  { id: "summary", label: "Summary" },
  { id: "caption", label: "Caption" },
  { id: "hashtags", label: "Hashtags" },
  { id: "social", label: "Social Posts" },
  { id: "translate", label: "Translation" },
  { id: "video", label: "Text-to-Video" },
  { id: "export", label: "Export" },
];

export const useContentStore = create<ContentState>((set) => ({
  activeStep: "upload",
  completedSteps: [],
  isProcessing: false,
  fileName: null,
  fileUrl: null,
  fileType: null,
  fileSize: null,
  sourceText: "",
  generatedContent: null,
  videoUrl: null,
  youtubeUrl: null,
  youtubeId: null,
  thumbnail: null,

  setActiveStep: (step) => set({ activeStep: step }),
  completeStep: (step) =>
    set((s) => ({
      completedSteps: Array.from(new Set([...s.completedSteps, step])),
    })),
  setProcessing: (v) => set({ isProcessing: v }),
  setFileName: (name) => set({ fileName: name }),
  setSourceText: (text) => set({ sourceText: text }),
  setGeneratedContent: (content) => set({ generatedContent: content }),
  setVideoUrl: (url) => set({ videoUrl: url }),

  setUploadedMedia: (media) =>
    set({
      fileName: media.name,
      fileUrl: media.url || null,
      fileType: media.type || "text",
      fileSize: media.size || null,
      youtubeUrl: media.youtubeUrl || null,
      youtubeId: media.youtubeId || null,
      thumbnail: media.thumbnail || null,
      sourceText:
        media.text ||
        `Content extracted from ${media.name}. This recording discusses core strategic insights, audience engagement frameworks, and actionable creative workflows.`,
      activeStep: "upload",
      completedSteps: ["upload"],
    }),

  reset: () =>
    set({
      activeStep: "upload",
      completedSteps: [],
      isProcessing: false,
      fileName: null,
      fileUrl: null,
      fileType: null,
      fileSize: null,
      sourceText: "",
      generatedContent: null,
      videoUrl: null,
      youtubeUrl: null,
      youtubeId: null,
      thumbnail: null,
    }),
}));
