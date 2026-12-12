"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface UserProfile {
  id?: string;
  name: string;
  email: string;
  role: "admin" | "manager" | "user";
  isAdmin: boolean;
  avatarUrl?: string;
  plan?: string;
  status?: "Active" | "Inactive";
  joinedAt?: string;
}

export interface UserActivity {
  id: string;
  type: "upload" | "generate" | "video" | "image";
  title: string;
  time: string;
  platform?: string;
}

export interface WorkspaceMetrics {
  contentGenerated: number;
  videosGenerated: number;
  imagesGenerated: number;
  storageUsedGb: number;
  creditsRemaining: number;
  activities: UserActivity[];
}

export interface ConnectedPlatform {
  id: string;
  name: string;
  connected: boolean;
  handle?: string;
  followers?: string;
  connectedAt?: string;
}

interface AppState {
  sidebarCollapsed: boolean;
  toggleSidebar: () => void;
  mobileNavOpen: boolean;
  setMobileNavOpen: (open: boolean) => void;
  user: UserProfile;
  setUser: (user: Partial<UserProfile>) => void;
  logout: () => void;
  registeredUsers: UserProfile[];
  addRegisteredUser: (user: UserProfile) => void;
  metrics: WorkspaceMetrics;
  setMetrics: (metrics: Partial<WorkspaceMetrics>) => void;
  recordVideoGeneration: (title: string) => void;
  recordImageGeneration: (title: string, count?: number) => void;
  recordContentGeneration: (title: string) => void;
  recordUpload: (title: string) => void;
  connectedPlatforms: ConnectedPlatform[];
  connectPlatform: (id: string, handle?: string) => void;
  disconnectPlatform: (id: string) => void;
}

const DEFAULT_REAL_USERS: UserProfile[] = [
  { id: "1", name: "Ava Thompson", email: "admin@repurpose.ai", role: "admin", isAdmin: true, plan: "Enterprise", status: "Active", joinedAt: "Sep 2026" },
  { id: "2", name: "Marcus Lee", email: "manager@repurpose.ai", role: "manager", isAdmin: false, plan: "Pro", status: "Active", joinedAt: "Sep 2026" },
  { id: "3", name: "Allison Hill", email: "creator1@repurpose.ai", role: "user", isAdmin: false, plan: "Free", status: "Active", joinedAt: "Sep 2026" },
  { id: "4", name: "Noah Rhodes", email: "creator2@repurpose.ai", role: "user", isAdmin: false, plan: "Pro", status: "Active", joinedAt: "Sep 2026" },
  { id: "5", name: "Angie Henderson", email: "creator3@repurpose.ai", role: "user", isAdmin: false, plan: "Pro", status: "Active", joinedAt: "Sep 2026" },
  { id: "6", name: "Daniel Wagner", email: "creator4@repurpose.ai", role: "user", isAdmin: false, plan: "Free", status: "Active", joinedAt: "Sep 2026" },
  { id: "7", name: "Cristian Santos", email: "creator5@repurpose.ai", role: "user", isAdmin: false, plan: "Free", status: "Active", joinedAt: "Sep 2026" },
  { id: "8", name: "Connie Lawrence", email: "creator6@repurpose.ai", role: "user", isAdmin: false, plan: "Enterprise", status: "Active", joinedAt: "Sep 2026" },
  { id: "9", name: "Abigail Shaffer", email: "creator7@repurpose.ai", role: "user", isAdmin: false, plan: "Free", status: "Active", joinedAt: "Sep 2026" },
  { id: "10", name: "Gina Moore", email: "creator8@repurpose.ai", role: "user", isAdmin: false, plan: "Pro", status: "Active", joinedAt: "Sep 2026" },
];

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      sidebarCollapsed: false,
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      mobileNavOpen: false,
      setMobileNavOpen: (open) => set({ mobileNavOpen: open }),
      user: {
        id: "usr-active-1",
        name: "Creator User",
        email: "creator@repurpose.ai",
        role: "user",
        isAdmin: false,
        plan: "Pro",
        status: "Active",
      },
      registeredUsers: DEFAULT_REAL_USERS,
      setUser: (updates) =>
        set((s) => {
          const updated = { ...s.user, ...updates };
          if (updated.email?.toLowerCase().includes("admin") || updated.role === "admin") {
            updated.isAdmin = true;
            updated.role = "admin";
          }
          // Also update or add to registeredUsers so real users are reflected in Admin
          const existingIdx = s.registeredUsers.findIndex(
            (u) => u.email.toLowerCase() === updated.email.toLowerCase()
          );
          let newUsers = [...s.registeredUsers];
          if (existingIdx >= 0) {
            newUsers[existingIdx] = { ...newUsers[existingIdx], ...updated };
          } else {
            newUsers = [
              {
                id: updated.id || String(Date.now()),
                name: updated.name,
                email: updated.email,
                role: updated.role,
                isAdmin: updated.isAdmin,
                plan: updated.plan || "Pro",
                status: "Active",
                joinedAt: "Today",
              },
              ...newUsers,
            ];
          }
          return { user: updated, registeredUsers: newUsers };
        }),
      addRegisteredUser: (newUser) =>
        set((s) => ({
          registeredUsers: [newUser, ...s.registeredUsers.filter((u) => u.email !== newUser.email)],
        })),
      metrics: {
        contentGenerated: 0,
        videosGenerated: 0,
        imagesGenerated: 0,
        storageUsedGb: 0,
        creditsRemaining: 0,
        activities: [],
      },
      setMetrics: (updates) =>
        set((s) => ({
          metrics: { ...s.metrics, ...updates },
        })),
      recordVideoGeneration: (title: string) =>
        set((s) => ({
          metrics: {
            ...s.metrics,
            contentGenerated: s.metrics.contentGenerated + 1,
            videosGenerated: s.metrics.videosGenerated + 1,
            storageUsedGb: Number((s.metrics.storageUsedGb + 0.12).toFixed(2)),
            creditsRemaining: Math.max(0, s.metrics.creditsRemaining - 15),
            activities: [
              {
                id: `act-${Date.now()}`,
                type: "video",
                title: `AI Video: "${title.slice(0, 48)}${title.length > 48 ? "..." : ""}"`,
                time: "Just now",
                platform: "AI Video",
              },
              ...s.metrics.activities.slice(0, 9),
            ],
          },
        })),
      recordImageGeneration: (title: string, count = 4) =>
        set((s) => ({
          metrics: {
            ...s.metrics,
            contentGenerated: s.metrics.contentGenerated + count,
            imagesGenerated: s.metrics.imagesGenerated + count,
            storageUsedGb: Number((s.metrics.storageUsedGb + 0.04 * count).toFixed(2)),
            creditsRemaining: Math.max(0, s.metrics.creditsRemaining - 5 * count),
            activities: [
              {
                id: `act-${Date.now()}`,
                type: "image",
                title: `Generated ${count} 8K Images: "${title.slice(0, 40)}..."`,
                time: "Just now",
                platform: "AI Image",
              },
              ...s.metrics.activities.slice(0, 9),
            ],
          },
        })),
      recordContentGeneration: (title: string) =>
        set((s) => ({
          metrics: {
            ...s.metrics,
            contentGenerated: s.metrics.contentGenerated + 1,
            creditsRemaining: Math.max(0, s.metrics.creditsRemaining - 10),
            activities: [
              {
                id: `act-${Date.now()}`,
                type: "generate",
                title: `Repurposed: "${title.slice(0, 48)}${title.length > 48 ? "..." : ""}"`,
                time: "Just now",
                platform: "Studio",
              },
              ...s.metrics.activities.slice(0, 9),
            ],
          },
        })),
      recordUpload: (title: string) =>
        set((s) => ({
          metrics: {
            ...s.metrics,
            contentGenerated: s.metrics.contentGenerated + 1,
            storageUsedGb: Number((s.metrics.storageUsedGb + 0.25).toFixed(2)),
            activities: [
              {
                id: `act-${Date.now()}`,
                type: "upload",
                title: `Uploaded & Clipped Reel: "${title.slice(0, 48)}..."`,
                time: "Just now",
                platform: "Reels",
              },
              ...s.metrics.activities.slice(0, 9),
            ],
          },
        })),
      connectedPlatforms: [
        { id: "youtube", name: "YouTube", connected: false, handle: "@seena_channel", followers: "24.5K", connectedAt: "Disconnected" },
        { id: "instagram", name: "Instagram", connected: false, handle: "@seena_creatives", followers: "18.2K", connectedAt: "Disconnected" },
        { id: "twitter", name: "X / Twitter", connected: false, handle: "@seena_ai", followers: "6.8K", connectedAt: "Disconnected" },
        { id: "linkedin", name: "LinkedIn", connected: false, handle: "in/seena-creator", followers: "4.2K", connectedAt: "Disconnected" },
        { id: "tiktok", name: "TikTok", connected: false, handle: "@seena_reels", followers: "35.1K", connectedAt: "Disconnected" },
      ],
      connectPlatform: (id, handle) =>
        set((s) => ({
          connectedPlatforms: s.connectedPlatforms.map((p) =>
            p.id === id
              ? {
                  ...p,
                  connected: true,
                  handle: handle || p.handle || `@user_${id}`,
                  connectedAt: "Just now",
                }
              : p
          ),
        })),
      disconnectPlatform: (id) =>
        set((s) => ({
          connectedPlatforms: s.connectedPlatforms.map((p) =>
            p.id === id ? { ...p, connected: false, connectedAt: "Disconnected" } : p
          ),
        })),
      logout: () =>
        set({
          user: {
            id: "usr-guest",
            name: "Guest User",
            email: "guest@repurpose.ai",
            role: "user",
            isAdmin: false,
            plan: "Free",
          },
        }),
    }),
    {
      name: "repurpose-app-store-v4",
      version: 4,
      partialize: (s) => ({
        sidebarCollapsed: s.sidebarCollapsed,
        user: s.user,
        registeredUsers: s.registeredUsers,
        metrics: s.metrics,
        connectedPlatforms: s.connectedPlatforms,
      }),
    }
  )
);
