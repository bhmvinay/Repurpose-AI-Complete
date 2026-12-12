"use client";

import { useState, useRef, useEffect, useCallback, useMemo, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";
import { videoEditorApi } from "@/lib/api";
import {
  Scissors,
  Play,
  Pause,
  RotateCcw,
  RotateCw,
  Volume2,
  VolumeX,
  Download,
  UploadCloud,
  Music,
  Type,
  Image as ImageIcon,
  Palette,
  Film,
  Zap,
  Sliders,
  CheckCircle2,
  RefreshCw,
  Split,
  Undo2,
  Redo2,
  Trash2,
  Copy,
  Plus,
  Eye,
  Sparkles,
  Layers,
  Radio,
  FileText,
  Languages,
  Mic,
  MicOff,
  Disc,
  Save,
  Check,
  Smartphone,
  AlertCircle,
  Clock,
  Settings2,
} from "lucide-react";

// Default local sample video that avoids 403 / black screen
const DEFAULT_SAMPLE_VIDEO = "/media/samples/sample_video.mp4";

// Preset Background Music Library
const MUSIC_TRACKS = [
  { id: "lofi", name: "Upbeat Creator Lofi", mood: "Relaxed & Engaging", freq: 146.83 },
  { id: "epic", name: "Cinematic Pulse", mood: "High Energy & Dramatic", freq: 110.0 },
  { id: "tech", name: "Modern Tech Groove", mood: "Corporate & Inspiring", freq: 130.81 },
  { id: "acoustic", name: "Chill Acoustic Sun", mood: "Warm & Friendly", freq: 164.81 },
  { id: "synth", name: "Cyberpunk Synthwave", mood: "Futuristic & Pumping", freq: 98.0 },
];

// Sound Effects Presets
const SFX_PRESETS = [
  { id: "whoosh", name: "Quick Whoosh", type: "transition", freq: 320 },
  { id: "pop", name: "Bubble Pop", type: "ui", freq: 580 },
  { id: "ding", name: "Success Bell", type: "notification", freq: 880 },
  { id: "swoosh", name: "Air Swoosh", type: "movement", freq: 240 },
  { id: "impact", name: "Bass Impact", type: "dramatic", freq: 65 },
  { id: "click", name: "Camera Shutter", type: "foley", freq: 1200 },
];

// Color Grading LUT Presets
const LUT_PRESETS = [
  { id: "none", name: "Natural Studio (Default)", brightness: 1, contrast: 1, saturation: 1, filter: "" },
  { id: "teal-orange", name: "Moody Teal & Orange", brightness: 1.05, contrast: 1.2, saturation: 1.25, filter: "sepia(18%) hue-rotate(175deg)" },
  { id: "vibrant", name: "Vibrant Social Pop", brightness: 1.08, contrast: 1.15, saturation: 1.45, filter: "saturate(1.4)" },
  { id: "vintage", name: "Vintage Warm 90s", brightness: 1.02, contrast: 1.1, saturation: 0.9, filter: "sepia(25%) brightness(1.05)" },
  { id: "noir", name: "Cinematic Noir B&W", brightness: 0.95, contrast: 1.35, saturation: 0, filter: "grayscale(100%) contrast(1.3)" },
  { id: "cyberpunk", name: "Cyberpunk Neon", brightness: 1.1, contrast: 1.3, saturation: 1.6, filter: "hue-rotate(290deg) saturate(1.5)" },
  { id: "golden", name: "Golden Hour Sunset", brightness: 1.06, contrast: 1.08, saturation: 1.3, filter: "sepia(35%) hue-rotate(345deg)" },
];

export interface VideoClip {
  id: string;
  sourceUrl: string;
  name: string;
  trimStart: number;
  trimEnd: number;
  duration: number;
  speed: number;
  volume: number;
  rotateDeg: number;
  flipH: boolean;
  flipV: boolean;
  cropScale: number;
  mediaType?: "video" | "image";
  isReversed?: boolean;
}

export interface SubtitleItem {
  id: string;
  start: number;
  end: number;
  text: string;
  words?: { word: string; start: number; end: number }[];
}

export interface CustomTextItem {
  id: string;
  text: string;
  start: number;
  end: number;
  fontSize: number;
  fontFamily: string;
  color: string;
  outlineColor: string;
  outlineWidth: number;
  hasShadow: boolean;
  shadowColor: string;
  positionY: "top" | "center" | "bottom";
  alignment: "left" | "center" | "right";
}

export interface UploadedMediaItem {
  id: string;
  name: string;
  url: string;
  thumbnailUrl?: string | null;
  type: "video" | "image" | "audio";
  duration: number;
  fileSize?: number;
}

function VideoEditorContent() {
  const searchParams = useSearchParams();
  const { toast } = useToast();

  // Project state - Renamed to Video Editor
  const [projectId, setProjectId] = useState<string | null>(null);
  const [projectTitle, setProjectTitle] = useState<string>(() => {
    const qPrompt = searchParams.get("prompt");
    return qPrompt ? decodeURIComponent(qPrompt) : "Video Editor";
  });
  const [isSavingDraft, setIsSavingDraft] = useState(false);
  const [lastSavedTime, setLastSavedTime] = useState<string | null>(null);

  // Playback & Timing
  const [duration, setDuration] = useState<number>(60);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [isMuted, setIsMuted] = useState<boolean>(false);
  const [masterVolume, setMasterVolume] = useState<number>(100);
  const [timelineZoom, setTimelineZoom] = useState<number>(1.0);

  // Uploaded Media Library
  const [uploadedMedia, setUploadedMedia] = useState<UploadedMediaItem[]>([
    {
      id: "media-sample-1",
      name: "Sample Presentation Video (1080p)",
      url: DEFAULT_SAMPLE_VIDEO,
      thumbnailUrl: null,
      type: "video",
      duration: 60.0,
    },
  ]);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [uploadProgress, setUploadProgress] = useState<number>(0);

  // Clips & Multi-track timeline state
  const [clips, setClips] = useState<VideoClip[]>(() => {
    const initialVideo = searchParams.get("video")
      ? decodeURIComponent(searchParams.get("video")!)
      : DEFAULT_SAMPLE_VIDEO;
    return [
      {
        id: "clip-1",
        sourceUrl: initialVideo,
        name: "Main Clip 01",
        trimStart: 0,
        trimEnd: 60,
        duration: 60,
        speed: 1.0,
        volume: 100,
        rotateDeg: 0,
        flipH: false,
        flipV: false,
        cropScale: 1.0,
        mediaType: "video",
      },
    ];
  });
  const [selectedClipId, setSelectedClipId] = useState<string>("clip-1");

  // History stack for Undo/Redo
  const [history, setHistory] = useState<{ clips: VideoClip[]; title: string }[]>([]);
  const [historyIndex, setHistoryIndex] = useState<number>(-1);

  const pushHistory = useCallback(
    (newClips: VideoClip[]) => {
      setHistory((prev) => {
        const sliced = prev.slice(0, historyIndex + 1);
        return [...sliced, { clips: newClips, title: projectTitle }];
      });
      setHistoryIndex((prev) => prev + 1);
    },
    [historyIndex, projectTitle]
  );

  // Aspect Ratio & Safe Zones
  const [aspectRatio, setAspectRatio] = useState<"16:9" | "9:16" | "1:1" | "4:5" | "21:9">("9:16");
  const [reframeMode, setReframeMode] = useState<"blur" | "fill" | "fit" | "gradient">("blur");
  const [showSafeZones, setShowSafeZones] = useState<boolean>(true);

  // Color Grading & Filters
  const [brightness, setBrightness] = useState<number>(100);
  const [contrast, setContrast] = useState<number>(100);
  const [saturation, setSaturation] = useState<number>(100);
  const [temperature, setTemperature] = useState<number>(0);
  const [vignette, setVignette] = useState<number>(0);
  const [selectedLut, setSelectedLut] = useState<string>("none");
  const [vfxGlitch, setVfxGlitch] = useState<boolean>(false);
  const [vfxShake, setVfxShake] = useState<boolean>(false);
  const [vfxBlur, setVfxBlur] = useState<number>(0);

  // Custom Text Overlays
  const [customTextOverlays, setCustomTextOverlays] = useState<CustomTextItem[]>([
    {
      id: "text-hook",
      text: "🔥 REPURPOSE AI STUDIO",
      start: 0,
      end: 4.5,
      fontSize: 56,
      fontFamily: "Impact",
      color: "#facc15",
      outlineColor: "#000000",
      outlineWidth: 6,
      hasShadow: true,
      shadowColor: "rgba(0,0,0,0.85)",
      positionY: "top",
      alignment: "center",
    },
  ]);
  const [selectedTextId, setSelectedTextId] = useState<string | null>(null);
  const [textModalOpen, setTextModalOpen] = useState(false);
  const [editingTextItem, setEditingTextItem] = useState<CustomTextItem>({
    id: "",
    text: "New Headline Text",
    start: 0,
    end: 5.0,
    fontSize: 52,
    fontFamily: "Impact",
    color: "#ffffff",
    outlineColor: "#000000",
    outlineWidth: 5,
    hasShadow: true,
    shadowColor: "rgba(0,0,0,0.8)",
    positionY: "center",
    alignment: "center",
  });

  // Text & Subtitles (Auto AI Captions)
  const [captionsEnabled, setCaptionsEnabled] = useState<boolean>(true);
  const [captionStyle, setCaptionStyle] = useState<"hormozi" | "neon" | "karaoke" | "cinematic" | "minimal">("hormozi");
  const [captionSize, setCaptionSize] = useState<"sm" | "md" | "lg" | "xl">("lg");
  const [captionPosition, setCaptionPosition] = useState<"bottom" | "center" | "top">("bottom");
  const [captionColor, setCaptionColor] = useState<string>("#facc15");
  const [captionOutlineColor, setCaptionOutlineColor] = useState<string>("#000000");
  const [subtitles, setSubtitles] = useState<SubtitleItem[]>([
    { id: "sub-1", start: 0, end: 5.5, text: "STOP SCROLLING! Here is the exact formula top creators use..." },
    { id: "sub-2", start: 5.5, end: 12.0, text: "Rule Number 1: Hook audience attention in the first 3 seconds." },
    { id: "sub-3", start: 12.0, end: 20.0, text: "Rule Number 2: Never leave dead air. Remove all silent pauses." },
    { id: "sub-4", start: 20.0, end: 30.0, text: "Rule Number 3: Add dynamic motion, bold captions and crisp pacing." },
    { id: "sub-5", start: 30.0, end: 45.0, text: "Save this video right now & apply this framework to your next upload!" },
  ]);
  const [selectedSubtitleId, setSelectedSubtitleId] = useState<string | null>(null);

  // Audio & Voiceovers
  const [selectedMusic, setSelectedMusic] = useState<string>("none");
  const [musicVolume, setMusicVolume] = useState<number>(30);
  const [activeVoiceovers, setActiveVoiceovers] = useState<
    { id: string; name: string; url: string; start: number; duration: number }[]
  >([]);

  // PiP / Watermark Overlay
  const [overlayImage, setOverlayImage] = useState<string | null>(null);
  const [overlayPosition, setOverlayPosition] = useState<"top-right" | "top-left" | "bottom-right" | "bottom-left">("top-right");
  const [overlayOpacity, setOverlayOpacity] = useState<number>(85);
  const [overlayScale, setOverlayScale] = useState<number>(18);

  // Trim Dialog State
  const [trimModalOpen, setTrimModalOpen] = useState(false);
  const [trimStartVal, setTrimStartVal] = useState<number>(0);
  const [trimEndVal, setTrimEndVal] = useState<number>(60);
  const [isProcessingTrim, setIsProcessingTrim] = useState(false);

  // Modals & AI Actions
  const [exportModalOpen, setExportModalOpen] = useState(false);
  const [exportResolution, setExportResolution] = useState<"720p" | "1080p" | "4k">("1080p");
  const [exportFps, setExportFps] = useState<number>(30);
  const [exportFormat, setExportFormat] = useState<"mp4" | "webm" | "mp3">("mp4");
  const [exportQuality, setExportQuality] = useState<"draft" | "medium" | "high" | "ultra">("high");
  const [isExporting, setIsExporting] = useState<boolean>(false);
  const [exportProgress, setExportProgress] = useState<number>(0);
  const [exportDownloadUrl, setExportDownloadUrl] = useState<string | null>(null);

  // Voiceover Modal
  const [voiceoverModalOpen, setVoiceoverModalOpen] = useState(false);
  const [voiceoverText, setVoiceoverText] = useState("");
  const [selectedVoice, setSelectedVoice] = useState("en-US-ChristopherNeural");
  const [availableVoices, setAvailableVoices] = useState<any[]>([]);
  const [isGeneratingVoice, setIsGeneratingVoice] = useState(false);
  const [voicePreviewAudioUrl, setVoicePreviewAudioUrl] = useState<string | null>(null);

  // Live Voice Recorder
  const [isRecordingMic, setIsRecordingMic] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordChunksRef = useRef<Blob[]>([]);

  // DOM & Cache Refs
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const logoImgRef = useRef<HTMLImageElement | null>(null);
  const imageElementCache = useRef<{ [url: string]: HTMLImageElement }>({});
  const animationRef = useRef<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const logoInputRef = useRef<HTMLInputElement | null>(null);

  const activeClip = useMemo(
    () => clips.find((c) => c.id === selectedClipId) || clips[0],
    [clips, selectedClipId]
  );

  // Load available neural voices on mount
  useEffect(() => {
    videoEditorApi
      .getVoices()
      .then((res) => {
        if (res.data?.data) {
          setAvailableVoices(res.data.data);
        }
      })
      .catch(() => {});
  }, []);

  // Format seconds to mm:ss.ms
  const formatTime = (s: number) => {
    const safeS = Math.max(0, isNaN(s) ? 0 : s);
    const m = Math.floor(safeS / 60);
    const sec = Math.floor(safeS % 60);
    const ms = Math.floor((safeS % 1) * 10);
    return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}.${ms}`;
  };

  // Sound Effect player via Web Audio API
  const playSfx = useCallback((freq: number, type: string) => {
    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      osc.connect(gain);
      gain.connect(ctx.destination);

      const now = ctx.currentTime;
      if (type === "transition") {
        osc.frequency.setValueAtTime(freq, now);
        osc.frequency.exponentialRampToValueAtTime(freq * 0.4, now + 0.25);
        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
        osc.start(now);
        osc.stop(now + 0.25);
      } else if (type === "notification") {
        osc.frequency.setValueAtTime(freq, now);
        osc.frequency.setValueAtTime(freq * 1.25, now + 0.1);
        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
        osc.start(now);
        osc.stop(now + 0.35);
      } else {
        osc.frequency.setValueAtTime(freq, now);
        gain.gain.setValueAtTime(0.25, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
        osc.start(now);
        osc.stop(now + 0.15);
      }
    } catch {}
  }, []);

  // Subtitle matching
  const getActiveSubtitle = useCallback(
    (t: number) => {
      return subtitles.find((p) => t >= p.start && t < p.end);
    },
    [subtitles]
  );

  // Pre-cache static image elements to prevent canvas flicker
  useEffect(() => {
    clips.forEach((clip) => {
      if (clip.mediaType === "image" && !imageElementCache.current[clip.sourceUrl]) {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.src = clip.sourceUrl;
        imageElementCache.current[clip.sourceUrl] = img;
      }
    });
  }, [clips]);

  // Canvas Compositing Engine (Composites all tracks, transforms, effects, text, PiP)
  const renderCanvasFrame = useCallback(() => {
    const canvas = canvasRef.current;
    const v = videoRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Dimensions based on Aspect Ratio
    let targetW = 1080;
    let targetH = 1920; // 9:16
    if (aspectRatio === "16:9") {
      targetW = 1920;
      targetH = 1080;
    } else if (aspectRatio === "1:1") {
      targetW = 1080;
      targetH = 1080;
    } else if (aspectRatio === "4:5") {
      targetW = 1080;
      targetH = 1350;
    } else if (aspectRatio === "21:9") {
      targetW = 2560;
      targetH = 1080;
    }

    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    ctx.clearRect(0, 0, targetW, targetH);

    // 1. Color Grading & Filters
    const b = brightness / 100;
    const c = contrast / 100;
    const s = saturation / 100;
    const lut = LUT_PRESETS.find((l) => l.id === selectedLut) || LUT_PRESETS[0];

    let filterChain = `brightness(${b * lut.brightness}) contrast(${c * lut.contrast}) saturate(${s * lut.saturation}) ${lut.filter}`;
    if (vfxBlur > 0) filterChain += ` blur(${vfxBlur}px)`;
    if (temperature !== 0) {
      filterChain += temperature > 0 ? ` sepia(${Math.abs(temperature) * 0.6}%)` : ` hue-rotate(${temperature * 1.5}deg)`;
    }

    ctx.filter = filterChain;

    const isImageClip = activeClip?.mediaType === "image";
    const cachedImg = isImageClip && activeClip ? imageElementCache.current[activeClip.sourceUrl] : null;

    // 2. Background Reframe (Blur / Gradient / Solid)
    if (reframeMode === "blur") {
      ctx.save();
      ctx.filter = "blur(32px) brightness(0.6)";
      if (isImageClip && cachedImg && cachedImg.complete && cachedImg.naturalWidth > 0) {
        ctx.drawImage(cachedImg, -40, -40, targetW + 80, targetH + 80);
      } else if (v && v.readyState >= 2) {
        ctx.drawImage(v, -40, -40, targetW + 80, targetH + 80);
      } else {
        ctx.fillStyle = "#111827";
        ctx.fillRect(0, 0, targetW, targetH);
      }
      ctx.restore();
    } else if (reframeMode === "gradient") {
      const grad = ctx.createLinearGradient(0, 0, targetW, targetH);
      grad.addColorStop(0, "#09090b");
      grad.addColorStop(0.5, "#18181b");
      grad.addColorStop(1, "#030712");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, targetW, targetH);
    } else {
      ctx.fillStyle = "#000000";
      ctx.fillRect(0, 0, targetW, targetH);
    }

    // Camera shake effect
    ctx.save();
    if (vfxShake) {
      const shakeX = (Math.random() - 0.5) * 16;
      const shakeY = (Math.random() - 0.5) * 16;
      ctx.translate(shakeX, shakeY);
    }

    // 3. Main Video or Photo Footage with Transform (Rotate, Flip, Scale)
    let dw = targetW;
    let dh = targetH;
    let dx = 0;
    let dy = 0;

    let mediaW = targetW;
    let mediaH = targetH;
    let canDrawMedia = false;

    if (isImageClip && cachedImg && cachedImg.complete && cachedImg.naturalWidth > 0) {
      mediaW = cachedImg.naturalWidth;
      mediaH = cachedImg.naturalHeight;
      canDrawMedia = true;
    } else if (v && v.readyState >= 2) {
      mediaW = v.videoWidth || targetW;
      mediaH = v.videoHeight || targetH;
      canDrawMedia = true;
    }

    if (canDrawMedia && activeClip) {
      const vAspect = mediaW / mediaH;
      const tAspect = targetW / targetH;

      if (reframeMode === "fill") {
        if (vAspect > tAspect) {
          dw = targetH * vAspect;
          dx = (targetW - dw) / 2;
        } else {
          dh = targetW / vAspect;
          dy = (targetH - dh) / 2;
        }
      } else {
        if (vAspect > tAspect) {
          dh = targetW / vAspect;
          dy = (targetH - dh) / 2;
        } else {
          dw = targetH * vAspect;
          dx = (targetW - dw) / 2;
        }
      }

      ctx.save();
      ctx.translate(targetW / 2, targetH / 2);

      // Rotation & Flip
      if (activeClip.rotateDeg) ctx.rotate((activeClip.rotateDeg * Math.PI) / 180);
      if (activeClip.flipH || activeClip.flipV) {
        ctx.scale(activeClip.flipH ? -1 : 1, activeClip.flipV ? -1 : 1);
      }
      if (activeClip.cropScale && activeClip.cropScale !== 1) {
        ctx.scale(activeClip.cropScale, activeClip.cropScale);
      }

      if (isImageClip && cachedImg) {
        ctx.drawImage(cachedImg, dx - targetW / 2, dy - targetH / 2, dw, dh);
      } else if (v) {
        ctx.drawImage(v, dx - targetW / 2, dy - targetH / 2, dw, dh);
      }
      ctx.restore();
    }
    ctx.restore();

    // Glitch VFX pass
    if (vfxGlitch && Math.random() > 0.6) {
      ctx.save();
      ctx.globalCompositeOperation = "screen";
      ctx.fillStyle = "rgba(0, 255, 255, 0.25)";
      ctx.fillRect(0, Math.random() * targetH, targetW, Math.random() * 40);
      ctx.fillStyle = "rgba(255, 0, 128, 0.25)";
      ctx.fillRect(0, Math.random() * targetH, targetW, Math.random() * 30);
      ctx.restore();
    }

    // Vignette Shadow
    if (vignette > 0) {
      ctx.save();
      const radius = Math.max(targetW, targetH) * 0.75;
      const vigGrad = ctx.createRadialGradient(
        targetW / 2,
        targetH / 2,
        radius * 0.4,
        targetW / 2,
        targetH / 2,
        radius
      );
      vigGrad.addColorStop(0, "rgba(0,0,0,0)");
      vigGrad.addColorStop(1, `rgba(0,0,0,${(vignette / 100) * 0.85})`);
      ctx.fillStyle = vigGrad;
      ctx.fillRect(0, 0, targetW, targetH);
      ctx.restore();
    }

    // 4. Brand Watermark / PiP Overlay
    if (overlayImage && logoImgRef.current) {
      const img = logoImgRef.current;
      const sizeW = Math.round(targetW * (overlayScale / 100));
      const sizeH = Math.round(sizeW * (img.height / (img.width || 1)));
      const pad = Math.round(targetW * 0.04);

      let lx = pad;
      let ly = pad;
      if (overlayPosition === "top-right") {
        lx = targetW - sizeW - pad;
      } else if (overlayPosition === "bottom-left") {
        ly = targetH - sizeH - pad - 80;
      } else if (overlayPosition === "bottom-right") {
        lx = targetW - sizeW - pad;
        ly = targetH - sizeH - pad - 80;
      }

      ctx.save();
      ctx.globalAlpha = overlayOpacity / 100;
      ctx.drawImage(img, lx, ly, sizeW, sizeH);
      ctx.restore();
    }

    // 5. Custom Text Overlays (Feature #4)
    const activeTextOverlays = customTextOverlays.filter(
      (txt) => currentTime >= txt.start && currentTime <= txt.end
    );
    activeTextOverlays.forEach((txt) => {
      ctx.save();
      const fSize = Math.round((txt.fontSize / 1080) * targetW);
      ctx.font = `bold ${fSize}px "${txt.fontFamily}", sans-serif`;
      ctx.textAlign = txt.alignment;

      let posX = targetW / 2;
      if (txt.alignment === "left") posX = targetW * 0.08;
      else if (txt.alignment === "right") posX = targetW * 0.92;

      let posY = targetH * 0.5;
      if (txt.positionY === "top") posY = targetH * 0.22;
      else if (txt.positionY === "bottom") posY = targetH * 0.76;

      if (txt.hasShadow) {
        ctx.shadowColor = txt.shadowColor || "rgba(0,0,0,0.85)";
        ctx.shadowBlur = 16;
        ctx.shadowOffsetX = 3;
        ctx.shadowOffsetY = 3;
      }

      if (txt.outlineWidth > 0) {
        ctx.strokeStyle = txt.outlineColor;
        ctx.lineWidth = Math.round((txt.outlineWidth / 1080) * targetW);
        ctx.lineJoin = "round";
        ctx.strokeText(txt.text, posX, posY);
      }

      ctx.fillStyle = txt.color;
      ctx.fillText(txt.text, posX, posY);
      ctx.restore();
    });

    // 6. Dynamic Captions & Subtitles with Karaoke Highlighting (Feature #5)
    if (captionsEnabled) {
      const activeSub = getActiveSubtitle(currentTime);
      if (activeSub) {
        const fontScale =
          captionSize === "sm" ? 0.038 : captionSize === "md" ? 0.048 : captionSize === "xl" ? 0.068 : 0.058;
        const fontSize = Math.round(targetW * fontScale);

        let posY = targetH * 0.84;
        if (captionPosition === "center") posY = targetH * 0.52;
        else if (captionPosition === "top") posY = targetH * 0.24;

        ctx.save();
        ctx.textAlign = "center";

        if (captionStyle === "hormozi") {
          ctx.font = `900 ${fontSize}px "Impact", "Arial Black", sans-serif`;
          ctx.strokeStyle = captionOutlineColor;
          ctx.lineWidth = Math.round(fontSize * 0.22);
          ctx.lineJoin = "round";
          ctx.strokeText(activeSub.text.toUpperCase(), targetW / 2, posY);

          ctx.fillStyle = captionColor;
          ctx.fillText(activeSub.text.toUpperCase(), targetW / 2, posY);
        } else if (captionStyle === "neon") {
          ctx.shadowColor = "#00f0ff";
          ctx.shadowBlur = 20;
          ctx.font = `bold ${fontSize}px sans-serif`;
          ctx.fillStyle = "#ffffff";
          ctx.fillText(activeSub.text, targetW / 2, posY);
          ctx.strokeStyle = "#00f0ff";
          ctx.lineWidth = 2;
          ctx.strokeText(activeSub.text, targetW / 2, posY);
        } else if (captionStyle === "karaoke") {
          ctx.font = `bold ${fontSize}px sans-serif`;
          const textW = ctx.measureText(activeSub.text).width;
          ctx.fillStyle = "rgba(236, 72, 153, 0.95)";
          ctx.beginPath();
          ctx.roundRect(targetW / 2 - textW / 2 - 24, posY - fontSize + 6, textW + 48, fontSize + 20, 16);
          ctx.fill();

          ctx.fillStyle = "#ffffff";
          ctx.fillText(activeSub.text, targetW / 2, posY + 6);
        } else if (captionStyle === "cinematic") {
          ctx.font = `italic bold ${fontSize}px "Georgia", serif`;
          ctx.shadowColor = "rgba(0,0,0,0.95)";
          ctx.shadowBlur = 12;
          ctx.fillStyle = "#fef08a";
          ctx.fillText(activeSub.text, targetW / 2, posY);
        } else {
          ctx.font = `600 ${fontSize}px sans-serif`;
          const textW = ctx.measureText(activeSub.text).width;
          ctx.fillStyle = "rgba(18, 18, 24, 0.85)";
          ctx.beginPath();
          ctx.roundRect(targetW / 2 - textW / 2 - 18, posY - fontSize + 6, textW + 36, fontSize + 16, 14);
          ctx.fill();
          ctx.strokeStyle = "rgba(255,255,255,0.2)";
          ctx.stroke();

          ctx.fillStyle = "#ffffff";
          ctx.fillText(activeSub.text, targetW / 2, posY + 6);
        }
        ctx.restore();
      }
    }

    // 7. Safe Zones Guides Overlay
    if (showSafeZones && aspectRatio === "9:16") {
      ctx.save();
      ctx.strokeStyle = "rgba(244, 63, 94, 0.5)";
      ctx.lineWidth = 2;
      ctx.setLineDash([8, 8]);
      ctx.strokeRect(targetW * 0.05, targetH * 0.12, targetW * 0.9, targetH * 0.72);

      ctx.fillStyle = "rgba(244, 63, 94, 0.12)";
      ctx.fillRect(targetW * 0.82, targetH * 0.45, targetW * 0.15, targetH * 0.42);

      ctx.font = "bold 24px sans-serif";
      ctx.fillStyle = "rgba(244, 63, 94, 0.8)";
      ctx.textAlign = "right";
      ctx.fillText("Safe Area", targetW * 0.94, targetH * 0.15);
      ctx.restore();
    }
  }, [
    aspectRatio,
    reframeMode,
    brightness,
    contrast,
    saturation,
    temperature,
    vignette,
    selectedLut,
    vfxGlitch,
    vfxShake,
    vfxBlur,
    overlayImage,
    overlayPosition,
    overlayOpacity,
    overlayScale,
    customTextOverlays,
    currentTime,
    captionsEnabled,
    captionStyle,
    captionSize,
    captionPosition,
    captionColor,
    captionOutlineColor,
    showSafeZones,
    activeClip,
    getActiveSubtitle,
  ]);

  // Animation frame loop
  useEffect(() => {
    const loop = () => {
      renderCanvasFrame();
      animationRef.current = requestAnimationFrame(loop);
    };
    animationRef.current = requestAnimationFrame(loop);
    return () => {
      if (animationRef.current) cancelAnimationFrame(animationRef.current);
    };
  }, [renderCanvasFrame]);

  // Video playback time update handler
  const handleTimeUpdate = () => {
    const v = videoRef.current;
    if (!v) return;
    setCurrentTime(v.currentTime);

    // Loop within active clip trim boundaries
    if (activeClip) {
      if (v.currentTime < activeClip.trimStart) v.currentTime = activeClip.trimStart;
      if (v.currentTime >= activeClip.trimEnd) {
        v.currentTime = activeClip.trimStart;
      }
    }
  };

  const handleLoadedMetadata = () => {
    const v = videoRef.current;
    if (!v) return;
    const metaDur = isNaN(v.duration) || v.duration <= 0 ? 60 : v.duration;
    setDuration(metaDur);
    if (activeClip && activeClip.trimEnd > metaDur) {
      setClips((prev) =>
        prev.map((c) => (c.id === selectedClipId ? { ...c, trimEnd: metaDur, duration: metaDur } : c))
      );
    }
  };

  // Toggle Play / Pause
  const togglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (isPlaying) {
      v.pause();
      setIsPlaying(false);
    } else {
      v.play().catch(() => {});
      setIsPlaying(true);
    }
  };

  // Scrub timeline
  const handleScrub = (time: number) => {
    const v = videoRef.current;
    if (!v) return;
    const safeT = Math.max(0, Math.min(time, duration));
    v.currentTime = safeT;
    setCurrentTime(safeT);
  };

  // 1. BASIC EDITING: Split Clip at Playhead
  const handleSplitClip = async () => {
    const v = videoRef.current;
    if (!v || !activeClip) return;
    const splitPoint = v.currentTime;

    if (splitPoint <= activeClip.trimStart + 0.2 || splitPoint >= activeClip.trimEnd - 0.2) {
      toast({
        title: "Split invalid",
        description: "Split point must be within clip boundaries.",
        variant: "destructive",
      });
      return;
    }

    pushHistory(clips);
    playSfx(520, "ui");

    const newClip1: VideoClip = {
      ...activeClip,
      id: `clip-${Date.now()}-1`,
      name: `${activeClip.name} (Part 1)`,
      trimEnd: splitPoint,
      duration: splitPoint - activeClip.trimStart,
    };

    const newClip2: VideoClip = {
      ...activeClip,
      id: `clip-${Date.now()}-2`,
      name: `${activeClip.name} (Part 2)`,
      trimStart: splitPoint,
      duration: activeClip.trimEnd - splitPoint,
    };

    setClips((prev) => {
      const idx = prev.findIndex((c) => c.id === activeClip.id);
      const copy = [...prev];
      copy.splice(idx, 1, newClip1, newClip2);
      return copy;
    });

    setSelectedClipId(newClip2.id);
    toast({
      title: "Clip Split",
      description: `Split clip into 2 segments at ${formatTime(splitPoint)}.`,
    });
  };

  // Duplicate Clip
  const handleDuplicateClip = () => {
    if (!activeClip) return;
    pushHistory(clips);
    playSfx(440, "ui");

    const dup: VideoClip = {
      ...activeClip,
      id: `clip-${Date.now()}`,
      name: `${activeClip.name} (Copy)`,
    };
    setClips((prev) => [...prev, dup]);
    setSelectedClipId(dup.id);
    toast({ title: "Clip Duplicated" });
  };

  // Delete Clip
  const handleDeleteClip = () => {
    if (clips.length <= 1) {
      toast({ title: "Cannot Delete", description: "Timeline must have at least one clip.", variant: "destructive" });
      return;
    }
    pushHistory(clips);
    playSfx(200, "ui");
    const remaining = clips.filter((c) => c.id !== activeClip.id);
    setClips(remaining);
    setSelectedClipId(remaining[0].id);
    toast({ title: "Clip Deleted" });
  };

  // Undo / Redo
  const handleUndo = () => {
    if (historyIndex > 0) {
      setHistoryIndex((prev) => prev - 1);
      const item = history[historyIndex - 1];
      setClips(item.clips);
      setProjectTitle(item.title);
      playSfx(380, "ui");
    }
  };

  const handleRedo = () => {
    if (historyIndex < history.length - 1) {
      setHistoryIndex((prev) => prev + 1);
      const item = history[historyIndex + 1];
      setClips(item.clips);
      setProjectTitle(item.title);
      playSfx(420, "ui");
    }
  };

  // Speed Control (0.5x - 2x)
  const handleSpeedChange = (speed: number) => {
    if (!activeClip) return;
    setClips((prev) => prev.map((c) => (c.id === activeClip.id ? { ...c, speed } : c)));
    if (videoRef.current) {
      videoRef.current.playbackRate = speed;
    }
    toast({ title: `Speed set to ${speed}x` });
  };

  // Rotate & Flip
  const handleRotate = (degDelta: number) => {
    if (!activeClip) return;
    const nextDeg = (activeClip.rotateDeg + degDelta) % 360;
    setClips((prev) => prev.map((c) => (c.id === activeClip.id ? { ...c, rotateDeg: nextDeg } : c)));
  };

  const handleFlipH = () => {
    if (!activeClip) return;
    setClips((prev) => prev.map((c) => (c.id === activeClip.id ? { ...c, flipH: !c.flipH } : c)));
  };

  const handleFlipV = () => {
    if (!activeClip) return;
    setClips((prev) => prev.map((c) => (c.id === activeClip.id ? { ...c, flipV: !c.flipV } : c)));
  };

  // TRIM CONTROLS (Feature #3)
  const openTrimModal = () => {
    if (!activeClip) return;
    setTrimStartVal(activeClip.trimStart);
    setTrimEndVal(activeClip.trimEnd);
    setTrimModalOpen(true);
  };

  const handleApplyTrim = () => {
    if (!activeClip) return;
    if (trimEndVal <= trimStartVal + 0.2) {
      toast({ title: "Invalid Trim Range", description: "End time must be greater than start time.", variant: "destructive" });
      return;
    }

    pushHistory(clips);
    const newDuration = trimEndVal - trimStartVal;
    setClips((prev) =>
      prev.map((c) =>
        c.id === activeClip.id
          ? { ...c, trimStart: trimStartVal, trimEnd: trimEndVal, duration: newDuration }
          : c
      )
    );

    if (videoRef.current) {
      videoRef.current.currentTime = trimStartVal;
    }
    setCurrentTime(trimStartVal);
    setTrimModalOpen(false);
    toast({
      title: "Clip Trimmed",
      description: `Trimmed to ${formatTime(trimStartVal)} - ${formatTime(trimEndVal)} (${formatTime(newDuration)})`,
    });
  };

  const handlePermanentRenderTrim = async () => {
    if (!activeClip) return;
    setIsProcessingTrim(true);
    toast({ title: "Rendering Trimmed Clip...", description: "FFmpeg is rendering the trimmed section." });
    try {
      const res = await videoEditorApi.trim({
        video_url: activeClip.sourceUrl,
        start_time: trimStartVal,
        end_time: trimEndVal,
      });
      if (res.data?.data?.output_url) {
        const trimmedUrl = res.data.data.output_url;
        const dur = res.data.data.duration || trimEndVal - trimStartVal;
        setClips((prev) =>
          prev.map((c) =>
            c.id === activeClip.id
              ? {
                  ...c,
                  sourceUrl: trimmedUrl,
                  name: `${c.name} (Trimmed)`,
                  trimStart: 0,
                  trimEnd: dur,
                  duration: dur,
                }
              : c
          )
        );
        setTrimModalOpen(false);
        toast({ title: "Hard Trim Complete!", description: "Export-ready trimmed clip rendered." });
      }
    } catch (err: any) {
      toast({ title: "Trim failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    } finally {
      setIsProcessingTrim(false);
    }
  };

  // Reverse Video (Fix 422: calls backend with valid URL)
  const handleReverseVideo = async () => {
    if (!activeClip) return;
    toast({ title: "Reversing video...", description: "Processing reverse frames & audio via FFmpeg." });
    try {
      const res = await videoEditorApi.reverse({ video_url: activeClip.sourceUrl });
      if (res.data?.data?.output_url) {
        const reversedUrl = res.data.data.output_url;
        setClips((prev) =>
          prev.map((c) => (c.id === activeClip.id ? { ...c, sourceUrl: reversedUrl, isReversed: true, name: `${c.name} (Reversed)` } : c))
        );
        toast({ title: "Video Reversed", description: "Clip reversed with synced audio." });
      }
    } catch (err: any) {
      toast({ title: "Reverse failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    }
  };

  // Freeze Frame (Fix 422: extracts frame at playhead)
  const handleFreezeFrame = async () => {
    if (!activeClip || !videoRef.current) return;
    const ts = videoRef.current.currentTime;
    toast({ title: "Creating Freeze Frame...", description: `Extracting frame at ${formatTime(ts)}.` });
    try {
      const res = await videoEditorApi.freezeFrame({
        video_url: activeClip.sourceUrl,
        timestamp: ts,
        duration: 2.0,
      });
      if (res.data?.data?.output_url) {
        const freezeClip: VideoClip = {
          id: `freeze-${Date.now()}`,
          sourceUrl: res.data.data.output_url,
          name: `Freeze Frame (${formatTime(ts)})`,
          trimStart: 0,
          trimEnd: 2.0,
          duration: 2.0,
          speed: 1.0,
          volume: 0,
          rotateDeg: 0,
          flipH: false,
          flipV: false,
          cropScale: 1.0,
          mediaType: "video",
        };
        setClips((prev) => [...prev, freezeClip]);
        toast({ title: "Freeze Frame Created", description: "Inserted 2-second still frame into timeline." });
      }
    } catch (err: any) {
      toast({ title: "Freeze Frame failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    }
  };

  // Automatic Silence Removal (Fix 422)
  const handleSilenceRemoval = async () => {
    if (!activeClip) return;
    toast({ title: "Removing Silence...", description: "Analyzing audio levels and trimming silent pauses." });
    try {
      const res = await videoEditorApi.removeSilence({
        video_url: activeClip.sourceUrl,
        threshold_db: -30.0,
        min_duration: 0.5,
      });
      if (res.data?.data?.output_url) {
        const newUrl = res.data.data.output_url;
        const savedSecs = res.data.data.silence_removed_seconds || 0;
        setClips((prev) =>
          prev.map((c) => (c.id === activeClip.id ? { ...c, sourceUrl: newUrl, name: `${c.name} (Tightened)` } : c))
        );
        toast({
          title: "Silence Removed!",
          description: `Removed ${savedSecs}s of dead pauses across ${res.data.data.cut_count || 0} intervals.`,
        });
      }
    } catch (err: any) {
      toast({ title: "Silence removal failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    }
  };

  // AI Speech-to-Text Transcription (Feature #5)
  const handleGenerateCaptions = async () => {
    if (!activeClip) return;
    toast({ title: "Transcribing Audio...", description: "Synthesizing word-aligned subtitles using Whisper STT." });
    try {
      const res = await videoEditorApi.transcribe({ video_url: activeClip.sourceUrl });
      if (res.data?.data?.subtitles) {
        setSubtitles(res.data.data.subtitles);
        setCaptionsEnabled(true);
        toast({
          title: "Captions Generated!",
          description: `Generated ${res.data.data.subtitles.length} timed phrases aligned with speech.`,
        });
      }
    } catch (err: any) {
      toast({ title: "Transcription failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    }
  };

  // Subtitle Translation (Feature #7: ONLY English and Hindi)
  const handleTranslateCaptions = async (targetLang: "English" | "Hindi") => {
    toast({ title: `Translating to ${targetLang}...`, description: `Preserving timestamps and ordering.` });
    try {
      const res = await videoEditorApi.translateCaptions({
        subtitles: subtitles.map((s) => ({ id: s.id, start: s.start, end: s.end, text: s.text })),
        target_language: targetLang,
      });
      if (res.data?.data) {
        setSubtitles(res.data.data);
        toast({ title: `Translated to ${targetLang}!`, description: "Captions updated on canvas and timeline." });
      }
    } catch (err: any) {
      toast({ title: "Translation failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    }
  };

  // SRT Export
  const handleExportSrt = async () => {
    try {
      const res = await videoEditorApi.exportSrt({ subtitles });
      if (res.data?.data) {
        const blob = new Blob([res.data.data], { type: "text/plain" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${projectTitle.toLowerCase().replace(/[^\w]/g, "_")}.srt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        toast({ title: "SRT Exported!" });
      }
    } catch (err: any) {
      toast({ title: "SRT export failed", description: String(err), variant: "destructive" });
    }
  };

  // SRT Import
  const handleImportSrt = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = async (evt) => {
      const text = evt.target?.result as string;
      if (text) {
        try {
          const res = await videoEditorApi.parseSrt({ srt_content: text });
          if (res.data?.data) {
            setSubtitles(res.data.data);
            setCaptionsEnabled(true);
            toast({ title: `Imported ${res.data.data.length} subtitles!` });
          }
        } catch {
          toast({ title: "Failed to parse SRT", variant: "destructive" });
        }
      }
    };
    reader.readAsText(file);
  };

  // Neural Voiceover Generation with Live Preview (Feature #6)
  const handleGenerateVoiceover = async () => {
    if (!voiceoverText.trim()) return;
    setIsGeneratingVoice(true);
    setVoicePreviewAudioUrl(null);
    try {
      const res = await videoEditorApi.generateVoiceover({
        text: voiceoverText,
        voice: selectedVoice,
      });
      if (res.data?.data?.audio_url) {
        setVoicePreviewAudioUrl(res.data.data.audio_url);
        toast({ title: "Audio Generated!", description: "Listen below and click Insert to add to timeline." });
      }
    } catch (err: any) {
      toast({ title: "Voiceover generation failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
    } finally {
      setIsGeneratingVoice(false);
    }
  };

  const handleInsertVoiceoverToTimeline = () => {
    if (!voicePreviewAudioUrl) return;
    const voItem = {
      id: `vo-${Date.now()}`,
      name: `AI Voice (${selectedVoice.split("-")[2] || "Neural"})`,
      url: voicePreviewAudioUrl,
      start: currentTime,
      duration: 5.0,
    };
    setActiveVoiceovers((prev) => [...prev, voItem]);
    setVoiceoverModalOpen(false);
    setVoicePreviewAudioUrl(null);
    setVoiceoverText("");
    toast({ title: "AI Voiceover Inserted!", description: "Audio placed on timeline track." });
  };

  // Live Microphone Voice Recording
  const startMicRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;
      recordChunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) recordChunksRef.current.push(e.data);
      };

      recorder.onstop = () => {
        const audioBlob = new Blob(recordChunksRef.current, { type: "audio/webm" });
        const audioUrl = URL.createObjectURL(audioBlob);
        setActiveVoiceovers((prev) => [
          ...prev,
          {
            id: `rec-${Date.now()}`,
            name: `Live Voiceover (${recordSeconds}s)`,
            url: audioUrl,
            start: currentTime,
            duration: recordSeconds,
          },
        ]);
        toast({ title: "Voice Recording Saved!", description: "Inserted into audio track." });
      };

      recorder.start();
      setIsRecordingMic(true);
      setRecordSeconds(0);
      playSfx(600, "notification");
    } catch (err) {
      toast({ title: "Microphone Access Denied", description: String(err), variant: "destructive" });
    }
  };

  const stopMicRecording = () => {
    if (mediaRecorderRef.current && isRecordingMic) {
      mediaRecorderRef.current.stop();
      setIsRecordingMic(false);
      playSfx(440, "ui");
    }
  };

  useEffect(() => {
    let interval: any;
    if (isRecordingMic) {
      interval = setInterval(() => setRecordSeconds((s) => s + 1), 1000);
    }
    return () => clearInterval(interval);
  }, [isRecordingMic]);

  // MEDIA UPLOADER (Feature #2: Uploads Video, Photo, Audio to backend)
  const handleUploadFiles = async (files: FileList | File[]) => {
    const fileArray = Array.from(files);
    if (!fileArray.length) return;

    setIsUploading(true);
    setUploadProgress(10);

    for (const file of fileArray) {
      const formData = new FormData();
      formData.append("file", file);

      try {
        const res = await videoEditorApi.uploadMedia(formData, (pct) => {
          setUploadProgress(Math.max(15, pct));
        });

        if (res.data?.data) {
          const item = res.data.data;
          const newMedia: UploadedMediaItem = {
            id: `med-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
            name: item.file_name || file.name,
            url: item.file_url,
            thumbnailUrl: item.thumbnail_url || (item.media_type === "image" ? item.file_url : null),
            type: item.media_type || "video",
            duration: item.duration || (item.media_type === "image" ? 5.0 : 30.0),
            fileSize: item.file_size || file.size,
          };

          setUploadedMedia((prev) => [newMedia, ...prev]);

          // Automatically set as active clip if user uploaded video or photo
          if (item.media_type === "video" || item.media_type === "image") {
            handleAddMediaToTimeline(newMedia);
          }

          toast({ title: `Uploaded: ${file.name}`, description: `Saved to media library.` });
        }
      } catch (err: any) {
        toast({
          title: `Upload failed: ${file.name}`,
          description: err.response?.data?.detail || "Unsupported file format or server error.",
          variant: "destructive",
        });
      }
    }

    setIsUploading(false);
    setUploadProgress(0);
  };

  // Add Uploaded Media item to timeline
  const handleAddMediaToTimeline = (item: UploadedMediaItem) => {
    if (item.type === "audio") {
      setActiveVoiceovers((prev) => [
        ...prev,
        {
          id: `audio-${Date.now()}`,
          name: item.name,
          url: item.url,
          start: currentTime,
          duration: item.duration,
        },
      ]);
      toast({ title: "Audio Track Added", description: `Added ${item.name} to audio track.` });
    } else {
      // Video or Image Clip
      const newClip: VideoClip = {
        id: `clip-${Date.now()}`,
        sourceUrl: item.url,
        name: item.name,
        trimStart: 0,
        trimEnd: item.duration,
        duration: item.duration,
        speed: 1.0,
        volume: 100,
        rotateDeg: 0,
        flipH: false,
        flipV: false,
        cropScale: 1.0,
        mediaType: item.type === "image" ? "image" : "video",
      };
      setClips((prev) => [...prev, newClip]);
      setSelectedClipId(newClip.id);
      if (item.type === "image") {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.src = item.url;
        imageElementCache.current[item.url] = img;
      }
      toast({ title: "Added to Timeline", description: `Added ${item.name} as ${item.type} clip.` });
    }
  };

  // CUSTOM TEXT CREATOR (Feature #4)
  const handleOpenAddText = () => {
    setEditingTextItem({
      id: `text-${Date.now()}`,
      text: "Custom Headline Text",
      start: currentTime,
      end: Math.min(currentTime + 5.0, duration),
      fontSize: 52,
      fontFamily: "Impact",
      color: "#ffffff",
      outlineColor: "#000000",
      outlineWidth: 5,
      hasShadow: true,
      shadowColor: "rgba(0,0,0,0.85)",
      positionY: "center",
      alignment: "center",
    });
    setTextModalOpen(true);
  };

  const handleSaveCustomText = () => {
    if (!editingTextItem.text.trim()) return;
    setCustomTextOverlays((prev) => {
      const idx = prev.findIndex((t) => t.id === editingTextItem.id);
      if (idx >= 0) {
        const copy = [...prev];
        copy[idx] = editingTextItem;
        return copy;
      }
      return [...prev, editingTextItem];
    });
    setTextModalOpen(false);
    toast({ title: "Text Overlay Added", description: "Visible in preview and timeline." });
  };

  const handleDeleteCustomText = (id: string) => {
    setCustomTextOverlays((prev) => prev.filter((t) => t.id !== id));
    toast({ title: "Text Overlay Deleted" });
  };

  // Logo upload
  const handleLogoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    setOverlayImage(url);
    const img = new Image();
    img.src = url;
    img.onload = () => {
      logoImgRef.current = img;
    };
    toast({ title: "Brand Watermark Loaded" });
  };

  // Save Project Draft
  const handleSaveDraft = async () => {
    setIsSavingDraft(true);
    const payload = {
      title: projectTitle,
      aspect_ratio: aspectRatio,
      resolution: exportResolution,
      fps: exportFps,
      timeline_data: {
        aspectRatio,
        reframeMode,
        brightness,
        contrast,
        saturation,
        temperature,
        vignette,
        selectedLut,
        clips,
        subtitles,
        customTextOverlays,
        selectedMusic,
        musicVolume,
        activeVoiceovers,
        overlayImage,
        overlayPosition,
        overlayOpacity,
        overlayScale,
      },
    };

    try {
      if (projectId) {
        await videoEditorApi.updateProject(projectId, payload);
      } else {
        const res = await videoEditorApi.createProject(payload);
        if (res.data?.data?.id) {
          setProjectId(res.data.data.id);
        }
      }
      const nowStr = new Date().toLocaleTimeString();
      setLastSavedTime(nowStr);
      toast({ title: "Draft Saved", description: `Project state saved at ${nowStr}` });
    } catch {
      localStorage.setItem("repurpose_video_editor_draft", JSON.stringify(payload));
      setLastSavedTime(new Date().toLocaleTimeString());
      toast({ title: "Saved to Local Cache", description: "Draft cached locally for recovery." });
    } finally {
      setIsSavingDraft(false);
    }
  };

  // Load saved draft on mount if available
  useEffect(() => {
    const cached = localStorage.getItem("repurpose_video_editor_draft");
    if (cached) {
      try {
        const parsed = JSON.parse(cached);
        if (parsed.timeline_data?.clips?.length) {
          // Keep user cached state if non-empty
        }
      } catch {}
    }
  }, []);

  // Composition Export Handler (MP4 via Backend FFmpeg & WebM Browser Render)
  const handleRunExport = async () => {
    setIsExporting(true);
    setExportProgress(15);
    setExportDownloadUrl(null);

    const timelinePayload = {
      aspectRatio,
      reframeMode,
      brightness,
      contrast,
      saturation,
      temperature,
      vignette,
      clips,
      subtitles,
      customTextOverlays,
      activeVoiceovers,
      selectedMusic,
      musicVolume,
      videoSrc: activeClip?.sourceUrl,
      trimStart: activeClip?.trimStart,
      trimEnd: activeClip?.trimEnd,
      playbackSpeed: activeClip?.speed,
    };

    if (exportFormat === "mp4") {
      try {
        const res = await videoEditorApi.exportComposition({
          project_id: projectId || undefined,
          timeline_data: timelinePayload,
          resolution: exportResolution,
          fps: exportFps,
          quality: exportQuality,
          format: "mp4",
        });

        const jobId = res.data?.data?.job_id;
        if (!jobId) throw new Error("Export job failed to queue.");

        let attempts = 0;
        const interval = setInterval(async () => {
          attempts++;
          try {
            const statusRes = await videoEditorApi.getExportStatus(jobId);
            const statusData = statusRes.data?.data;
            if (statusData) {
              setExportProgress(Math.min(95, statusData.progress || 25 + attempts * 6));
              if (statusData.status === "completed" && statusData.output_url) {
                clearInterval(interval);
                setIsExporting(false);
                setExportProgress(100);
                setExportDownloadUrl(statusData.output_url);
                toast({
                  title: "Export Ready!",
                  description: `Rendered ${exportResolution} @ ${exportFps}fps MP4.`,
                });
              } else if (statusData.status === "failed") {
                clearInterval(interval);
                setIsExporting(false);
                toast({ title: "Export Failed", description: statusData.error || "Rendering error.", variant: "destructive" });
              }
            }
          } catch {
            if (attempts > 30) clearInterval(interval);
          }
        }, 1500);
      } catch (err: any) {
        setIsExporting(false);
        toast({ title: "Backend Export Failed", description: err.response?.data?.detail || String(err), variant: "destructive" });
      }
    } else {
      // Client-Side WebM Canvas Recording
      const canvas = canvasRef.current;
      if (!canvas) return;
      try {
        const stream = canvas.captureStream(exportFps);
        const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
        const chunks: Blob[] = [];

        recorder.ondataavailable = (e) => {
          if (e.data.size > 0) chunks.push(e.data);
        };

        recorder.onstop = () => {
          const blob = new Blob(chunks, { type: "video/webm" });
          const url = URL.createObjectURL(blob);
          setExportDownloadUrl(url);
          setIsExporting(false);
          setExportProgress(100);
          toast({ title: "WebM Export Complete!" });
        };

        recorder.start();
        let frame = 0;
        const totalFrames = 90;
        const interval = setInterval(() => {
          frame++;
          setExportProgress(Math.min(95, Math.round((frame / totalFrames) * 100)));
          renderCanvasFrame();
          if (frame >= totalFrames) {
            clearInterval(interval);
            recorder.stop();
          }
        }, 33);
      } catch (err) {
        setIsExporting(false);
        toast({ title: "Client export error", description: String(err), variant: "destructive" });
      }
    }
  };

  return (
    <div className="space-y-4">
      {/* 1. TOP HEADER & GLOBAL STUDIO TOOLBAR */}
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-card/70 p-4 backdrop-blur-md lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary/20 text-primary">
              <Scissors className="h-4 w-4" />
            </span>
            <input
              type="text"
              value={projectTitle}
              onChange={(e) => setProjectTitle(e.target.value)}
              className="bg-transparent text-lg font-bold text-foreground focus:outline-none focus:ring-1 focus:ring-primary rounded px-1.5 py-0.5 border border-transparent hover:border-border transition-colors"
              placeholder="Video Editor"
            />
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">
            Professional AI Video Editor • Multi-Track Timeline • Neural Voiceover • FFmpeg Composition Engine
          </p>
        </div>

        {/* Global Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Undo / Redo */}
          <div className="flex items-center rounded-lg border border-border bg-secondary/50 p-0.5">
            <Button
              size="sm"
              variant="ghost"
              className="h-8 w-8 p-0"
              onClick={handleUndo}
              disabled={historyIndex <= 0}
              title="Undo (Ctrl+Z)"
            >
              <Undo2 className="h-4 w-4" />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="h-8 w-8 p-0"
              onClick={handleRedo}
              disabled={historyIndex >= history.length - 1}
              title="Redo (Ctrl+Y)"
            >
              <Redo2 className="h-4 w-4" />
            </Button>
          </div>

          {/* Aspect Ratio Picker */}
          <div className="flex items-center gap-1.5 rounded-lg border border-border bg-secondary/50 px-2 py-1">
            <Smartphone className="h-3.5 w-3.5 text-muted-foreground" />
            <Select value={aspectRatio} onValueChange={(v: any) => setAspectRatio(v)}>
              <SelectTrigger className="h-7 w-[115px] border-none bg-transparent p-0 text-xs font-semibold">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="9:16">9:16 Shorts/Reels</SelectItem>
                <SelectItem value="16:9">16:9 YouTube</SelectItem>
                <SelectItem value="1:1">1:1 Square</SelectItem>
                <SelectItem value="4:5">4:5 Instagram</SelectItem>
                <SelectItem value="21:9">21:9 Cinematic</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Safe Zones Toggle */}
          <Button
            size="sm"
            variant={showSafeZones ? "secondary" : "ghost"}
            className="h-8 text-xs gap-1.5"
            onClick={() => setShowSafeZones(!showSafeZones)}
            title="Toggle Safe Zones"
          >
            <Eye className="h-3.5 w-3.5" />
            Safe Zones
          </Button>

          {/* Add Text Quick Button */}
          <Button
            size="sm"
            variant="outline"
            className="h-8 text-xs gap-1.5 text-amber-500 border-amber-500/30 hover:bg-amber-500/10"
            onClick={handleOpenAddText}
          >
            <Type className="h-3.5 w-3.5" />
            Add Text
          </Button>

          {/* Save Draft */}
          <Button
            size="sm"
            variant="outline"
            className="h-8 text-xs gap-1.5"
            onClick={handleSaveDraft}
            disabled={isSavingDraft}
          >
            {isSavingDraft ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Save Draft
          </Button>

          {/* Export Button */}
          <Button
            size="sm"
            className="h-8 text-xs gap-1.5 bg-primary text-primary-foreground hover:bg-primary/90 font-semibold shadow-md shadow-primary/20"
            onClick={() => setExportModalOpen(true)}
          >
            <Download className="h-3.5 w-3.5" />
            Export Video
          </Button>
        </div>
      </div>

      {/* 2. MAIN 3-PANEL WORKSPACE */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* LEFT PANEL: UPLOAD FIRST, then AI Tools, Audio & Subtitles (3 cols) */}
        <div className="lg:col-span-3">
          <Card className="h-full border-border bg-card/60 backdrop-blur-md">
            <Tabs defaultValue="media" className="w-full">
              <TabsList className="grid w-full grid-cols-4 bg-secondary/60 p-1 rounded-t-lg">
                <TabsTrigger value="media" className="text-xs gap-1 py-1.5 font-bold">
                  <Film className="h-3.5 w-3.5 text-primary" /> Upload
                </TabsTrigger>
                <TabsTrigger value="ai" className="text-xs gap-1 py-1.5">
                  <Sparkles className="h-3.5 w-3.5 text-primary" /> AI Tools
                </TabsTrigger>
                <TabsTrigger value="captions" className="text-xs gap-1 py-1.5">
                  <Type className="h-3.5 w-3.5 text-amber-500" /> Captions
                </TabsTrigger>
                <TabsTrigger value="audio" className="text-xs gap-1 py-1.5">
                  <Music className="h-3.5 w-3.5 text-pink-500" /> Audio
                </TabsTrigger>
              </TabsList>

              {/* TAB 1: UPLOAD MEDIA FIRST (Feature #2) */}
              <TabsContent value="media" className="p-3.5 space-y-3.5">
                {/* Drag-and-Drop Upload Area */}
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    if (e.dataTransfer.files) handleUploadFiles(e.dataTransfer.files);
                  }}
                  className="rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 p-4 text-center hover:bg-primary/10 transition-all cursor-pointer space-y-2"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="video/*,image/*,audio/*"
                    multiple
                    className="hidden"
                    onChange={(e) => {
                      if (e.target.files) handleUploadFiles(e.target.files);
                    }}
                  />
                  <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-primary/20 text-primary">
                    <UploadCloud className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-xs font-bold text-foreground">Upload Videos, Photos & Audio</p>
                    <p className="text-[11px] text-muted-foreground mt-0.5">
                      Drag & drop files or click to browse
                    </p>
                  </div>
                  <Badge variant="outline" className="text-[10px] bg-secondary/50">
                    MP4 • MOV • JPG • PNG • MP3 • WAV
                  </Badge>
                </div>

                {/* Upload Progress Bar */}
                {isUploading && (
                  <div className="space-y-1.5 rounded-lg border border-primary/30 bg-primary/10 p-2.5">
                    <div className="flex justify-between text-xs font-semibold text-primary">
                      <span>Uploading to Media Library...</span>
                      <span>{uploadProgress}%</span>
                    </div>
                    <Progress value={uploadProgress} className="h-1.5" />
                  </div>
                )}

                {/* Uploaded Media Library Cards */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground">Media Assets ({uploadedMedia.length})</span>
                    <span className="text-[10px] text-muted-foreground">Click to add to timeline</span>
                  </div>

                  <div className="space-y-2 max-h-[360px] overflow-y-auto pr-1">
                    {uploadedMedia.map((m) => (
                      <div
                        key={m.id}
                        className="rounded-lg border border-border p-2 bg-secondary/30 hover:border-primary/50 transition-all flex items-center justify-between gap-2"
                      >
                        <div className="flex items-center gap-2.5 overflow-hidden">
                          {m.type === "image" ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img
                              src={m.url}
                              alt={m.name}
                              className="h-11 w-11 rounded object-cover border border-border shrink-0"
                            />
                          ) : m.thumbnailUrl ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img
                              src={m.thumbnailUrl}
                              alt={m.name}
                              className="h-11 w-11 rounded object-cover border border-border shrink-0"
                            />
                          ) : (
                            <div className="h-11 w-11 rounded bg-secondary flex items-center justify-center shrink-0 text-muted-foreground border border-border">
                              {m.type === "audio" ? <Music className="h-5 w-5" /> : <Film className="h-5 w-5" />}
                            </div>
                          )}

                          <div className="min-w-0">
                            <p className="text-xs font-semibold text-foreground truncate">{m.name}</p>
                            <div className="flex items-center gap-1.5 mt-0.5">
                              <Badge variant="secondary" className="text-[9px] uppercase px-1 py-0 h-4">
                                {m.type}
                              </Badge>
                              <span className="text-[10px] text-muted-foreground font-mono">
                                {formatTime(m.duration)}
                              </span>
                            </div>
                          </div>
                        </div>

                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-7 px-2 text-xs text-primary hover:bg-primary/20 shrink-0 font-semibold"
                          onClick={() => handleAddMediaToTimeline(m)}
                        >
                          + Add
                        </Button>
                      </div>
                    ))}
                  </div>
                </div>
              </TabsContent>

              {/* TAB 2: AI TOOLS */}
              <TabsContent value="ai" className="p-3.5 space-y-3.5">
                {/* Silence Auto-Removal */}
                <div className="rounded-lg border border-primary/20 bg-primary/5 p-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                      <Zap className="h-3.5 w-3.5 text-primary" /> Silence Auto-Removal
                    </span>
                    <Badge variant="outline" className="text-[10px] bg-primary/10 border-primary/30 text-primary">
                      AI Cut
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Scans waveform, detects dead silence below -30dB, and cuts pauses.
                  </p>
                  <Button size="sm" className="w-full h-8 text-xs gap-1.5" onClick={handleSilenceRemoval}>
                    <Scissors className="h-3.5 w-3.5" /> Remove Pauses & Tighten
                  </Button>
                </div>

                {/* Auto AI Captions */}
                <div className="rounded-lg border border-border p-3 bg-secondary/30 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                      <FileText className="h-3.5 w-3.5 text-amber-500" /> Auto AI Captions
                    </span>
                    <Badge variant="outline" className="text-[10px]">
                      Whisper
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Synthesizes word-for-word spoken transcript with karaoke timing.
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full h-8 text-xs gap-1.5"
                    onClick={handleGenerateCaptions}
                  >
                    <Sparkles className="h-3.5 w-3.5 text-primary" /> Generate Auto Captions
                  </Button>
                </div>

                {/* Neural AI Voiceover */}
                <div className="rounded-lg border border-border p-3 bg-secondary/30 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                      <Radio className="h-3.5 w-3.5 text-indigo-500" /> Neural Voiceover
                    </span>
                    <Badge variant="outline" className="text-[10px]">
                      Edge TTS
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Generate studio-grade narration from any script with natural cadence.
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full h-8 text-xs gap-1.5"
                    onClick={() => {
                      setVoicePreviewAudioUrl(null);
                      setVoiceoverModalOpen(true);
                    }}
                  >
                    <Mic className="h-3.5 w-3.5 text-indigo-500" /> Create AI Voiceover
                  </Button>
                </div>

                {/* Subtitle Translation (Feature #7: ONLY English and Hindi) */}
                <div className="rounded-lg border border-border p-3 bg-secondary/30 space-y-2">
                  <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                    <Languages className="h-3.5 w-3.5 text-emerald-500" /> Subtitle Translation
                  </span>
                  <p className="text-[11px] text-muted-foreground">
                    Translate existing subtitles while preserving timestamps and ordering.
                  </p>
                  <div className="grid grid-cols-2 gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-8 text-xs justify-center border-border hover:border-emerald-500/50"
                      onClick={() => handleTranslateCaptions("English")}
                    >
                      → English
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-8 text-xs justify-center border-border hover:border-emerald-500/50"
                      onClick={() => handleTranslateCaptions("Hindi")}
                    >
                      → Hindi
                    </Button>
                  </div>
                </div>
              </TabsContent>

              {/* TAB 3: CAPTIONS & CUSTOM TEXT (Features #4 & #5) */}
              <TabsContent value="captions" className="p-3.5 space-y-3.5">
                {/* Add Custom Text Button */}
                <Button
                  size="sm"
                  className="w-full h-8 text-xs gap-1.5 bg-amber-500 hover:bg-amber-600 text-black font-semibold"
                  onClick={handleOpenAddText}
                >
                  <Plus className="h-3.5 w-3.5" /> Add Custom Text Overlay
                </Button>

                {/* Custom Text Overlays List */}
                {customTextOverlays.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-[11px] font-bold text-foreground">Custom Text Overlays</span>
                    <div className="space-y-1 max-h-28 overflow-y-auto pr-1">
                      {customTextOverlays.map((txt) => (
                        <div
                          key={txt.id}
                          className="flex items-center justify-between p-1.5 rounded border border-amber-500/30 bg-amber-500/5 text-xs"
                        >
                          <span className="font-semibold text-amber-400 truncate">{txt.text}</span>
                          <div className="flex items-center gap-1 shrink-0">
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-5 px-1.5 text-[10px]"
                              onClick={() => {
                                setEditingTextItem(txt);
                                setTextModalOpen(true);
                              }}
                            >
                              Edit
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-5 px-1.5 text-[10px] text-destructive hover:bg-destructive/10"
                              onClick={() => handleDeleteCustomText(txt.id)}
                            >
                              ✕
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-between pt-1 border-t border-border">
                  <Label className="text-xs font-bold text-foreground">Enable Subtitles</Label>
                  <Switch checked={captionsEnabled} onCheckedChange={setCaptionsEnabled} />
                </div>

                {/* Style Templates */}
                <div className="space-y-1.5">
                  <Label className="text-[11px] text-muted-foreground">Subtitle Style Template</Label>
                  <Select value={captionStyle} onValueChange={(v: any) => setCaptionStyle(v)}>
                    <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="hormozi">🔥 Hormozi Pop (Yellow/Lime)</SelectItem>
                      <SelectItem value="neon">⚡ Electric Neon Cyan</SelectItem>
                      <SelectItem value="karaoke">🎤 Karaoke Magenta Highlight</SelectItem>
                      <SelectItem value="cinematic">🎬 Cinematic Gold Serif</SelectItem>
                      <SelectItem value="minimal">🧊 Minimal Frosted Glass</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* SRT Import / Export */}
                <div className="flex items-center gap-2 pt-2 border-t border-border">
                  <Button size="sm" variant="outline" className="flex-1 h-7 text-xs gap-1" onClick={handleExportSrt}>
                    <Download className="h-3 w-3" /> Export SRT
                  </Button>
                  <label className="flex-1">
                    <Button size="sm" variant="outline" className="w-full h-7 text-xs gap-1 cursor-pointer" asChild>
                      <span>
                        <UploadCloud className="h-3 w-3" /> Import SRT
                      </span>
                    </Button>
                    <input type="file" accept=".srt" className="hidden" onChange={handleImportSrt} />
                  </label>
                </div>

                {/* Subtitle Line List */}
                <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
                  {subtitles.map((sub, idx) => (
                    <div
                      key={sub.id}
                      onClick={() => {
                        setSelectedSubtitleId(sub.id);
                        handleScrub(sub.start);
                      }}
                      className={cn(
                        "p-2 rounded border text-xs cursor-pointer transition-all",
                        currentTime >= sub.start && currentTime < sub.end
                          ? "border-primary bg-primary/10 text-primary font-semibold"
                          : "border-border hover:bg-secondary/40 text-foreground"
                      )}
                    >
                      <div className="flex justify-between text-[10px] text-muted-foreground mb-0.5">
                        <span>Line #{idx + 1}</span>
                        <span>
                          {formatTime(sub.start)} - {formatTime(sub.end)}
                        </span>
                      </div>
                      <p className="truncate">{sub.text}</p>
                    </div>
                  ))}
                </div>
              </TabsContent>

              {/* TAB 4: AUDIO & SOUND EFFECTS */}
              <TabsContent value="audio" className="p-3.5 space-y-3.5">
                {/* Live Mic Recording */}
                <div className="rounded-lg border border-border p-3 bg-secondary/30 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                      <Mic className="h-3.5 w-3.5 text-red-500" /> Record Live Voice
                    </span>
                    {isRecordingMic && (
                      <Badge variant="destructive" className="animate-pulse text-[10px]">
                        REC {recordSeconds}s
                      </Badge>
                    )}
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Record microphone audio directly into the timeline audio track.
                  </p>
                  {!isRecordingMic ? (
                    <Button
                      size="sm"
                      variant="outline"
                      className="w-full h-8 text-xs gap-1.5 text-red-500 border-red-500/30 hover:bg-red-500/10"
                      onClick={startMicRecording}
                    >
                      <Disc className="h-3.5 w-3.5" /> Start Recording
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      className="w-full h-8 text-xs gap-1.5 bg-red-600 text-white hover:bg-red-700"
                      onClick={stopMicRecording}
                    >
                      <MicOff className="h-3.5 w-3.5" /> Stop & Insert to Timeline
                    </Button>
                  )}
                </div>

                {/* Music Presets */}
                <div className="space-y-2">
                  <span className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                    <Music className="h-3.5 w-3.5 text-pink-500" /> Background Music
                  </span>
                  <div className="space-y-1.5">
                    {MUSIC_TRACKS.map((t) => (
                      <div
                        key={t.id}
                        onClick={() => {
                          setSelectedMusic(t.id);
                          playSfx(t.freq, "music");
                        }}
                        className={cn(
                          "flex items-center justify-between p-2 rounded-lg border text-xs cursor-pointer transition-all",
                          selectedMusic === t.id
                            ? "border-primary bg-primary/10 font-bold text-primary"
                            : "border-border hover:bg-secondary/50 text-foreground"
                        )}
                      >
                        <div>
                          <p className="text-xs">{t.name}</p>
                          <p className="text-[10px] text-muted-foreground">{t.mood}</p>
                        </div>
                        {selectedMusic === t.id && <Check className="h-3.5 w-3.5 text-primary" />}
                      </div>
                    ))}
                  </div>
                </div>

                {/* SFX Quick Library */}
                <div className="space-y-2">
                  <span className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                    <Disc className="h-3.5 w-3.5 text-amber-500" /> Sound Effects (SFX)
                  </span>
                  <div className="grid grid-cols-2 gap-1.5">
                    {SFX_PRESETS.map((sfx) => (
                      <Button
                        key={sfx.id}
                        size="sm"
                        variant="outline"
                        className="h-7 text-[11px] justify-start"
                        onClick={() => playSfx(sfx.freq, sfx.type)}
                      >
                        🔊 {sfx.name}
                      </Button>
                    ))}
                  </div>
                </div>
              </TabsContent>
            </Tabs>
          </Card>
        </div>

        {/* CENTER PANEL: Preview Canvas & Transport Player (6 cols) */}
        <div className="lg:col-span-6 space-y-3">
          <Card className="border-border bg-black/90 overflow-hidden shadow-2xl relative flex flex-col items-center justify-center p-2 min-h-[460px]">
            {/* Aspect Ratio Bounding Container */}
            <div
              className={cn(
                "relative flex items-center justify-center overflow-hidden rounded-lg shadow-inner bg-black",
                aspectRatio === "9:16" && "w-[260px] h-[460px]",
                aspectRatio === "16:9" && "w-full max-w-[540px] h-[304px]",
                aspectRatio === "1:1" && "w-[360px] h-[360px]",
                aspectRatio === "4:5" && "w-[300px] h-[375px]",
                aspectRatio === "21:9" && "w-full max-w-[580px] h-[248px]"
              )}
            >
              {/* HTML5 Rendering Canvas */}
              <canvas ref={canvasRef} className="w-full h-full object-contain pointer-events-none" />

              {/* Underlying video element providing frames */}
              <video
                ref={videoRef}
                src={activeClip?.mediaType === "image" ? "" : activeClip?.sourceUrl || DEFAULT_SAMPLE_VIDEO}
                className="hidden"
                crossOrigin="anonymous"
                playsInline
                muted={isMuted}
                onTimeUpdate={handleTimeUpdate}
                onLoadedMetadata={handleLoadedMetadata}
              />
            </div>

            {/* In-Preview Aspect Ratio Tag */}
            <div className="absolute top-4 left-4 z-10 flex items-center gap-1.5 rounded-full bg-black/60 px-2.5 py-1 text-[11px] font-semibold text-white backdrop-blur-md border border-white/10">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
              {aspectRatio} • {formatTime(currentTime)} / {formatTime(duration)}
            </div>
          </Card>

          {/* Transport Player Bar */}
          <div className="flex items-center justify-between rounded-xl border border-border bg-card/70 px-4 py-2.5 backdrop-blur-md">
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                className="h-9 w-9 p-0 rounded-full"
                onClick={() => handleScrub(currentTime - 5)}
                title="Rewind 5s (J)"
              >
                <RotateCcw className="h-4 w-4" />
              </Button>
              <Button
                size="sm"
                className="h-10 w-10 p-0 rounded-full bg-primary text-primary-foreground hover:bg-primary/90 shadow-md shadow-primary/20"
                onClick={togglePlay}
                title="Play/Pause (Space)"
              >
                {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5 ml-0.5" />}
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="h-9 w-9 p-0 rounded-full"
                onClick={() => handleScrub(currentTime + 5)}
                title="Forward 5s (L)"
              >
                <RotateCw className="h-4 w-4" />
              </Button>
              <span className="font-mono text-xs font-semibold text-foreground ml-2">
                {formatTime(currentTime)}
              </span>
            </div>

            {/* Center Quick Clip Actions (Trim, Split, Duplicate, Delete) */}
            <div className="flex items-center gap-1.5">
              <Button
                size="sm"
                variant="secondary"
                className="h-8 text-xs gap-1 font-semibold text-primary"
                onClick={openTrimModal}
                title="Trim Clip Range"
              >
                <Scissors className="h-3.5 w-3.5 text-primary" /> Trim
              </Button>
              <Button size="sm" variant="ghost" className="h-8 text-xs gap-1" onClick={handleSplitClip} title="Split Clip (S)">
                <Split className="h-3.5 w-3.5 text-primary" /> Split
              </Button>
              <Button size="sm" variant="ghost" className="h-8 text-xs gap-1" onClick={handleDuplicateClip} title="Duplicate Clip (D)">
                <Copy className="h-3.5 w-3.5 text-indigo-500" /> Duplicate
              </Button>
              <Button size="sm" variant="ghost" className="h-8 text-xs gap-1 text-red-500 hover:text-red-400" onClick={handleDeleteClip} title="Delete Clip">
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </Button>
            </div>

            {/* Volume & Fullscreen */}
            <div className="flex items-center gap-2">
              <button
                onClick={() => setIsMuted(!isMuted)}
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                {isMuted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
              </button>
              <input
                type="range"
                min={0}
                max={200}
                value={masterVolume}
                onChange={(e) => {
                  const val = parseInt(e.target.value);
                  setMasterVolume(val);
                  if (videoRef.current) videoRef.current.volume = Math.min(1.0, val / 100);
                }}
                className="w-16 accent-primary h-1 bg-secondary rounded"
              />
            </div>
          </div>
        </div>

        {/* RIGHT PANEL: Properties Inspector (3 cols) */}
        <div className="lg:col-span-3">
          <Card className="h-full border-border bg-card/60 backdrop-blur-md">
            <Tabs defaultValue="transform" className="w-full">
              <TabsList className="grid w-full grid-cols-3 bg-secondary/60 p-1 rounded-t-lg">
                <TabsTrigger value="transform" className="text-xs py-1.5">
                  <Sliders className="h-3.5 w-3.5 mr-1" /> Clip
                </TabsTrigger>
                <TabsTrigger value="color" className="text-xs py-1.5">
                  <Palette className="h-3.5 w-3.5 mr-1" /> Color
                </TabsTrigger>
                <TabsTrigger value="watermark" className="text-xs py-1.5">
                  <ImageIcon className="h-3.5 w-3.5 mr-1" /> Logo
                </TabsTrigger>
              </TabsList>

              {/* TAB 1: CLIP INSPECTOR (Trim, Speed, Reverse, Freeze, Transform) */}
              <TabsContent value="transform" className="p-3.5 space-y-4">
                {/* Working Trim Controls Section (Feature #3) */}
                <div className="space-y-2 rounded-lg border border-primary/20 bg-primary/5 p-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
                      <Scissors className="h-3.5 w-3.5 text-primary" /> Clip Trimming
                    </span>
                    <Badge variant="outline" className="text-[10px] text-primary">
                      {formatTime(activeClip ? activeClip.trimEnd - activeClip.trimStart : 0)}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                    <span>In: {formatTime(activeClip?.trimStart || 0)}</span>
                    <span>Out: {formatTime(activeClip?.trimEnd || 60)}</span>
                  </div>
                  <Button size="sm" className="w-full h-7 text-xs gap-1.5" onClick={openTrimModal}>
                    <Scissors className="h-3.5 w-3.5" /> Adjust Start & End Trim
                  </Button>
                </div>

                {/* Speed Control */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <Label className="text-xs font-semibold text-foreground">Speed Control</Label>
                    <span className="text-xs font-mono font-bold text-primary">{activeClip?.speed || 1.0}x</span>
                  </div>
                  <div className="grid grid-cols-4 gap-1">
                    {[0.5, 1.0, 1.5, 2.0].map((s) => (
                      <Button
                        key={s}
                        size="sm"
                        variant={activeClip?.speed === s ? "default" : "outline"}
                        className="h-7 text-[11px]"
                        onClick={() => handleSpeedChange(s)}
                      >
                        {s}x
                      </Button>
                    ))}
                  </div>
                </div>

                {/* Transform Actions */}
                <div className="space-y-2">
                  <Label className="text-xs font-semibold text-foreground">Transform & Framing</Label>
                  <div className="grid grid-cols-3 gap-1.5">
                    <Button size="sm" variant="outline" className="h-7 text-xs" onClick={() => handleRotate(90)}>
                      ⟳ 90°
                    </Button>
                    <Button size="sm" variant="outline" className="h-7 text-xs" onClick={handleFlipH}>
                      ⇄ Flip H
                    </Button>
                    <Button size="sm" variant="outline" className="h-7 text-xs" onClick={handleFlipV}>
                      ⇅ Flip V
                    </Button>
                  </div>
                </div>

                {/* Reframe Mode */}
                <div className="space-y-1.5">
                  <Label className="text-xs font-semibold text-foreground">Auto-Reframe Background</Label>
                  <Select value={reframeMode} onValueChange={(v: any) => setReframeMode(v)}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="blur">Blurred Glassmorphism</SelectItem>
                      <SelectItem value="fill">Crop to Fill Frame</SelectItem>
                      <SelectItem value="fit">Fit with Black Bars</SelectItem>
                      <SelectItem value="gradient">Deep Space Gradient</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Action Operations (Reverse, Freeze) */}
                <div className="space-y-2 pt-2 border-t border-border">
                  <Label className="text-xs font-semibold text-foreground">Action Operations</Label>
                  <div className="grid grid-cols-2 gap-1.5">
                    <Button size="sm" variant="outline" className="h-7 text-xs" onClick={handleReverseVideo}>
                      ⏪ Reverse
                    </Button>
                    <Button size="sm" variant="outline" className="h-7 text-xs" onClick={handleFreezeFrame}>
                      ❄ Freeze (2s)
                    </Button>
                  </div>
                </div>

                {/* VFX Toggles */}
                <div className="space-y-2 pt-2 border-t border-border">
                  <div className="flex items-center justify-between">
                    <Label className="text-xs text-foreground">RGB Glitch Effect</Label>
                    <Switch checked={vfxGlitch} onCheckedChange={setVfxGlitch} />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label className="text-xs text-foreground">Camera Shake</Label>
                    <Switch checked={vfxShake} onCheckedChange={setVfxShake} />
                  </div>
                </div>
              </TabsContent>

              {/* TAB 2: COLOR GRADING & LUTS */}
              <TabsContent value="color" className="p-3.5 space-y-3.5">
                <div className="space-y-1.5">
                  <Label className="text-xs font-semibold text-foreground">Cinematic LUT Presets</Label>
                  <Select value={selectedLut} onValueChange={(v: any) => setSelectedLut(v)}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {LUT_PRESETS.map((lut) => (
                        <SelectItem key={lut.id} value={lut.id}>
                          {lut.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2.5">
                  <div>
                    <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                      <span>Brightness</span>
                      <span>{brightness}%</span>
                    </div>
                    <input
                      type="range"
                      min={50}
                      max={150}
                      value={brightness}
                      onChange={(e) => setBrightness(parseInt(e.target.value))}
                      className="w-full accent-primary h-1 bg-secondary rounded"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                      <span>Contrast</span>
                      <span>{contrast}%</span>
                    </div>
                    <input
                      type="range"
                      min={50}
                      max={150}
                      value={contrast}
                      onChange={(e) => setContrast(parseInt(e.target.value))}
                      className="w-full accent-primary h-1 bg-secondary rounded"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                      <span>Saturation</span>
                      <span>{saturation}%</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={200}
                      value={saturation}
                      onChange={(e) => setSaturation(parseInt(e.target.value))}
                      className="w-full accent-primary h-1 bg-secondary rounded"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                      <span>Vignette Edge Shadow</span>
                      <span>{vignette}%</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      value={vignette}
                      onChange={(e) => setVignette(parseInt(e.target.value))}
                      className="w-full accent-primary h-1 bg-secondary rounded"
                    />
                  </div>
                </div>

                <Button
                  size="sm"
                  variant="ghost"
                  className="w-full h-7 text-[11px] text-muted-foreground hover:text-foreground"
                  onClick={() => {
                    setBrightness(100);
                    setContrast(100);
                    setSaturation(100);
                    setTemperature(0);
                    setVignette(0);
                    setSelectedLut("none");
                  }}
                >
                  Reset Color Adjustments
                </Button>
              </TabsContent>

              {/* TAB 3: WATERMARK & LOGO OVERLAY */}
              <TabsContent value="watermark" className="p-3.5 space-y-3.5">
                <input ref={logoInputRef} type="file" accept="image/*" className="hidden" onChange={handleLogoUpload} />

                {overlayImage ? (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-foreground">Brand Watermark</span>
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-6 text-[10px] text-destructive hover:bg-destructive/10"
                        onClick={() => {
                          setOverlayImage(null);
                          logoImgRef.current = null;
                        }}
                      >
                        Remove
                      </Button>
                    </div>

                    <div className="space-y-1">
                      <Label className="text-[11px] text-muted-foreground">Position</Label>
                      <Select value={overlayPosition} onValueChange={(v: any) => setOverlayPosition(v)}>
                        <SelectTrigger className="h-8 text-xs">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="top-right">Top Right</SelectItem>
                          <SelectItem value="top-left">Top Left</SelectItem>
                          <SelectItem value="bottom-right">Bottom Right</SelectItem>
                          <SelectItem value="bottom-left">Bottom Left</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div>
                      <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                        <span>Opacity</span>
                        <span>{overlayOpacity}%</span>
                      </div>
                      <input
                        type="range"
                        min={10}
                        max={100}
                        value={overlayOpacity}
                        onChange={(e) => setOverlayOpacity(parseInt(e.target.value))}
                        className="w-full accent-primary h-1 bg-secondary rounded"
                      />
                    </div>

                    <div>
                      <div className="flex justify-between text-[11px] text-muted-foreground mb-1">
                        <span>Size Scale</span>
                        <span>{overlayScale}%</span>
                      </div>
                      <input
                        type="range"
                        min={10}
                        max={40}
                        value={overlayScale}
                        onChange={(e) => setOverlayScale(parseInt(e.target.value))}
                        className="w-full accent-primary h-1 bg-secondary rounded"
                      />
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-6 space-y-2">
                    <ImageIcon className="h-8 w-8 text-muted-foreground mx-auto" />
                    <p className="text-xs text-muted-foreground">Add a transparent PNG logo or watermark overlay.</p>
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-8 text-xs gap-1.5"
                      onClick={() => logoInputRef.current?.click()}
                    >
                      <UploadCloud className="h-3.5 w-3.5" /> Upload Brand Logo
                    </Button>
                  </div>
                )}
              </TabsContent>
            </Tabs>
          </Card>
        </div>
      </div>

      {/* 3. MULTI-TRACK PROFESSIONAL TIMELINE */}
      <Card className="border-border bg-card/75 backdrop-blur-md overflow-hidden">
        <div className="border-b border-border bg-secondary/40 px-4 py-2 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
              <Layers className="h-4 w-4 text-primary" /> Multi-Track Timeline
            </span>
            <div className="flex items-center gap-1 text-[11px] text-muted-foreground font-mono">
              <span>Zoom:</span>
              <button
                onClick={() => setTimelineZoom(Math.max(0.5, timelineZoom - 0.25))}
                className="px-1.5 py-0.5 rounded border border-border hover:bg-secondary"
              >
                -
              </button>
              <span>{Math.round(timelineZoom * 100)}%</span>
              <button
                onClick={() => setTimelineZoom(Math.min(2.5, timelineZoom + 0.25))}
                className="px-1.5 py-0.5 rounded border border-border hover:bg-secondary"
              >
                +
              </button>
            </div>
          </div>

          <div className="text-xs font-mono font-semibold text-muted-foreground">
            Clips: {clips.length} • Texts: {customTextOverlays.length} • Subtitles: {subtitles.length}
          </div>
        </div>

        {/* Timeline Tracks Canvas Area */}
        <div className="p-4 space-y-2.5 overflow-x-auto min-h-[220px] select-none relative">
          {/* Timeline Playhead Ruler */}
          <div className="relative h-6 w-full border-b border-border/80 flex items-center text-[10px] font-mono text-muted-foreground">
            <div
              className="absolute top-0 bottom-0 w-0.5 bg-red-500 z-30 pointer-events-none transition-all"
              style={{ left: `${Math.min(100, (currentTime / Math.max(duration, 1)) * 100)}%` }}
            >
              <div className="h-3 w-3 -ml-1.5 bg-red-500 rotate-45 rounded-sm" />
            </div>
            {[0, 10, 20, 30, 40, 50, 60].map((sec) => (
              <span key={sec} className="absolute" style={{ left: `${(sec / 60) * 100}%` }}>
                {sec}s
              </span>
            ))}
          </div>

          {/* TRACK 1: Text & Subtitles Track */}
          <div className="relative h-10 rounded-lg border border-amber-500/30 bg-amber-500/5 flex items-center px-2">
            <span className="text-[10px] font-bold text-amber-500 uppercase tracking-wider w-16 shrink-0 flex items-center gap-1">
              <Type className="h-3 w-3" /> Text
            </span>
            <div className="relative flex-1 h-8">
              {/* Custom Text Overlays */}
              {customTextOverlays.map((txt) => {
                const leftPct = (txt.start / Math.max(duration, 1)) * 100;
                const widthPct = Math.max(3, ((txt.end - txt.start) / Math.max(duration, 1)) * 100);
                const isActive = currentTime >= txt.start && currentTime <= txt.end;
                return (
                  <div
                    key={txt.id}
                    onClick={() => {
                      setEditingTextItem(txt);
                      setTextModalOpen(true);
                      handleScrub(txt.start);
                    }}
                    className={cn(
                      "absolute top-0 bottom-0 rounded px-1.5 text-[10px] font-bold flex items-center truncate cursor-pointer transition-all border",
                      isActive
                        ? "bg-amber-500 text-black border-amber-300 shadow-md shadow-amber-500/30"
                        : "bg-amber-500/30 text-amber-300 border-amber-500/50 hover:bg-amber-500/40"
                    )}
                    style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                    title={`Custom Text: ${txt.text}`}
                  >
                    🏷 {txt.text}
                  </div>
                );
              })}

              {/* Subtitles */}
              {subtitles.map((sub) => {
                const leftPct = (sub.start / Math.max(duration, 1)) * 100;
                const widthPct = Math.max(2, ((sub.end - sub.start) / Math.max(duration, 1)) * 100);
                const isActive = currentTime >= sub.start && currentTime < sub.end;
                return (
                  <div
                    key={sub.id}
                    onClick={() => handleScrub(sub.start)}
                    className={cn(
                      "absolute top-0 bottom-0 rounded px-1.5 text-[9px] font-medium flex items-center truncate cursor-pointer transition-all border opacity-80",
                      isActive
                        ? "bg-amber-400 text-black border-amber-300 font-bold"
                        : "bg-amber-500/20 text-amber-200 border-amber-500/30 hover:bg-amber-500/30"
                    )}
                    style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                    title={sub.text}
                  >
                    {sub.text}
                  </div>
                );
              })}
            </div>
          </div>

          {/* TRACK 2: Overlay / PiP Track */}
          <div className="relative h-9 rounded-lg border border-indigo-500/30 bg-indigo-500/5 flex items-center px-2">
            <span className="text-[10px] font-bold text-indigo-500 uppercase tracking-wider w-16 shrink-0 flex items-center gap-1">
              <Layers className="h-3 w-3" /> PiP
            </span>
            <div className="relative flex-1 h-7">
              {overlayImage && (
                <div className="absolute top-0 bottom-0 left-0 w-full rounded bg-indigo-500/20 border border-indigo-500/40 px-2 flex items-center text-[10px] font-medium text-indigo-300">
                  Brand Watermark Overlay ({overlayPosition})
                </div>
              )}
            </div>
          </div>

          {/* TRACK 3: Main Video & Photo Track */}
          <div className="relative h-14 rounded-lg border border-primary/30 bg-primary/5 flex items-center px-2">
            <span className="text-[10px] font-bold text-primary uppercase tracking-wider w-16 shrink-0 flex items-center gap-1">
              <Film className="h-3 w-3" /> Video
            </span>
            <div className="relative flex-1 h-11 flex gap-1">
              {clips.map((c) => {
                const isSel = c.id === selectedClipId;
                const effectiveDur = c.trimEnd - c.trimStart;
                return (
                  <div
                    key={c.id}
                    onClick={() => setSelectedClipId(c.id)}
                    className={cn(
                      "flex-1 relative rounded-md border p-1.5 flex flex-col justify-between cursor-pointer transition-all overflow-hidden",
                      isSel
                        ? "border-primary bg-primary/25 shadow-md shadow-primary/25"
                        : "border-border/70 bg-card/80 hover:border-primary/50"
                    )}
                  >
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-bold text-foreground truncate flex items-center gap-1">
                        {c.mediaType === "image" ? <ImageIcon className="h-3 w-3 text-emerald-400" /> : <Film className="h-3 w-3 text-primary" />}
                        {c.name}
                      </span>
                      <div className="flex items-center gap-1 font-mono text-[9px] text-muted-foreground">
                        <span>{formatTime(effectiveDur)}</span>
                        <span>{c.speed}x</span>
                      </div>
                    </div>
                    {/* Visual filmstrip wave */}
                    <div className="h-2 w-full flex items-center gap-0.5 opacity-60">
                      {Array.from({ length: 16 }).map((_, i) => (
                        <div
                          key={i}
                          className="flex-1 bg-primary/50 rounded-xs"
                          style={{ height: `${20 + (i % 5) * 16}%` }}
                        />
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* TRACK 4: Audio & Voiceovers Track */}
          <div className="relative h-9 rounded-lg border border-pink-500/30 bg-pink-500/5 flex items-center px-2">
            <span className="text-[10px] font-bold text-pink-500 uppercase tracking-wider w-16 shrink-0 flex items-center gap-1">
              <Music className="h-3 w-3" /> Audio
            </span>
            <div className="relative flex-1 h-7 flex gap-2">
              {selectedMusic !== "none" && (
                <div className="flex-1 rounded bg-pink-500/20 border border-pink-500/40 px-2 flex items-center justify-between text-[10px] font-medium text-pink-300">
                  <span>🎵 {MUSIC_TRACKS.find((m) => m.id === selectedMusic)?.name}</span>
                  <span>{musicVolume}%</span>
                </div>
              )}
              {activeVoiceovers.map((vo) => (
                <div
                  key={vo.id}
                  className="rounded bg-indigo-500/20 border border-indigo-500/40 px-2 flex items-center text-[10px] font-medium text-indigo-300"
                >
                  🎙 {vo.name}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Card>

      {/* 4. MODALS & DIALOGS */}

      {/* WORKING TRIM DIALOG (Feature #3) */}
      <Dialog open={trimModalOpen} onOpenChange={setTrimModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Scissors className="h-5 w-5 text-primary" />
              Trim Clip Range
            </DialogTitle>
            <DialogDescription>
              Set precise start and end trim boundaries for the selected video clip.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-2">
            <div className="rounded-lg border border-border p-3 bg-secondary/30 space-y-1">
              <span className="text-xs font-semibold text-foreground">Selected Clip:</span>
              <p className="text-xs text-muted-foreground truncate">{activeClip?.name}</p>
              <p className="text-[11px] text-primary font-mono">
                Original Duration: {formatTime(duration)}
              </p>
            </div>

            {/* In-Point and Out-Point Controls */}
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Start Time (seconds)</Label>
                <div className="flex gap-1.5">
                  <Input
                    type="number"
                    step="0.1"
                    min="0"
                    max={trimEndVal - 0.2}
                    value={trimStartVal}
                    onChange={(e) => setTrimStartVal(Math.max(0, parseFloat(e.target.value) || 0))}
                    className="h-8 text-xs font-mono"
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-8 px-2 text-[10px]"
                    onClick={() => setTrimStartVal(Math.round(currentTime * 10) / 10)}
                    title="Set to Current Playhead"
                  >
                    Playhead
                  </Button>
                </div>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">End Time (seconds)</Label>
                <div className="flex gap-1.5">
                  <Input
                    type="number"
                    step="0.1"
                    min={trimStartVal + 0.2}
                    max={duration}
                    value={trimEndVal}
                    onChange={(e) => setTrimEndVal(Math.min(duration, parseFloat(e.target.value) || duration))}
                    className="h-8 text-xs font-mono"
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-8 px-2 text-[10px]"
                    onClick={() => setTrimEndVal(Math.round(currentTime * 10) / 10)}
                    title="Set to Current Playhead"
                  >
                    Playhead
                  </Button>
                </div>
              </div>
            </div>

            {/* Slider visual representation */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-[11px] text-muted-foreground">
                <span>Start: {formatTime(trimStartVal)}</span>
                <span className="font-bold text-primary">
                  Resulting Duration: {formatTime(Math.max(0, trimEndVal - trimStartVal))}
                </span>
                <span>End: {formatTime(trimEndVal)}</span>
              </div>
              <input
                type="range"
                min="0"
                max={duration}
                step="0.1"
                value={trimStartVal}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  if (val < trimEndVal - 0.5) setTrimStartVal(val);
                }}
                className="w-full accent-primary h-1 bg-secondary rounded"
              />
            </div>

            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                className="flex-1 h-8 text-xs gap-1.5"
                onClick={() => {
                  handleScrub(trimStartVal);
                  if (videoRef.current) videoRef.current.play().catch(() => {});
                  setIsPlaying(true);
                }}
              >
                <Play className="h-3.5 w-3.5 text-primary" /> Preview Trimmed Section
              </Button>
            </div>
          </div>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" size="sm" onClick={() => setTrimModalOpen(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={handlePermanentRenderTrim}
              disabled={isProcessingTrim}
              className="text-xs"
            >
              {isProcessingTrim ? <RefreshCw className="h-3.5 w-3.5 animate-spin mr-1" /> : <Scissors className="h-3.5 w-3.5 mr-1" />}
              Render FFmpeg Trim
            </Button>
            <Button size="sm" onClick={handleApplyTrim} className="bg-primary text-primary-foreground">
              Apply Trim
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* CUSTOM TEXT MODAL (Feature #4) */}
      <Dialog open={textModalOpen} onOpenChange={setTextModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Type className="h-5 w-5 text-amber-500" />
              Custom Text Overlay
            </DialogTitle>
            <DialogDescription>
              Style custom typography and display text overlays directly on the canvas and timeline.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3.5 py-2">
            <div className="space-y-1.5">
              <Label className="text-xs font-semibold">Text Content</Label>
              <Input
                value={editingTextItem.text}
                onChange={(e) => setEditingTextItem((prev) => ({ ...prev, text: e.target.value }))}
                placeholder="Type headline or call-to-action text..."
                className="text-xs"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Font Family</Label>
                <Select
                  value={editingTextItem.fontFamily}
                  onValueChange={(v) => setEditingTextItem((prev) => ({ ...prev, fontFamily: v }))}
                >
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Impact">Impact (Viral Bold)</SelectItem>
                    <SelectItem value="Arial">Arial (Clean Sans)</SelectItem>
                    <SelectItem value="Georgia">Georgia (Cinematic Serif)</SelectItem>
                    <SelectItem value="Courier New">Courier (Monospace Tech)</SelectItem>
                    <SelectItem value="Trebuchet MS">Trebuchet MS (Modern)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Font Size ({editingTextItem.fontSize}px)</Label>
                <input
                  type="range"
                  min="24"
                  max="96"
                  value={editingTextItem.fontSize}
                  onChange={(e) =>
                    setEditingTextItem((prev) => ({ ...prev, fontSize: parseInt(e.target.value) }))
                  }
                  className="w-full accent-primary h-1 bg-secondary rounded mt-2"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Text Color</Label>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={editingTextItem.color}
                    onChange={(e) => setEditingTextItem((prev) => ({ ...prev, color: e.target.value }))}
                    className="h-8 w-12 rounded border border-border bg-transparent p-0 cursor-pointer"
                  />
                  <span className="text-xs font-mono">{editingTextItem.color}</span>
                </div>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Outline Color</Label>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={editingTextItem.outlineColor}
                    onChange={(e) => setEditingTextItem((prev) => ({ ...prev, outlineColor: e.target.value }))}
                    className="h-8 w-12 rounded border border-border bg-transparent p-0 cursor-pointer"
                  />
                  <span className="text-xs font-mono">{editingTextItem.outlineColor}</span>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Vertical Position</Label>
                <Select
                  value={editingTextItem.positionY as string}
                  onValueChange={(v: any) => setEditingTextItem((prev) => ({ ...prev, positionY: v }))}
                >
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="top">Top Header</SelectItem>
                    <SelectItem value="center">Center Attention</SelectItem>
                    <SelectItem value="bottom">Bottom Footer</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Alignment</Label>
                <Select
                  value={editingTextItem.alignment}
                  onValueChange={(v: any) => setEditingTextItem((prev) => ({ ...prev, alignment: v }))}
                >
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="center">Center</SelectItem>
                    <SelectItem value="left">Left</SelectItem>
                    <SelectItem value="right">Right</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Start Time (s)</Label>
                <Input
                  type="number"
                  step="0.1"
                  min="0"
                  value={editingTextItem.start}
                  onChange={(e) =>
                    setEditingTextItem((prev) => ({ ...prev, start: parseFloat(e.target.value) || 0 }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">End Time (s)</Label>
                <Input
                  type="number"
                  step="0.1"
                  min="0.5"
                  value={editingTextItem.end}
                  onChange={(e) =>
                    setEditingTextItem((prev) => ({ ...prev, end: parseFloat(e.target.value) || 5 }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setTextModalOpen(false)}>
              Cancel
            </Button>
            <Button size="sm" onClick={handleSaveCustomText} className="bg-primary text-primary-foreground">
              Save Text Overlay
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* EXPORT DIALOG */}
      <Dialog open={exportModalOpen} onOpenChange={setExportModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Download className="h-5 w-5 text-primary" />
              Export Video Composition
            </DialogTitle>
            <DialogDescription>
              Render high-definition MP4 via FFmpeg composition pipeline with audio mixing, filters, and subtitles.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-2">
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Resolution</Label>
                <Select value={exportResolution} onValueChange={(v: any) => setExportResolution(v)}>
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="720p">720p HD</SelectItem>
                    <SelectItem value="1080p">1080p Full HD</SelectItem>
                    <SelectItem value="4k">4K Ultra HD</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Framerate</Label>
                <Select value={String(exportFps)} onValueChange={(v) => setExportFps(parseInt(v))}>
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="24">24 FPS (Cinematic)</SelectItem>
                    <SelectItem value="30">30 FPS (Standard)</SelectItem>
                    <SelectItem value="60">60 FPS (Smooth)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Output Format</Label>
                <Select value={exportFormat} onValueChange={(v: any) => setExportFormat(v)}>
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mp4">MP4 (FFmpeg H.264)</SelectItem>
                    <SelectItem value="webm">WebM (Canvas Capture)</SelectItem>
                    <SelectItem value="mp3">MP3 (Audio Only)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs font-semibold">Encoding Quality</Label>
                <Select value={exportQuality} onValueChange={(v: any) => setExportQuality(v)}>
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="draft">Draft (Fast)</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="high">High (Recommended)</SelectItem>
                    <SelectItem value="ultra">Ultra Master</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Export Progress */}
            {isExporting && (
              <div className="space-y-2 pt-2">
                <div className="flex justify-between text-xs font-semibold text-foreground">
                  <span>Rendering Composition...</span>
                  <span>{exportProgress}%</span>
                </div>
                <Progress value={exportProgress} className="h-2" />
              </div>
            )}

            {/* Direct Download Link */}
            {exportDownloadUrl && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 space-y-2">
                <div className="flex items-center gap-2 text-xs font-bold text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" /> Export Complete & Verified!
                </div>
                <Button size="sm" className="w-full bg-emerald-600 hover:bg-emerald-700 text-white gap-1.5" asChild>
                  <a href={exportDownloadUrl} download>
                    <Download className="h-4 w-4" /> Download Finished Video
                  </a>
                </Button>
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setExportModalOpen(false)}>
              Close
            </Button>
            <Button size="sm" onClick={handleRunExport} disabled={isExporting}>
              {isExporting ? <RefreshCw className="h-4 w-4 animate-spin mr-1.5" /> : <Download className="h-4 w-4 mr-1.5" />}
              {isExporting ? "Rendering..." : "Start Export"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* AI VOICEOVER DIALOG with Live Audio Preview (Feature #6) */}
      <Dialog open={voiceoverModalOpen} onOpenChange={setVoiceoverModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Radio className="h-5 w-5 text-indigo-500" />
              Generate Neural AI Voiceover
            </DialogTitle>
            <DialogDescription>
              Synthesizes authentic human-like narration in real-time using Edge Neural TTS.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3.5 py-2">
            <div className="space-y-1.5">
              <Label className="text-xs font-semibold">Select Voice</Label>
              <Select value={selectedVoice} onValueChange={setSelectedVoice}>
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {availableVoices.length > 0 ? (
                    availableVoices.map((v) => (
                      <SelectItem key={v.id} value={v.id}>
                        {v.name}
                      </SelectItem>
                    ))
                  ) : (
                    <SelectItem value="en-US-ChristopherNeural">Christopher (US Male - Deep & Cinematic)</SelectItem>
                  )}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label className="text-xs font-semibold">Narration Script</Label>
              <textarea
                value={voiceoverText}
                onChange={(e) => setVoiceoverText(e.target.value)}
                placeholder="Type or paste the narration script to speak..."
                rows={4}
                className="w-full rounded-md border border-border bg-secondary/30 p-2.5 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            {/* Generated Audio Preview Player */}
            {voicePreviewAudioUrl && (
              <div className="rounded-lg border border-indigo-500/30 bg-indigo-500/10 p-3 space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-indigo-300">
                  <span>Audio Preview</span>
                  <Badge variant="outline" className="text-[10px] bg-indigo-500/20 text-indigo-300">
                    Ready
                  </Badge>
                </div>
                <audio src={voicePreviewAudioUrl} controls autoPlay className="w-full h-8" />
              </div>
            )}
          </div>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" size="sm" onClick={() => setVoiceoverModalOpen(false)}>
              Cancel
            </Button>
            {!voicePreviewAudioUrl ? (
              <Button size="sm" onClick={handleGenerateVoiceover} disabled={isGeneratingVoice || !voiceoverText.trim()}>
                {isGeneratingVoice ? <RefreshCw className="h-4 w-4 animate-spin mr-1.5" /> : <Mic className="h-4 w-4 mr-1.5" />}
                {isGeneratingVoice ? "Synthesizing..." : "Generate Audio"}
              </Button>
            ) : (
              <Button size="sm" onClick={handleInsertVoiceoverToTimeline} className="bg-primary text-primary-foreground">
                <Plus className="h-4 w-4 mr-1.5" />
                Insert into Timeline
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function VideoEditorPage() {
  return (
    <Suspense
      fallback={
        <div className="flex h-64 w-full items-center justify-center p-8 text-center text-sm text-muted-foreground">
          <RefreshCw className="mr-2 h-5 w-5 animate-spin text-primary" />
          Loading Video Editor...
        </div>
      }
    >
      <VideoEditorContent />
    </Suspense>
  );
}
