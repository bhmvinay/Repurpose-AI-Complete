# Repurpose.ai — AI-Powered Content Repurposing Platform

Production-ready frontend for an AI content repurposing SaaS, built with Next.js 15 (App
Router), React 19, TypeScript, Tailwind CSS, shadcn-style components, Framer Motion,
Recharts, React Hook Form + Zod, Zustand, and Axios.

## Getting started

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Stack

- **Next.js 15 / React 19 / TypeScript** — App Router, route groups for `(auth)` and `(dashboard)`
- **Tailwind CSS** — design tokens in `app/globals.css`, dark/light via `next-themes` (`class` strategy)
- **shadcn-style UI primitives** — hand-written in `components/ui` (button, card, input,
  select, dialog, dropdown-menu, tabs, switch, progress, avatar, tooltip, skeleton, badge...)
- **Framer Motion** — page transitions, staggered reveals, floating hero blobs
- **Recharts** — bar / pie / donut / line / area charts in `components/dashboard/charts.tsx`
- **Zustand** — `store/useAppStore.ts` (sidebar, user, mobile nav), `store/useContentStore.ts`
  (workflow pipeline state)
- **React Hook Form + Zod** — login / register / forgot-password validation
- **Axios** — `lib/api.ts`, typed request helpers per domain (auth, content, analytics, billing)

## Folder structure

```
app/
  page.tsx                       # Landing page
  (auth)/login|register|forgot-password/page.tsx
  (dashboard)/layout.tsx         # Sidebar + Topbar shell
  (dashboard)/dashboard/page.tsx
  (dashboard)/generate/page.tsx
  (dashboard)/upload/page.tsx
  (dashboard)/ai-video/page.tsx
  (dashboard)/ai-image/page.tsx
  (dashboard)/templates/page.tsx
  (dashboard)/library/page.tsx
  (dashboard)/analytics/page.tsx
  (dashboard)/history/page.tsx
  (dashboard)/profile/page.tsx
  (dashboard)/subscription/page.tsx
  (dashboard)/billing/page.tsx
  (dashboard)/settings/page.tsx
  (dashboard)/workflow/page.tsx  # Upload → STT → Summary → Caption → Hashtags →
                                  # Social → Translation → Text-to-Video → Export
  (dashboard)/admin/page.tsx
components/
  ui/          # reusable primitives
  layout/      # sidebar, topbar, mobile-nav
  dashboard/   # stat-card, charts, activity-feed
  shared/      # logo, glass-card, page-header, auth-shell, theme-toggle, waveform, providers
hooks/         # use-media-query, use-toast, use-content-generation
store/         # useAppStore, useContentStore (zustand)
lib/           # api.ts (axios), utils.ts, constants.ts
types/         # shared TS interfaces
```

## Notes

- All data is mocked client-side so the UI is fully interactive without a backend. Wire
  `lib/api.ts` up to your real endpoints when ready — the request/response shapes are
  already stubbed out per page (upload progress, generation steps, analytics, billing).
- Dark mode is the default theme; toggle via the header sun/moon icon.
- The signature visual motif is a waveform that resolves into format chips (summary,
  caption, hashtags, social post, translation, video) — used in the logo mark, landing
  hero, and auth screens to reinforce "one upload, every format."
