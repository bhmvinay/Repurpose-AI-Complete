export interface ContentItem {
  id: string;
  title: string;
  type: "video" | "audio" | "text" | "image";
  platform: string[];
  status: "processing" | "completed" | "failed" | "draft";
  createdAt: string;
  thumbnail?: string;
  duration?: string;
}

export interface Template {
  id: string;
  name: string;
  category: string;
  description: string;
  uses: number;
  gradient: string;
}

export interface ActivityEvent {
  id: string;
  type: "generate" | "upload" | "export" | "publish";
  title: string;
  time: string;
  platform?: string;
}
