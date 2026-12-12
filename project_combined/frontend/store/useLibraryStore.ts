"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface LibraryItem {
  id: string;
  title: string;
  type: "video" | "image" | "text" | "audio";
  platform: string;
  status: "completed" | "processing" | "draft";
  date: string;
  gradient: string;
  previewUrl?: string;
  content?: string;
  duration?: string;
  ratio?: string;
  tags?: string[];
}

interface LibraryState {
  items: LibraryItem[];
  addItem: (item: Omit<LibraryItem, "id" | "date">) => void;
  deleteItem: (id: string) => void;
}

const INITIAL_LIBRARY_ITEMS: LibraryItem[] = [
  {
    id: "lib-1",
    title: "Q3 Product Launch Recap",
    type: "video",
    platform: "YouTube",
    status: "completed",
    date: "Aug 2",
    gradient: "from-red-500 to-orange-400",
    previewUrl: "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=800&q=80",
    duration: "0:45",
    ratio: "16:9",
    content: "Full video recap covering feature announcements, live audience feedback, and the Q4 product roadmap rollout.",
    tags: ["Product", "Launch", "YouTube"],
  },
  {
    id: "lib-2",
    title: "Behind the Scenes Reel (Vertical Short)",
    type: "video",
    platform: "Instagram",
    status: "completed",
    date: "Aug 1",
    gradient: "from-pink-500 to-purple-500",
    previewUrl: "https://images.unsplash.com/photo-1574717024653-61fd2cf4d44d?auto=format&fit=crop&w=800&q=80",
    duration: "0:30",
    ratio: "9:16",
    content: "30-second high-energy vertical reel showing behind the scenes editing process, studio setup, and creator bloopers.",
    tags: ["Reel", "Shorts", "Instagram", "BTS"],
  },
  {
    id: "lib-3",
    title: "Growth Loops — Podcast Ep. 42",
    type: "audio",
    platform: "Podcast",
    status: "completed",
    date: "Jul 31",
    gradient: "from-violet-500 to-indigo-500",
    duration: "34:20",
    content: "Deep dive discussion on organic creator distribution, viral coefficient optimization, and automated content repurposing workflows.",
    tags: ["Podcast", "Growth", "Audio"],
  },
  {
    id: "lib-4",
    title: "Founder AMA Thread & Key Takeaways",
    type: "text",
    platform: "Twitter",
    status: "completed",
    date: "Jul 30",
    gradient: "from-sky-400 to-blue-500",
    content: "1/7 The biggest mistake early creators make is creating from scratch every day.\n\n2/7 Instead, record ONE 30-minute pillar piece.\n\n3/7 Extract: 3 YouTube Shorts, 5 LinkedIn carousels, 1 SEO blog post, and 10 tweets.\n\n4/7 Stop working harder. Start repurposing systematically.",
    tags: ["Thread", "Twitter", "Repurposing"],
  },
  {
    id: "lib-5",
    title: "AI Repurposing Workflow Architecture",
    type: "image",
    platform: "LinkedIn",
    status: "completed",
    date: "Jul 29",
    gradient: "from-blue-600 to-indigo-600",
    content: "Visual architecture diagram of AI-powered multi-platform content repurposing pipelines.",
    tags: ["Infographic", "AI", "Architecture"],
  },
  {
    id: "lib-6",
    title: "Customer Story Carousel Post",
    type: "image",
    platform: "Instagram",
    status: "draft",
    date: "Jul 28",
    gradient: "from-emerald-500 to-teal-500",
    content: "Slide 1: How Sarah grew from 1k to 100k followers.\nSlide 2: The 3-step repurposing system.\nSlide 3: Real analytics proof.\nSlide 4: Free template download link in bio.",
    tags: ["Carousel", "Instagram", "Growth"],
  },
];

export const useLibraryStore = create<LibraryState>()(
  persist(
    (set) => ({
      items: INITIAL_LIBRARY_ITEMS,
      addItem: (item) =>
        set((s) => ({
          items: [
            {
              ...item,
              id: `lib-${Date.now()}`,
              date: "Today",
            },
            ...s.items,
          ],
        })),
      deleteItem: (id) =>
        set((s) => ({
          items: s.items.filter((i) => i.id !== id),
        })),
    }),
    {
      name: "repurpose-library-store-v3",
    }
  )
);
