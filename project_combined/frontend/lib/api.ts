import axios from "axios";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "https://api.repurpose.ai/v1",
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// --- Endpoint helpers -------------------------------------------------
export const authApi = {
  login: (data: { email: string; password: string }) => api.post("/auth/login", data),
  register: (data: { name: string; email: string; password: string }) => api.post("/auth/register", data),
  forgotPassword: (data: { email: string }) => api.post("/auth/forgot-password", data),
  sendVerificationCode: (data: { email: string; smtp_user?: string; smtp_pass?: string }) =>
    api.post("/auth/send-verification-code", data),
  verifyCode: (data: { email: string; code: string }) =>
    api.post("/auth/verify-code", data),
  resetPasswordWithCode: (data: { email: string; code: string; new_password: string }) =>
    api.post("/auth/reset-password-with-code", data),
};

export const contentApi = {
  upload: (formData: FormData, onProgress?: (pct: number) => void) =>
    api.post("/content/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total));
      },
    }),
  transcribe: (contentId: string) => api.post(`/content/${contentId}/transcribe`),
  generate: (contentId: string, type: "summary" | "caption" | "hashtags" | "social" | "translate") =>
    api.post(`/content/${contentId}/generate`, { type }),
  generateVideo: (prompt: string, duration: number = 5, aspect_ratio: string = "16:9", keyframe_url?: string, generation_mode: string = "text_to_video") =>
    api.post("/video/generate", { prompt, duration_seconds: duration, aspect_ratio, keyframe_url, generation_mode }),
  generateImage: (prompt: string, aspect_ratio: string = "1:1", negative_prompt: string = "") =>
    api.post("/image/generate", { prompt, aspect_ratio, negative_prompt }),
  generateIdeaSuite: (payload: {
    idea: string;
    target_audience?: string;
    tone?: string;
    duration?: number;
    language?: string;
    platforms?: string[];
    video_style?: string;
  }) => api.post("/generation/idea-suite", payload),
  getJob: (jobId: string) => api.get(`/jobs/${jobId}`),
  getQuota: () => api.get("/generation/quota"),
  getGenerationHistory: (type?: string, limit: number = 20) =>
    api.get(`/generation/history?limit=${limit}${type ? `&job_type=${type}` : ""}`),
  history: () => api.get("/content/history"),
  library: () => api.get("/content/library"),
};

export const dashboardApi = {
  getStats: () => api.get("/dashboard"),
};

export const analyticsApi = {
  overview: (range: string = "30d") => api.get(`/analytics/overview?range=${range}`),
  usage: (range: string) => api.get(`/analytics/usage?range=${range}`),
};

export const copilotApi = {
  chat: (message: string, history: Array<{ sender: "user" | "bot"; text: string }> = []) =>
    api.post("/copilot/chat", { message, history }),
};

export const billingApi = {
  invoices: () => api.get("/billing/invoices"),
  subscribe: (planId: string) => api.post("/billing/subscribe", { planId }),
};

export const videoEditorApi = {
  listProjects: () => api.get("/video-editor/projects"),
  createProject: (data: any) => api.post("/video-editor/projects", data),
  getProject: (id: string) => api.get(`/video-editor/projects/${id}`),
  updateProject: (id: string, data: any) => api.put(`/video-editor/projects/${id}`, data),
  deleteProject: (id: string) => api.delete(`/video-editor/projects/${id}`),

  uploadMedia: (formData: FormData, onProgress?: (pct: number) => void) =>
    api.post("/video-editor/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total));
      },
    }),

  trim: (data: { video_url: string; start_time: number; end_time: number }) =>
    api.post("/video-editor/process/trim", data),
  split: (data: { video_url: string; split_time: number }) =>
    api.post("/video-editor/process/split", data),
  merge: (data: { video_urls: string[]; transition?: string }) =>
    api.post("/video-editor/process/merge", data),
  crop: (data: { video_url: string; x: number; y: number; width: number; height: number; aspect_ratio?: string }) =>
    api.post("/video-editor/process/crop", data),
  transform: (data: { video_url: string; rotate_deg?: number; flip_h?: boolean; flip_v?: boolean }) =>
    api.post("/video-editor/process/transform", data),
  changeSpeed: (data: { video_url: string; speed: number }) =>
    api.post("/video-editor/process/speed", data),
  reverse: (data: { video_url: string }) =>
    api.post("/video-editor/process/reverse", data),
  freezeFrame: (data: { video_url: string; timestamp: number; duration?: number }) =>
    api.post("/video-editor/process/freeze-frame", data),
  removeSilence: (data: { video_url: string; threshold_db?: number; min_duration?: number }) =>
    api.post("/video-editor/process/remove-silence", data),
  detectScenes: (data: { video_url: string; threshold?: number }) =>
    api.post("/video-editor/process/detect-scenes", data),
  extractAudio: (data: { video_url: string; format?: string }) =>
    api.post("/video-editor/process/extract-audio", data),

  getVoices: () => api.get("/video-editor/ai/voices"),
  generateVoiceover: (data: { text: string; voice?: string; rate?: string }) =>
    api.post("/video-editor/ai/voiceover", data),
  transcribe: (data: { video_url: string; language?: string }) =>
    api.post("/video-editor/ai/transcribe", data),
  translateCaptions: (data: { subtitles: any[]; target_language: string }) =>
    api.post("/video-editor/ai/translate-captions", data),
  parseSrt: (data: { srt_content: string }) =>
    api.post("/video-editor/ai/srt-parse", data),
  exportSrt: (data: { subtitles: any[] }) =>
    api.post("/video-editor/ai/srt-export", data),

  exportComposition: (data: any) =>
    api.post("/video-editor/export", data),
  getExportStatus: (jobId: string) =>
    api.get(`/video-editor/export/status/${jobId}`),
};

