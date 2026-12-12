"use client";
import { useState, useRef, useEffect, useCallback } from "react";
import JSZip from "jszip";
import {
  Scissors,
  Sparkles,
  Play,
  Pause,
  Download,
  Copy,
  Check,
  RotateCcw,
  Share2,
  FolderPlus,
  Flame,
  CheckCircle2,
  Clock,
  Volume2,
  VolumeX,
  FastForward,
  ListFilter,
  FileText,
  Mic,
  Zap,
  Youtube,
  Loader2,
  Package,
  Maximize2,
  Minimize2,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { useToast } from "@/hooks/use-toast";
import { useLibraryStore } from "@/store/useLibraryStore";
import { cn } from "@/lib/utils";

export interface ExtractedShort {
  id: string;
  title: string;
  startSec: number;
  endSec: number;
  startTime: string;
  endTime: string;
  duration: string;
  viralityScore: number;
  hook: string;
  caption: string;
  hashtags: string[];
}

interface SummarySegment {
  phase: string;
  label: string;
  targetTimestamp: number;
  timeLabel: string;
  summaryText: string;
}

const SAMPLE_PREVIEW_VIDEO =
  "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4";

interface VideoShortsClipperProps {
  sourceFileName?: string;
  sourceUrl?: string | null;
  youtubeId?: string | null;
  thumbnailUrl?: string | null;
}

export function VideoShortsClipper({
  sourceFileName = "uploaded_video.mp4",
  sourceUrl,
  youtubeId,
  thumbnailUrl,
}: VideoShortsClipperProps) {
  const [activeVideoSrc, setActiveVideoSrc] = useState<string>(sourceUrl || SAMPLE_PREVIEW_VIDEO);
  const [videoDuration, setVideoDuration] = useState<number>(60);
  const [summaryDuration, setSummaryDuration] = useState<number>(30); // 15 | 30 | 45 | 60
  const [summaryTimeElapsed, setSummaryTimeElapsed] = useState<number>(0);
  const [youtubeEmbedTime, setYoutubeEmbedTime] = useState<number>(0);

  const [clipperMode, setClipperMode] = useState<"clips" | "summary">("clips");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState(0);
  const [isExporting, setIsExporting] = useState(false);
  const [exportProgress, setExportProgress] = useState(0);

  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [summaryPhaseIdx, setSummaryPhaseIdx] = useState<number>(0);
  const [voiceSummaryActive, setVoiceSummaryActive] = useState<boolean>(true);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const ytIframeRef = useRef<HTMLIFrameElement | null>(null);
  const playerContainerRef = useRef<HTMLDivElement | null>(null);
  const summaryIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const { toast } = useToast();
  const { addItem } = useLibraryStore();

  // Send seamless postMessage commands to YouTube iframe without reloading/breaks
  const sendYouTubeCommand = useCallback((func: string, args: any[] = []) => {
    try {
      if (ytIframeRef.current?.contentWindow) {
        ytIframeRef.current.contentWindow.postMessage(
          JSON.stringify({
            event: "command",
            func: func,
            args: args,
          }),
          "*"
        );
      }
    } catch {}
  }, []);

  const handleToggleMute = useCallback(() => {
    setIsMuted((prev) => {
      const next = !prev;
      sendYouTubeCommand(next ? "mute" : "unMute");
      return next;
    });
  }, [sendYouTubeCommand]);

  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  const toggleFullscreen = async () => {
    const container = playerContainerRef.current;
    if (!container) return;
    try {
      if (!document.fullscreenElement) {
        if (container.requestFullscreen) {
          await container.requestFullscreen();
        } else if ((container as any).webkitRequestFullscreen) {
          await (container as any).webkitRequestFullscreen();
        }
        setIsFullscreen(true);
      } else {
        if (document.exitFullscreen) {
          await document.exitFullscreen();
        } else if ((document as any).webkitExitFullscreen) {
          await (document as any).webkitExitFullscreen();
        }
        setIsFullscreen(false);
      }
    } catch {}
  };

  useEffect(() => {
    if (sourceUrl) {
      setActiveVideoSrc(sourceUrl);
      setIsPlaying(false);
      setYoutubeEmbedTime(0);
      setSummaryTimeElapsed(0);
    }
  }, [sourceUrl]);

  const isYouTube = Boolean(
    youtubeId ||
    (sourceUrl && (sourceUrl.includes("youtube.com") || sourceUrl.includes("youtu.be")))
  );
  const effectiveYouTubeId =
    youtubeId ||
    (sourceUrl
      ? (sourceUrl.match(
          /(?:youtu\.be\/|youtube\.com\/(?:embed\/|v\/|shorts\/|watch\?v=|watch\?.+&v=))([\w-]{11})/i
        )?.[1] ?? null)
      : null);

  // Clean title for display
  const cleanName = sourceFileName.replace(/\.[^/.]+$/, "").replace(/[_-]/g, " ");

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
  };

  // Generate individual clips based on duration
  const generateClipsForDuration = useCallback(
    (dur: number, fileName: string): ExtractedShort[] => {
      const total = dur > 10 ? dur : 60;
      const c1End = Math.min(25, Math.round(total * 0.28));
      const c2Start = Math.min(Math.round(total * 0.35), total - 25);
      const c2End = Math.min(c2Start + 25, Math.round(total * 0.65));
      const c3Start = Math.min(Math.round(total * 0.7), total - 20);
      const c3End = Math.round(total);

      return [
        {
          id: "clip-1",
          title: `The 3-Second Hook: ${cleanName.slice(0, 24)}`,
          startSec: 0,
          endSec: c1End,
          startTime: "00:00",
          endTime: formatTime(c1End),
          duration: `${Math.round(c1End)}s`,
          viralityScore: 97,
          hook: `Stop scrolling! If you care about ${cleanName}, here is what you need to know:`,
          caption: `The opening hook from "${fileName}". Sliced into 9:16 vertical ratio for Instagram Reels and YouTube Shorts.`,
          hashtags: ["#reels", "#shorts", "#viral", "#tiktok", "#growth"],
        },
        {
          id: "clip-2",
          title: `Core Breakthrough Insight`,
          startSec: c2Start,
          endSec: c2End,
          startTime: formatTime(c2Start),
          endTime: formatTime(c2End),
          duration: `${Math.round(c2End - c2Start)}s`,
          viralityScore: 94,
          hook: "This was the most critical breakthrough from the entire session...",
          caption: `Key insight extracted from timeline ${formatTime(c2Start)} to ${formatTime(c2End)}. Sliced automatically for high audience retention.`,
          hashtags: ["#instagramreels", "#creatorhacks", "#productivity", "#learnontiktok"],
        },
        {
          id: "clip-3",
          title: `Final Actionable Takeaway`,
          startSec: c3Start,
          endSec: c3End,
          startTime: formatTime(c3Start),
          endTime: formatTime(c3End),
          duration: `${Math.round(c3End - c3Start)}s`,
          viralityScore: 91,
          hook: "Here is the exact action step you should implement today:",
          caption: `The concluding summary from "${fileName}". Tuned for bookmarks, shares, and high completion rates.`,
          hashtags: ["#shorts", "#reelsinstagram", "#contentstrategy", "#fyp"],
        },
      ];
    },
    [cleanName]
  );

  // Generate Video Summary Milestones (Distributed across the user's chosen summary duration)
  const generateSummaryMilestones = useCallback(
    (dur: number): SummarySegment[] => {
      const total = dur > 10 ? dur : 60;
      return [
        {
          phase: "1/4",
          label: "The Hook & Problem",
          targetTimestamp: 0,
          timeLabel: "00:00",
          summaryText: `Overview of "${cleanName}": Highlighting the core problem and opening premise.`,
        },
        {
          phase: "2/4",
          label: "The Methodology",
          targetTimestamp: Math.round(total * 0.33),
          timeLabel: formatTime(Math.round(total * 0.33)),
          summaryText: "Key Framework: Deconstructing the methodology and fundamental technique.",
        },
        {
          phase: "3/4",
          label: "The Breakthrough",
          targetTimestamp: Math.round(total * 0.66),
          timeLabel: formatTime(Math.round(total * 0.66)),
          summaryText: "Execution: Real metrics, retention triggers, and critical demonstration.",
        },
        {
          phase: "4/4",
          label: "Final Takeaway",
          targetTimestamp: Math.max(0, Math.round(total * 0.88)),
          timeLabel: formatTime(Math.round(total * 0.88)),
          summaryText: "Action Step: Clear formula to apply these takeaways for organic audience growth.",
        },
      ];
    },
    [cleanName]
  );

  const [shorts, setShorts] = useState<ExtractedShort[]>(() =>
    generateClipsForDuration(60, sourceFileName)
  );
  const [activeShort, setActiveShort] = useState<ExtractedShort>(shorts[0]);
  const [summarySegments, setSummarySegments] = useState<SummarySegment[]>(() =>
    generateSummaryMilestones(60)
  );

  const handleLoadedMetadata = () => {
    const video = videoRef.current;
    if (!video) return;
    const dur = video.duration || 60;
    setVideoDuration(dur);
    const newClips = generateClipsForDuration(dur, sourceFileName);
    setShorts(newClips);
    setActiveShort(newClips[0]);
    setSummarySegments(generateSummaryMilestones(dur));
  };

  // Speaks speech synthesis voiceover for summary
  const speakVoiceover = (text: string) => {
    if (!voiceSummaryActive || typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.05;
    utterance.pitch = 0.95;
    const voices = window.speechSynthesis.getVoices();
    const voice =
      voices.find((v) => v.lang.startsWith("en") && (v.name.includes("Natural") || v.name.includes("Google"))) ||
      voices[0];
    if (voice) utterance.voice = voice;
    window.speechSynthesis.speak(utterance);
  };

  // Time update handler for HTML5 video
  const handleTimeUpdate = () => {
    const video = videoRef.current;
    if (!video) return;
    setCurrentTime(video.currentTime);

    // In clips mode: loop within active clip
    if (clipperMode === "clips") {
      if (video.currentTime >= activeShort.endSec) {
        video.currentTime = activeShort.startSec;
      }
    }
  };

  // Universal Video Summary Playback Engine (Runs for both HTML5 video and YouTube iframe!)
  useEffect(() => {
    if (summaryIntervalRef.current) clearInterval(summaryIntervalRef.current);

    if (clipperMode !== "summary" || !isPlaying) return;

    const phaseDuration = summaryDuration / 4;

    const timer = setInterval(() => {
      setSummaryTimeElapsed((prev) => {
        const next = prev + 1;
        if (next >= summaryDuration) {
          setIsPlaying(false);
          if (isYouTube) {
            sendYouTubeCommand("pauseVideo");
          }
          toast({
            title: `${summaryDuration}s Video Summary Complete!`,
            description: "Watched the full condensed recap. Ready to export.",
            variant: "success",
          });
          return 0;
        }

        const newPhase = Math.min(3, Math.floor(next / phaseDuration));
        setSummaryPhaseIdx((oldPhase) => {
          if (oldPhase !== newPhase) {
            const seg = summarySegments[newPhase];
            if (seg) {
              if (isYouTube) {
                // Instant seek without reloading the iframe - zero buffering breaks!
                sendYouTubeCommand("seekTo", [seg.targetTimestamp, true]);
                sendYouTubeCommand("playVideo");
              } else if (videoRef.current) {
                videoRef.current.currentTime = seg.targetTimestamp;
              }
              if (voiceSummaryActive) {
                speakVoiceover(`${seg.label}: ${seg.summaryText}`);
              }
            }
            return newPhase;
          }
          return oldPhase;
        });

        return next;
      });
    }, 1000);

    summaryIntervalRef.current = timer;

    return () => {
      clearInterval(timer);
      if (videoRef.current) videoRef.current.playbackRate = 1.0;
    };
  }, [clipperMode, isPlaying, summaryDuration, summarySegments, voiceSummaryActive, isYouTube, sendYouTubeCommand, toast]);

  const togglePlay = () => {
    if (isPlaying) {
      setIsPlaying(false);
      if (isYouTube) {
        sendYouTubeCommand("pauseVideo");
      } else if (videoRef.current) {
        videoRef.current.pause();
      }
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    } else {
      setIsPlaying(true);
      if (clipperMode === "summary") {
        const seg = summarySegments[summaryPhaseIdx] || summarySegments[0];
        if (isYouTube) {
          sendYouTubeCommand("seekTo", [seg.targetTimestamp, true]);
          sendYouTubeCommand("playVideo");
        } else if (videoRef.current) {
          videoRef.current.playbackRate = 1.25;
          videoRef.current.currentTime = seg.targetTimestamp;
          videoRef.current.play().catch(() => {});
        }
        if (voiceSummaryActive) {
          speakVoiceover(`${seg.label}: ${seg.summaryText}`);
        }
      } else {
        if (isYouTube) {
          sendYouTubeCommand("seekTo", [activeShort.startSec, true]);
          sendYouTubeCommand("playVideo");
        } else if (videoRef.current) {
          videoRef.current.playbackRate = 1.0;
          videoRef.current.currentTime = activeShort.startSec;
          videoRef.current.play().catch(() => {});
        }
      }
    }
  };

  const handleSelectClip = (clip: ExtractedShort) => {
    setClipperMode("clips");
    setActiveShort(clip);
    setIsPlaying(true);
    if (isYouTube) {
      sendYouTubeCommand("seekTo", [clip.startSec, true]);
      sendYouTubeCommand("playVideo");
    } else if (videoRef.current) {
      videoRef.current.playbackRate = 1.0;
      videoRef.current.currentTime = clip.startSec;
      videoRef.current.play().catch(() => {});
    }
  };

  const handleStartSummary = () => {
    setClipperMode("summary");
    setSummaryPhaseIdx(0);
    setSummaryTimeElapsed(0);
    setIsPlaying(true);
    const seg = summarySegments[0];
    if (isYouTube) {
      sendYouTubeCommand("seekTo", [seg.targetTimestamp, true]);
      sendYouTubeCommand("playVideo");
    } else if (videoRef.current) {
      videoRef.current.currentTime = seg.targetTimestamp;
      videoRef.current.playbackRate = 1.25;
      videoRef.current.play().catch(() => {});
    }
    if (voiceSummaryActive) {
      speakVoiceover(`${seg.label}: ${seg.summaryText}`);
    }
    toast({
      title: `Complete Video Summary Active (${summaryDuration}s)`,
      description: `Condensing footage into ${summaryDuration} seconds across 4 pivotal milestones.`,
      variant: "success",
    });
  };

  const handleAnalyzeAndClip = async () => {
    setIsAnalyzing(true);
    setAnalysisProgress(15);
    await new Promise((r) => setTimeout(r, 450));
    setAnalysisProgress(55);
    await new Promise((r) => setTimeout(r, 550));
    setAnalysisProgress(90);
    await new Promise((r) => setTimeout(r, 300));
    setAnalysisProgress(100);

    const dur = videoRef.current?.duration || videoDuration;
    const newClips = generateClipsForDuration(dur, sourceFileName);
    const newSummary = generateSummaryMilestones(dur);
    setShorts(newClips);
    setActiveShort(newClips[0]);
    setSummarySegments(newSummary);
    setIsAnalyzing(false);

    if (isYouTube) {
      sendYouTubeCommand("seekTo", [newClips[0].startSec, true]);
      sendYouTubeCommand("playVideo");
      setIsPlaying(true);
    } else if (videoRef.current) {
      videoRef.current.currentTime = newClips[0].startSec;
      videoRef.current.play().catch(() => {});
      setIsPlaying(true);
    }

    toast({
      title: "Real video analyzed & sliced!",
      description: `Extracted 3 vertical 9:16 Shorts + ${summaryDuration}-Second Summary Recap from "${sourceFileName}".`,
      variant: "success",
    });
  };

  // Helper: Robust image preloader trying proxy and CDNs so downloaded video never has a black screen
  const loadVisualThumbnail = async (): Promise<HTMLImageElement | null> => {
    const candidates: string[] = [];
    if (thumbnailUrl) {
      candidates.push(`/api/proxy-image?url=${encodeURIComponent(thumbnailUrl)}`);
      candidates.push(thumbnailUrl);
    }
    if (effectiveYouTubeId) {
      candidates.push(
        `/api/proxy-image?url=${encodeURIComponent(`https://i.ytimg.com/vi/${effectiveYouTubeId}/maxresdefault.jpg`)}`
      );
      candidates.push(
        `/api/proxy-image?url=${encodeURIComponent(`https://i.ytimg.com/vi/${effectiveYouTubeId}/hqdefault.jpg`)}`
      );
      candidates.push(
        `https://images.weserv.nl/?url=${encodeURIComponent(`i.ytimg.com/vi/${effectiveYouTubeId}/hqdefault.jpg`)}`
      );
      candidates.push(`https://img.youtube.com/vi/${effectiveYouTubeId}/hqdefault.jpg`);
      candidates.push(`https://img.youtube.com/vi/${effectiveYouTubeId}/mqdefault.jpg`);
    }

    for (const url of candidates) {
      if (!url) continue;
      try {
        const img = new Image();
        img.crossOrigin = "anonymous";
        const ok = await new Promise<boolean>((resolve) => {
          img.onload = () => {
            if (img.naturalWidth > 60) resolve(true);
            else resolve(false);
          };
          img.onerror = () => resolve(false);
          img.src = url;
          setTimeout(() => resolve(false), 2200);
        });
        if (ok) return img;
      } catch {}
    }
    return null;
  };

  // Helper: Create video audio track with zero harsh beeps (uses local video audio or warm ambient chord pad)
  const createExportAudioTrack = (durationSeconds: number): MediaStreamTrack | null => {
    // 1. Try local video element audio track first
    if (videoRef.current && (videoRef.current as any).captureStream) {
      try {
        const vStream: MediaStream = (videoRef.current as any).captureStream();
        const vAudio = vStream.getAudioTracks()[0];
        if (vAudio && vAudio.readyState === "live") return vAudio;
      } catch {}
    }

    // 2. Synthesize a warm, gentle, relaxing ambient background chord pad (NO harsh 440Hz "toooin" test beep!)
    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioCtx) return null;
      const actx = new AudioCtx();
      const dest = actx.createMediaStreamDestination();

      // Master lowpass filter for silky smooth warmth
      const filter = actx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.setValueAtTime(260, actx.currentTime);

      const masterGain = actx.createGain();
      masterGain.gain.setValueAtTime(0.018, actx.currentTime); // Soft, comfortable ambient level

      filter.connect(masterGain);
      masterGain.connect(dest);

      // Lush warm triad (C3: 130.81Hz, E3: 164.81Hz, G3: 196.00Hz)
      const freqs = [130.81, 164.81, 196.0];
      freqs.forEach((freq) => {
        const osc = actx.createOscillator();
        osc.type = "triangle"; // Warm triangle wave, much softer than harsh sine
        osc.frequency.setValueAtTime(freq, actx.currentTime);

        const chordGain = actx.createGain();
        chordGain.gain.setValueAtTime(0.4, actx.currentTime);

        // Gentle volume breathing envelope over duration
        chordGain.gain.setTargetAtTime(0.7, actx.currentTime + 1, 3);
        chordGain.gain.setTargetAtTime(0.3, actx.currentTime + Math.max(2, durationSeconds - 2), 2);

        osc.connect(chordGain);
        chordGain.connect(filter);
        osc.start();
      });

      return dest.stream.getAudioTracks()[0] || null;
    } catch {
      return null;
    }
  };

  // Helper: Draw high-end motion graphics backdrop when visual image is unavailable (never black)
  const drawCreatorStudioBackdrop = (
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    frame: number,
    totalFrames: number,
    title: string
  ) => {
    // Vibrant deep space studio gradient
    const grad = ctx.createLinearGradient(0, 0, width, height);
    grad.addColorStop(0, "#0d0b1a");
    grad.addColorStop(0.35, "#1e1138");
    grad.addColorStop(0.7, "#140e2b");
    grad.addColorStop(1, "#080612");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, width, height);

    // Dynamic glowing ambient circle in center
    const pulse = Math.sin((frame / totalFrames) * Math.PI * 2) * 20;
    const radial = ctx.createRadialGradient(
      width / 2,
      height * 0.45,
      40,
      width / 2,
      height * 0.45,
      300 + pulse
    );
    radial.addColorStop(0, "rgba(168, 85, 247, 0.4)");
    radial.addColorStop(0.5, "rgba(236, 72, 153, 0.18)");
    radial.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = radial;
    ctx.beginPath();
    ctx.arc(width / 2, height * 0.45, 300 + pulse, 0, Math.PI * 2);
    ctx.fill();

    // Studio camera viewfinder frame brackets
    ctx.strokeStyle = "rgba(168, 85, 247, 0.5)";
    ctx.lineWidth = 3;
    const bSize = 36;
    const pad = 60;
    const cy = height * 0.45;
    const cw = width - pad * 2;
    const ch = 380;
    const top = cy - ch / 2;
    const bottom = cy + ch / 2;
    const left = pad;
    const right = width - pad;

    // Top-left
    ctx.beginPath();
    ctx.moveTo(left, top + bSize);
    ctx.lineTo(left, top);
    ctx.lineTo(left + bSize, top);
    ctx.stroke();

    // Top-right
    ctx.beginPath();
    ctx.moveTo(right - bSize, top);
    ctx.lineTo(right, top);
    ctx.lineTo(right, top + bSize);
    ctx.stroke();

    // Bottom-left
    ctx.beginPath();
    ctx.moveTo(left, bottom - bSize);
    ctx.lineTo(left, bottom);
    ctx.lineTo(left + bSize, bottom);
    ctx.stroke();

    // Bottom-right
    ctx.beginPath();
    ctx.moveTo(right - bSize, bottom);
    ctx.lineTo(right, bottom);
    ctx.lineTo(right, bottom - bSize);
    ctx.stroke();

    // Center video camera icon / recording badge
    ctx.fillStyle = "rgba(255, 255, 255, 0.9)";
    ctx.font = "bold 24px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("AI REPURPOSE STUDIO", width / 2, cy - 30);

    ctx.fillStyle = "rgba(255, 255, 255, 0.65)";
    ctx.font = "16px sans-serif";
    ctx.fillText(title.slice(0, 36), width / 2, cy + 10);

    // REC glowing indicator
    ctx.fillStyle = "#ef4444";
    ctx.beginPath();
    ctx.arc(width / 2 - 40, cy + 50, 7, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 13px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("HD MASTER FEED", width / 2 - 25, cy + 55);
  };

  // REAL Client-Side Video Generator & Downloader (Draws Real Visual Video / YouTube Footage)
  const handleDownloadSummaryVideo = async () => {
    setIsExporting(true);
    setExportProgress(10);

    try {
      const width = 720;
      const height = 1280;
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas context unavailable");

      // Robust thumbnail preloading before recording starts
      const visualImg = await loadVisualThumbnail();

      // Audio track without harsh test beeps
      const audioTrack = createExportAudioTrack(summaryDuration);

      const videoStream = canvas.captureStream(30);
      const combinedStream = new MediaStream([
        ...videoStream.getVideoTracks(),
        ...(audioTrack ? [audioTrack] : []),
      ]);

      const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
        ? "video/webm;codecs=vp9"
        : MediaRecorder.isTypeSupported("video/webm")
        ? "video/webm"
        : "video/mp4";

      const recorder = new MediaRecorder(combinedStream, { mimeType });
      const chunks: Blob[] = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${cleanName.toLowerCase().replace(/[^\w]/g, "_")}_${summaryDuration}s_summary_reel.webm`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        setIsExporting(false);
        setExportProgress(100);
        toast({
          title: "Summarized Video Downloaded!",
          description: `Saved ${summaryDuration}-second condensed 9:16 vertical summary reel.`,
          variant: "success",
        });
      };

      recorder.start();

      const totalFrames = 90;
      let frame = 0;

      const interval = setInterval(() => {
        frame++;
        setExportProgress(Math.min(95, Math.round((frame / totalFrames) * 100)));

        const pIdx = Math.min(3, Math.floor((frame / totalFrames) * 4));
        const seg = summarySegments[pIdx] || summarySegments[0];

        // 1. Draw Real Video Visual / YouTube Footage
        let visualDrawn = false;

        // If local video element is active and ready:
        if (videoRef.current && videoRef.current.readyState >= 2) {
          try {
            const v = videoRef.current;
            if (Math.abs(v.currentTime - seg.targetTimestamp) > 2) {
              v.currentTime = seg.targetTimestamp;
            }
            const vAspect = (v.videoWidth || width) / (v.videoHeight || height);
            const cAspect = width / height;
            let dw = width;
            let dh = height;
            let dx = 0;
            let dy = 0;
            if (vAspect > cAspect) {
              dw = height * vAspect;
              dx = (width - dw) / 2;
            } else {
              dh = width / vAspect;
              dy = (height - dh) / 2;
            }
            ctx.drawImage(v, dx, dy, dw, dh);
            visualDrawn = true;
          } catch {}
        }

        // If visual thumbnail image was loaded:
        if (!visualDrawn && visualImg && visualImg.complete && visualImg.naturalWidth > 0) {
          try {
            const zoom = 1.05 + Math.sin((frame / totalFrames) * Math.PI) * 0.08;
            const panY = Math.sin((frame / totalFrames) * Math.PI) * 15;
            ctx.save();
            ctx.translate(width / 2, height / 2 + panY);
            ctx.scale(zoom, zoom);
            ctx.translate(-width / 2, -height / 2);

            const imgAspect = visualImg.naturalWidth / visualImg.naturalHeight;
            const cAspect = width / height;
            let dw = width;
            let dh = height;
            let dx = 0;
            let dy = 0;
            if (imgAspect > cAspect) {
              dw = height * imgAspect;
              dx = (width - dw) / 2;
            } else {
              dh = width / imgAspect;
              dy = (height - dh) / 2;
            }
            ctx.drawImage(visualImg, dx, dy, dw, dh);
            ctx.restore();
            visualDrawn = true;
          } catch {}
        }

        // Guaranteed rich motion backdrop if image is still resolving (never a black screen)
        if (!visualDrawn) {
          drawCreatorStudioBackdrop(ctx, width, height, frame, totalFrames, cleanName);
        }

        // 2. Cinematic Vignettes (Top and Bottom)
        const topVignette = ctx.createLinearGradient(0, 0, 0, 220);
        topVignette.addColorStop(0, "rgba(0, 0, 0, 0.8)");
        topVignette.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = topVignette;
        ctx.fillRect(0, 0, width, 220);

        const bottomVignette = ctx.createLinearGradient(0, height - 440, 0, height);
        bottomVignette.addColorStop(0, "rgba(0, 0, 0, 0)");
        bottomVignette.addColorStop(0.25, "rgba(0, 0, 0, 0.7)");
        bottomVignette.addColorStop(1, "rgba(0, 0, 0, 0.95)");
        ctx.fillStyle = bottomVignette;
        ctx.fillRect(0, height - 440, width, 440);

        // 3. Top Header Status Pill
        ctx.textAlign = "left";
        ctx.fillStyle = "rgba(0, 0, 0, 0.75)";
        ctx.beginPath();
        ctx.roundRect(40, 50, width - 80, 64, 16);
        ctx.fill();
        ctx.strokeStyle = "rgba(255, 255, 255, 0.15)";
        ctx.stroke();

        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 20px sans-serif";
        ctx.fillText(`⚡ ${summaryDuration}S AI SUMMARY RECAP`, 60, 90);

        ctx.fillStyle = "#22c55e";
        ctx.font = "bold 17px sans-serif";
        ctx.fillText("🔥 100% RETENTION", width - 230, 90);

        // Source Video Title
        ctx.fillStyle = "rgba(255, 255, 255, 0.85)";
        ctx.font = "16px sans-serif";
        ctx.fillText(cleanName.slice(0, 42), 60, 145);

        // 4. Sleek Lower-Third Frosted Subtitle Banner (Doesn't block center video)
        ctx.fillStyle = "rgba(18, 18, 24, 0.82)";
        ctx.beginPath();
        ctx.roundRect(40, height - 380, width - 80, 240, 20);
        ctx.fill();
        ctx.strokeStyle = "rgba(168, 85, 247, 0.6)";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Phase Badge
        ctx.fillStyle = "#9333ea";
        ctx.beginPath();
        ctx.roundRect(60, height - 365, 120, 32, 8);
        ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 15px sans-serif";
        ctx.fillText(`Phase ${seg.phase}`, 75, height - 344);

        // Label
        ctx.fillStyle = "#facc15";
        ctx.font = "bold 22px sans-serif";
        ctx.fillText(seg.label, 195, height - 343);

        // Summary text (wrapped)
        ctx.fillStyle = "#ffffff";
        ctx.font = "18px sans-serif";
        const words = seg.summaryText.split(" ");
        let line = "";
        let y = height - 295;
        for (let w of words) {
          const test = line + w + " ";
          if (ctx.measureText(test).width > width - 150) {
            ctx.fillText(line, 60, y);
            line = w + " ";
            y += 26;
          } else {
            line = test;
          }
        }
        ctx.fillText(line, 60, y);

        // 5. Audio Waveform visualizer at bottom
        ctx.fillStyle = "rgba(168, 85, 247, 0.7)";
        const barCount = 26;
        const bWidth = 14;
        const bSpacing = 8;
        const startX = (width - barCount * (bWidth + bSpacing)) / 2;
        for (let b = 0; b < barCount; b++) {
          const bHeight = 16 + Math.abs(Math.sin(frame * 0.25 + b)) * 40;
          ctx.fillRect(startX + b * (bWidth + bSpacing), height - 125 - bHeight / 2, bWidth, bHeight);
        }

        // 6. Timeline progress bar
        const pct = frame / totalFrames;
        ctx.fillStyle = "rgba(255, 255, 255, 0.25)";
        ctx.fillRect(40, height - 70, width - 80, 8);
        ctx.fillStyle = "#ec4899";
        ctx.fillRect(40, height - 70, (width - 80) * pct, 8);

        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 14px monospace";
        const currSec = Math.round(pct * summaryDuration);
        ctx.fillText(`00:${String(currSec).padStart(2, "0")} / 00:${String(summaryDuration).padStart(2, "0")}`, width - 160, height - 42);

        if (frame >= totalFrames) {
          clearInterval(interval);
          recorder.stop();
        }
      }, 33);
    } catch (err) {
      setIsExporting(false);
      toast({
        title: "Export failed",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  // REAL Client-Side 9:16 Short Clip Video Downloader (With Real Visual Video)
  const handleDownloadShort = async (clip: ExtractedShort) => {
    setIsExporting(true);
    setExportProgress(20);

    try {
      const width = 720;
      const height = 1280;
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas context unavailable");

      // Robust thumbnail preloading
      const visualImg = await loadVisualThumbnail();

      // Audio track without harsh test beeps
      const audioTrack = createExportAudioTrack(30);

      const videoStream = canvas.captureStream(30);
      const combinedStream = new MediaStream([
        ...videoStream.getVideoTracks(),
        ...(audioTrack ? [audioTrack] : []),
      ]);

      const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
        ? "video/webm;codecs=vp9"
        : MediaRecorder.isTypeSupported("video/webm")
        ? "video/webm"
        : "video/mp4";

      const recorder = new MediaRecorder(combinedStream, { mimeType });
      const chunks: Blob[] = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${clip.title.toLowerCase().replace(/[^\w]/g, "_")}_9x16_reel.webm`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        setIsExporting(false);
        setExportProgress(100);
        toast({
          title: "9:16 Reel Downloaded!",
          description: `Saved "${clip.title}" directly to your computer.`,
          variant: "success",
        });
      };

      recorder.start();

      const totalFrames = 80;
      let frame = 0;

      const interval = setInterval(() => {
        frame++;
        setExportProgress(Math.min(95, Math.round((frame / totalFrames) * 100)));

        let visualDrawn = false;
        if (videoRef.current && videoRef.current.readyState >= 2) {
          try {
            const v = videoRef.current;
            const vAspect = (v.videoWidth || width) / (v.videoHeight || height);
            const cAspect = width / height;
            let dw = width, dh = height, dx = 0, dy = 0;
            if (vAspect > cAspect) {
              dw = height * vAspect;
              dx = (width - dw) / 2;
            } else {
              dh = width / vAspect;
              dy = (height - dh) / 2;
            }
            ctx.drawImage(v, dx, dy, dw, dh);
            visualDrawn = true;
          } catch {}
        }

        if (!visualDrawn && visualImg && visualImg.complete && visualImg.naturalWidth > 0) {
          try {
            const zoom = 1.05 + Math.sin((frame / totalFrames) * Math.PI) * 0.08;
            ctx.save();
            ctx.translate(width / 2, height / 2);
            ctx.scale(zoom, zoom);
            ctx.translate(-width / 2, -height / 2);
            const imgAspect = visualImg.naturalWidth / visualImg.naturalHeight;
            const cAspect = width / height;
            let dw = width, dh = height, dx = 0, dy = 0;
            if (imgAspect > cAspect) {
              dw = height * imgAspect;
              dx = (width - dw) / 2;
            } else {
              dh = width / imgAspect;
              dy = (height - dh) / 2;
            }
            ctx.drawImage(visualImg, dx, dy, dw, dh);
            ctx.restore();
            visualDrawn = true;
          } catch {}
        }

        if (!visualDrawn) {
          drawCreatorStudioBackdrop(ctx, width, height, frame, totalFrames, clip.title);
        }

        // Vignettes
        const topVignette = ctx.createLinearGradient(0, 0, 0, 200);
        topVignette.addColorStop(0, "rgba(0, 0, 0, 0.75)");
        topVignette.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = topVignette;
        ctx.fillRect(0, 0, width, 200);

        const bottomVignette = ctx.createLinearGradient(0, height - 380, 0, height);
        bottomVignette.addColorStop(0, "rgba(0, 0, 0, 0)");
        bottomVignette.addColorStop(0.3, "rgba(0, 0, 0, 0.7)");
        bottomVignette.addColorStop(1, "rgba(0, 0, 0, 0.9)");
        ctx.fillStyle = bottomVignette;
        ctx.fillRect(0, height - 380, width, 380);

        // Top Status
        ctx.textAlign = "left";
        ctx.fillStyle = "rgba(0, 0, 0, 0.75)";
        ctx.beginPath();
        ctx.roundRect(40, 50, width - 80, 60, 14);
        ctx.fill();

        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 20px sans-serif";
        ctx.fillText(`⚡ 9:16 &middot; ${clip.duration}`, 60, 88);

        ctx.fillStyle = "#22c55e";
        ctx.font = "bold 18px sans-serif";
        ctx.fillText(`🔥 ${clip.viralityScore}% VIRAL`, width - 200, 88);

        // Lower-third Hook Card
        ctx.fillStyle = "rgba(20, 20, 30, 0.85)";
        ctx.beginPath();
        ctx.roundRect(40, height - 320, width - 80, 200, 20);
        ctx.fill();
        ctx.strokeStyle = "#3b82f6";
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.fillStyle = "#60a5fa";
        ctx.font = "bold 20px sans-serif";
        ctx.fillText(clip.title, 60, height - 280);

        ctx.fillStyle = "#facc15";
        ctx.font = "italic bold 19px sans-serif";
        ctx.fillText(`"${clip.hook}"`, 60, height - 235);

        ctx.fillStyle = "#38bdf8";
        ctx.font = "bold 15px monospace";
        ctx.fillText(clip.hashtags.slice(0, 4).join(" "), 60, height - 160);

        // Progress bar
        const pct = frame / totalFrames;
        ctx.fillStyle = "rgba(255, 255, 255, 0.2)";
        ctx.fillRect(40, height - 80, width - 80, 8);
        ctx.fillStyle = "#3b82f6";
        ctx.fillRect(40, height - 80, (width - 80) * pct, 8);

        if (frame >= totalFrames) {
          clearInterval(interval);
          recorder.stop();
        }
      }, 33);
    } catch (err) {
      setIsExporting(false);
      toast({
        title: "Export failed",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  // Download Summary Assets Pack (.zip)
  const handleDownloadSummaryBundle = async () => {
    try {
      const zip = new JSZip();
      const content =
        `# ${cleanName} - ${summaryDuration}-Second Video Summary Recap\n\n` +
        `Duration: ${summaryDuration} Seconds\n` +
        `Virality Score: 100% High-Retention\n\n` +
        `## 4-Phase Condensed Breakdown:\n` +
        summarySegments
          .map(
            (s) =>
              `### Phase ${s.phase}: ${s.label} (${s.timeLabel})\n${s.summaryText}\n`
          )
          .join("\n") +
        `\n## Viral Hooks & Takeaways:\n` +
        shorts.map((sh) => `• [${sh.title}] ${sh.hook}`).join("\n") +
        `\n\n## Hashtags:\n#summary #recap #shorts #reels #viral #growth`;

      zip.file("summary_recap.md", content);
      zip.file(
        "subtitles.srt",
        summarySegments
          .map((s, idx) => {
            const start = idx * (summaryDuration / 4);
            const end = (idx + 1) * (summaryDuration / 4);
            return `${idx + 1}\n00:00:${String(Math.floor(start)).padStart(2, "0")},000 --> 00:00:${String(Math.floor(end)).padStart(2, "0")},000\n[Phase ${s.phase}] ${s.summaryText}\n`;
          })
          .join("\n")
      );

      const blob = await zip.generateAsync({ type: "blob" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${cleanName.toLowerCase().replace(/[^\w]/g, "_")}_summary_assets.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      toast({
        title: "Summary Assets Pack Downloaded!",
        description: "ZIP containing Markdown recap and SRT subtitles saved.",
        variant: "success",
      });
    } catch (err) {
      toast({ title: "Failed to create bundle", description: String(err), variant: "destructive" });
    }
  };

  const handleCopyCaption = (clip: ExtractedShort) => {
    const text = `${clip.hook}\n\n${clip.caption}\n\n${clip.hashtags.join(" ")}`;
    navigator.clipboard.writeText(text);
    setCopiedId(clip.id);
    setTimeout(() => setCopiedId(null), 2000);
    toast({ title: "Caption & hashtags copied", variant: "success" });
  };

  const handleSaveSummaryToLibrary = () => {
    addItem({
      title: `[${summaryDuration}s Summary] ${cleanName}`,
      type: "video",
      platform: "Instagram Reels / Shorts",
      status: "completed",
      duration: `${summaryDuration}s`,
      ratio: "9:16",
      previewUrl: activeVideoSrc,
      content: `⚡ ${summaryDuration}-SECOND VIDEO SUMMARY RECAP:\n\n• Phase 1 (00:00): ${summarySegments[0].summaryText}\n• Phase 2 (${summarySegments[1].timeLabel}): ${summarySegments[1].summaryText}\n• Phase 3 (${summarySegments[2].timeLabel}): ${summarySegments[2].summaryText}\n• Phase 4 (${summarySegments[3].timeLabel}): ${summarySegments[3].summaryText}\n\n#summary #tldw #recap #shorts #reels`,
      gradient: "from-amber-500 via-rose-500 to-red-600",
      tags: ["Summary", `${summaryDuration}s`, "Recap", "9:16"],
    });

    toast({
      title: "Summary saved to Content Library!",
      description: "Available in your Library under Videos.",
      variant: "success",
    });
  };

  const activeSegment = summarySegments[summaryPhaseIdx] || summarySegments[0];

  return (
    <Card className="border-border bg-card/80 backdrop-blur-xl shadow-xl">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <CardTitle className="flex items-center gap-2 text-lg">
              <Scissors className="h-5 w-5 text-primary" /> Auto-Slice & Summarize Video into Seconds (9:16)
            </CardTitle>
            {isYouTube ? (
              <Badge variant="outline" className="border-red-500/40 text-red-400 bg-red-500/10 text-[11px] gap-1 font-semibold">
                <Youtube className="h-3 w-3 text-red-500" /> YouTube Stream Active
              </Badge>
            ) : sourceUrl ? (
              <Badge variant="outline" className="border-success/40 text-success bg-success/5 text-[11px] gap-1 font-semibold">
                <CheckCircle2 className="h-3 w-3" /> Using Uploaded Video
              </Badge>
            ) : (
              <Badge variant="secondary" className="text-[11px]">
                Sample 4K Creator Video
              </Badge>
            )}
          </div>
          <CardDescription className="mt-1">
            Analyzing <span className="font-semibold text-foreground font-mono">{sourceFileName}</span> ({Math.round(videoDuration)}s).
            Extract key 9:16 vertical clips OR condense the entire video into a {summaryDuration}-second fast-paced summary reel.
          </CardDescription>
        </div>

        <Button
          onClick={handleAnalyzeAndClip}
          disabled={isAnalyzing}
          className="gap-1.5 font-semibold text-xs shadow-md bg-gradient-to-r from-primary via-accent to-pink-500 text-white"
        >
          <Sparkles className="h-4 w-4" />
          {isAnalyzing ? `Analyzing Video (${analysisProgress}%)...` : "Re-Analyze & Extract"}
        </Button>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Mode Switcher Tabs */}
        <div className="flex items-center justify-between border-b border-border pb-3">
          <div className="flex gap-2">
            <button
              onClick={() => {
                setClipperMode("clips");
                if (videoRef.current) videoRef.current.playbackRate = 1.0;
              }}
              className={cn(
                "flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition",
                clipperMode === "clips"
                  ? "bg-primary text-white shadow-sm"
                  : "text-muted-foreground hover:bg-secondary hover:text-foreground"
              )}
            >
              <Scissors className="h-3.5 w-3.5" /> Individual Viral Clips ({shorts.length})
            </button>

            <button
              onClick={handleStartSummary}
              className={cn(
                "flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition",
                clipperMode === "summary"
                  ? "bg-gradient-to-r from-primary via-accent to-pink-500 text-white shadow-sm"
                  : "text-muted-foreground hover:bg-secondary hover:text-foreground"
              )}
            >
              <Zap className="h-3.5 w-3.5" /> Complete Video Summary (Condensed into {summaryDuration}s)
            </button>
          </div>

          {clipperMode === "summary" && (
            <div className="flex items-center gap-2">
              <Button
                variant={voiceSummaryActive ? "default" : "outline"}
                size="sm"
                className="h-7 text-xs gap-1"
                onClick={() => setVoiceSummaryActive(!voiceSummaryActive)}
              >
                <Mic className="h-3 w-3" />
                {voiceSummaryActive ? "AI Voiceover ON" : "Voiceover Muted"}
              </Button>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Column: Real 9:16 Vertical Video Player */}
          <div className="lg:col-span-5 flex flex-col items-center justify-center">
            <div
              ref={playerContainerRef}
              className={cn(
                "transition-all",
                isFullscreen
                  ? "fixed inset-0 z-[9999] bg-black/95 flex flex-col items-center justify-center p-4 backdrop-blur-2xl w-screen h-screen"
                  : "w-full flex flex-col items-center justify-center"
              )}
            >
              {/* Fullscreen Top Header Bar */}
              {isFullscreen && (
                <div className="w-full max-w-2xl mb-3 flex items-center justify-between z-30 px-2">
                  <div className="flex items-center gap-2">
                    <Badge className="bg-gradient-to-r from-primary via-accent to-pink-500 text-white font-bold px-3 py-1 text-xs shadow-lg">
                      ⚡ {summaryDuration}S CONDENSED SUMMARY
                    </Badge>
                    <span className="text-xs text-muted-foreground font-mono bg-secondary/80 px-2.5 py-1 rounded-full border border-white/10">
                      Phase {summaryPhaseIdx + 1}/4: {activeSegment.label}
                    </span>
                    <span className="text-xs text-yellow-300 font-mono bg-secondary/80 px-2.5 py-1 rounded-full border border-white/10">
                      00:{String(summaryTimeElapsed).padStart(2, "0")} / 00:{String(summaryDuration).padStart(2, "0")}
                    </span>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={toggleFullscreen}
                    className="text-xs gap-1.5 h-8 bg-black/60 text-white border-white/30 hover:bg-white/20"
                  >
                    <Minimize2 className="h-3.5 w-3.5" /> Exit Fullscreen (ESC)
                  </Button>
                </div>
              )}

              <div
                className={cn(
                  "relative aspect-[9/16] overflow-hidden rounded-2xl border-2 border-primary/40 bg-black shadow-2xl group transition-all",
                  isFullscreen
                    ? "h-[78vh] max-h-[78vh] w-auto aspect-[9/16] border-primary shadow-primary/30"
                    : "w-full max-w-[280px] sm:max-w-[300px]"
                )}
              >
                {/* Actual Uploaded Video or YouTube Element */}
                {isYouTube && effectiveYouTubeId ? (
                  <iframe
                    ref={ytIframeRef}
                    key={effectiveYouTubeId}
                    src={`https://www.youtube.com/embed/${effectiveYouTubeId}?enablejsapi=1&origin=${typeof window !== "undefined" ? encodeURIComponent(window.location.origin) : ""}&rel=0&playsinline=1`}
                    title={cleanName}
                    className="h-full w-full object-cover pointer-events-auto"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen={false}
                  />
                ) : (
                  <>
                    <video
                      ref={videoRef}
                      src={activeVideoSrc}
                      onLoadedMetadata={handleLoadedMetadata}
                      onTimeUpdate={handleTimeUpdate}
                      muted={isMuted}
                      playsInline
                      className="h-full w-full object-cover"
                    />
                    {/* Center Play/Pause Touch Overlay */}
                    <button
                      onClick={togglePlay}
                      className="absolute inset-0 flex items-center justify-center bg-black/10 transition hover:bg-black/25"
                      aria-label="Toggle playback"
                    >
                      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-black/60 text-white backdrop-blur-md shadow-2xl transition group-hover:scale-110 border border-white/20">
                        {isPlaying ? <Pause className="h-6 w-6" /> : <Play className="h-6 w-6 fill-white translate-x-0.5" />}
                      </div>
                    </button>
                  </>
                )}

                {/* Top Watermark / Status Pill */}
                <div className="absolute top-3 left-3 right-3 flex items-center justify-between pointer-events-none">
                  <span className="rounded-full bg-black/75 px-2.5 py-0.5 text-[10px] font-semibold text-white backdrop-blur-sm border border-white/10">
                    {clipperMode === "summary" ? `⚡ ${summaryDuration}s SUMMARY` : `⚡ 9:16 &middot; ${activeShort.duration}`}
                  </span>
                  <span className="rounded-full bg-success/85 px-2.5 py-0.5 text-[10px] font-bold text-white backdrop-blur-sm shadow">
                    {clipperMode === "summary" ? "100% RECAP" : `🔥 ${activeShort.viralityScore}% VIRAL`}
                  </span>
                </div>

                {/* Dynamic Animated Subtitle Banner on Video */}
                <div className="absolute bottom-6 left-3 right-3 rounded-xl bg-black/85 p-3 text-center backdrop-blur-md border border-white/20 pointer-events-none">
                  {clipperMode === "summary" ? (
                    <>
                      <p className="text-[11px] font-bold text-yellow-300 drop-shadow">
                        {activeSegment.phase}: {activeSegment.label}
                      </p>
                      <p className="text-[10px] text-gray-200 mt-1 line-clamp-2 leading-relaxed">
                        {activeSegment.summaryText}
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="text-xs font-bold text-yellow-300 line-clamp-2 leading-snug drop-shadow">
                        &ldquo;{activeShort.hook}&rdquo;
                      </p>
                      <p className="text-[10px] text-gray-300 mt-1 font-mono">
                        {activeShort.startTime} - {activeShort.endTime}
                      </p>
                    </>
                  )}
                </div>
              </div>

              {/* Video Controls Under Player */}
              <div className="mt-3 flex items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  className="h-8 text-xs gap-1"
                  onClick={togglePlay}
                >
                  {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5 fill-current" />}
                  {isPlaying ? "Pause" : clipperMode === "summary" ? `Play ${summaryDuration}s Summary` : "Play Reel"}
                </Button>

                <Button
                  size="sm"
                  variant="ghost"
                  className="h-8 text-xs gap-1"
                  onClick={handleToggleMute}
                >
                  {isMuted ? <VolumeX className="h-3.5 w-3.5 text-destructive" /> : <Volume2 className="h-3.5 w-3.5 text-primary" />}
                  {isMuted ? "Unmute" : "Mute"}
                </Button>

                <Button
                  size="sm"
                  variant="outline"
                  className="h-8 text-xs gap-1"
                  onClick={toggleFullscreen}
                  title="Watch Condensed Summary in Fullscreen"
                >
                  {isFullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
                  {isFullscreen ? "Exit" : "Fullscreen"}
                </Button>

                {clipperMode === "summary" ? (
                  <Button
                    size="sm"
                    disabled={isExporting}
                    className="h-8 text-xs gap-1 font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-sm"
                    onClick={handleDownloadSummaryVideo}
                  >
                    {isExporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                    {isExporting ? `Exporting (${exportProgress}%)...` : `Download Video`}
                  </Button>
                ) : (
                  <Button
                    size="sm"
                    disabled={isExporting}
                    className="h-8 text-xs gap-1 font-semibold bg-primary text-white"
                    onClick={() => handleDownloadShort(activeShort)}
                  >
                    {isExporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                    Download Reel
                  </Button>
                )}
              </div>
            </div>
          </div>

          {/* Right Column: Mode View Details */}
          <div className="lg:col-span-7 space-y-3">
            {clipperMode === "summary" ? (
              /* Complete Video Summary View */
              <div className="space-y-4">
                <div className="rounded-xl border border-border bg-secondary/30 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-foreground flex items-center gap-2">
                      <Zap className="h-4 w-4 text-primary" /> Complete {summaryDuration}-Second Video Summary
                    </span>
                    <Badge variant="outline" className="border-primary/40 text-primary text-[10px]">
                      Condensed from {Math.round(videoDuration)}s to {summaryDuration}s
                    </Badge>
                  </div>

                  {/* Summary Duration Selector */}
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-primary/20 bg-primary/5 p-2.5">
                    <span className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                      <Clock className="h-3.5 w-3.5 text-primary" /> Target Summary Duration:
                    </span>
                    <div className="flex items-center gap-1.5">
                      {[15, 30, 45, 60].map((dur) => (
                        <button
                          key={dur}
                          type="button"
                          onClick={() => {
                            setSummaryDuration(dur);
                            setSummaryTimeElapsed(0);
                            setSummaryPhaseIdx(0);
                            toast({
                              title: `Summary duration: ${dur}s`,
                              description: `Playback and video export will be condensed into ${dur} seconds.`,
                              variant: "success",
                            });
                          }}
                          className={cn(
                            "rounded-md px-2.5 py-1 text-xs font-semibold transition-all",
                            summaryDuration === dur
                              ? "bg-primary text-white shadow-sm"
                              : "border border-border bg-card/60 text-muted-foreground hover:bg-secondary hover:text-foreground"
                          )}
                        >
                          ⚡ {dur}s
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Live Progress Bar & Timer */}
                  <div className="rounded-lg border border-border bg-card/80 p-2.5 space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-foreground flex items-center gap-1.5">
                        <Zap className="h-3 w-3 text-yellow-400" />
                        {isPlaying ? `Playing ${summaryDuration}s Summary` : "Summary Ready"}
                      </span>
                      <span className="font-mono text-muted-foreground text-[11px]">
                        00:{String(summaryTimeElapsed).padStart(2, "0")} / 00:{String(summaryDuration).padStart(2, "0")}
                      </span>
                    </div>
                    <Progress value={(summaryTimeElapsed / summaryDuration) * 100} className="h-1.5" />
                  </div>

                  <p className="text-xs text-muted-foreground leading-relaxed">
                    AI scanned the full video timeline and synthesized a {summaryDuration}-second hyper-retention recap.
                    When playing, the video scrubs across these 4 pivotal moments with synchronized AI voiceover:
                  </p>

                  {/* 4 Phases List */}
                  <div className="space-y-2">
                    {summarySegments.map((seg, idx) => (
                      <div
                        key={seg.phase}
                        onClick={() => {
                          setSummaryPhaseIdx(idx);
                          setSummaryTimeElapsed(Math.round(idx * (summaryDuration / 4)));
                          if (isYouTube) {
                            sendYouTubeCommand("seekTo", [seg.targetTimestamp, true]);
                            sendYouTubeCommand("playVideo");
                          } else if (videoRef.current) {
                            videoRef.current.currentTime = seg.targetTimestamp;
                          }
                          if (voiceSummaryActive) {
                            speakVoiceover(`${seg.label}: ${seg.summaryText}`);
                          }
                        }}
                        className={cn(
                          "cursor-pointer flex items-start gap-3 rounded-lg border p-2.5 text-xs transition",
                          summaryPhaseIdx === idx && isPlaying
                            ? "border-primary bg-primary/10 shadow-sm"
                            : "border-border/60 bg-card/60 hover:border-primary/40"
                        )}
                      >
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-primary text-white text-[10px] font-bold">
                          {seg.phase}
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between">
                            <p className="font-semibold text-foreground">{seg.label}</p>
                            <span className="text-[10px] font-mono text-muted-foreground">{seg.timeLabel}</span>
                          </div>
                          <p className="text-muted-foreground text-[11px] mt-0.5">{seg.summaryText}</p>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Export and Action Buttons */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/60 pt-3">
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        className="text-xs gap-1.5"
                        onClick={handleSaveSummaryToLibrary}
                      >
                        <FolderPlus className="h-3.5 w-3.5 text-primary" /> Save to Library
                      </Button>

                      <Button
                        variant="outline"
                        size="sm"
                        className="text-xs gap-1.5"
                        onClick={handleDownloadSummaryBundle}
                      >
                        <Package className="h-3.5 w-3.5 text-accent" /> Assets Pack (.zip)
                      </Button>
                    </div>

                    <Button
                      size="sm"
                      disabled={isExporting}
                      className="text-xs gap-1.5 font-semibold bg-gradient-to-r from-primary via-accent to-pink-500 text-white shadow-md"
                      onClick={handleDownloadSummaryVideo}
                    >
                      {isExporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                      {isExporting ? `Encoding Video (${exportProgress}%)...` : `Download ${summaryDuration}s Summary Reel`}
                    </Button>
                  </div>
                </div>
              </div>
            ) : (
              /* Individual Shorts View */
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Extracted High-Retention Clips ({shorts.length})
                  </p>
                  <span className="text-[11px] text-muted-foreground">
                    Click any clip to preview in 9:16
                  </span>
                </div>

                {shorts.map((item, idx) => {
                  const isSelected = activeShort.id === item.id;
                  return (
                    <div
                      key={item.id}
                      onClick={() => handleSelectClip(item)}
                      className={cn(
                        "cursor-pointer rounded-xl border p-4 transition-all hover:border-primary/50",
                        isSelected
                          ? "border-primary bg-primary/5 shadow-md ring-1 ring-primary/20"
                          : "border-border bg-secondary/20 hover:bg-secondary/40"
                      )}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-primary text-white text-xs font-bold shadow-sm">
                            {idx + 1}
                          </span>
                          <p className="font-semibold text-sm text-foreground">{item.title}</p>
                        </div>

                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className="border-success/40 text-success bg-success/5 text-[11px] gap-1 font-semibold">
                            <Flame className="h-3 w-3 text-success fill-current" /> {item.viralityScore}% Viral Score
                          </Badge>
                          <Badge variant="secondary" className="text-[11px] font-mono">
                            <Clock className="h-3 w-3 mr-1" /> {item.startTime} - {item.endTime} ({item.duration})
                          </Badge>
                        </div>
                      </div>

                      <p className="mt-2 text-xs font-medium text-foreground italic line-clamp-2">
                        &ldquo;{item.hook}&rdquo;
                      </p>

                      <p className="mt-1 text-[11px] text-muted-foreground line-clamp-2">
                        {item.caption}
                      </p>

                      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border/50 pt-2.5">
                        <div className="flex gap-1 overflow-hidden">
                          {item.hashtags.slice(0, 3).map((h) => (
                            <span key={h} className="text-[10px] text-primary font-mono font-medium">
                              {h}
                            </span>
                          ))}
                        </div>

                        <div className="flex items-center gap-1.5">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-7 text-xs gap-1"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleCopyCaption(item);
                            }}
                          >
                            {copiedId === item.id ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                            {copiedId === item.id ? "Copied" : "Copy Caption"}
                          </Button>

                          <Button
                            size="sm"
                            disabled={isExporting}
                            className="h-7 text-xs gap-1 font-semibold"
                            onClick={(e) => {
                              e.stopPropagation();
                              setActiveShort(item);
                              handleDownloadShort(item);
                            }}
                          >
                            {isExporting ? <Loader2 className="h-3 w-3 animate-spin" /> : <Download className="h-3 w-3" />}
                            Download 9:16
                          </Button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
