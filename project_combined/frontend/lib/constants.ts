export const APP_NAME = "Repurpose";

export const NAV_ITEMS = [
  { label: "Dashboard", href: "/dashboard", icon: "LayoutDashboard" },
  { label: "Idea & Generate", href: "/generate", icon: "Sparkles" },
  { label: "Upload", href: "/upload", icon: "UploadCloud" },
  { label: "Workflow", href: "/workflow", icon: "Workflow" },
  { label: "AI Video", href: "/ai-video", icon: "Clapperboard" },
  { label: "Video Editor", href: "/video-editor", icon: "Scissors" },
  { label: "AI Image", href: "/ai-image", icon: "ImageIcon" },
  { label: "Templates", href: "/templates", icon: "LayoutTemplate" },
  { label: "Library", href: "/library", icon: "FolderOpen" },
  { label: "Analytics", href: "/analytics", icon: "BarChart3" },
  { label: "History", href: "/history", icon: "History" },
] as const;

export const NAV_ITEMS_BOTTOM = [
  { label: "Settings", href: "/settings", icon: "Settings" },
  { label: "Admin", href: "/admin", icon: "ShieldCheck" },
] as const;

export const PLATFORM_COLORS: Record<string, string> = {
  YouTube: "#FF0000",
  Instagram: "#E1306C",
  Twitter: "#1DA1F2",
  Blog: "#6366F1",
  TikTok: "#111111",
  LinkedIn: "#0A66C2",
};
