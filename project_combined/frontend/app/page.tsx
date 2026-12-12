"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useToast } from "@/hooks/use-toast";
import { useAppStore } from "@/store/useAppStore";
import {
  ArrowRight,
  Sparkles,
  Clapperboard,
  ImageIcon,
  Video,
  Languages,
  LayoutDashboard,
  FolderKanban,
  FileText,
  BarChart3,
  Play,
  Scissors,
  Compass,
  Menu,
  X,
  ChevronRight,
  ShieldCheck,
  Zap,
  LogIn,
  UserPlus,
  LogOut,
  Eye,
  EyeOff,
  Lock,
  Mail,
  User,
  CheckCircle2,
  Film,
  Chrome,
  Github,
  Check,
  Settings,
} from "lucide-react";

const SIDEBAR_FEATURES = [
  {
    label: "Dashboard",
    desc: "Live workspace overview & real-time metrics",
    href: "/dashboard",
    icon: LayoutDashboard,
    badge: "Live Stats",
    color: "text-blue-500 bg-blue-500/10",
  },
  {
    label: "AI Video Generator",
    desc: "Photorealistic 8K moving character & nature video",
    href: "/ai-video",
    icon: Video,
    badge: "8K Motion Video",
    color: "text-rose-500 bg-rose-500/10",
  },
  {
    label: "AI Video Editor",
    desc: "Trim, silence removal, auto-captions & multi-aspect ratio",
    href: "/video-editor",
    icon: Film,
    badge: "Full Studio",
    color: "text-purple-500 bg-purple-500/10",
  },
  {
    label: "AI Image Generator",
    desc: "3D characters, mythological tales & portraits",
    href: "/ai-image",
    icon: ImageIcon,
    badge: "FLUX Unreal 8K",
    color: "text-amber-500 bg-amber-500/10",
  },
  {
    label: "Video Shorts Clipper",
    desc: "Condense long video into 30s 9:16 vertical reels",
    href: "/upload",
    icon: Scissors,
    badge: "Auto 9:16",
    color: "text-emerald-500 bg-emerald-500/10",
  },
  {
    label: "Content Repurposer",
    desc: "Turn one video into YouTube, IG, X & LinkedIn copy",
    href: "/generate",
    icon: FileText,
    badge: "Multi-Platform",
    color: "text-cyan-500 bg-cyan-500/10",
  },
  {
    label: "Template Studio",
    desc: "20+ viral prebuilt prompts & storytelling formulas",
    href: "/templates",
    icon: Compass,
    badge: "20+ Presets",
    color: "text-yellow-500 bg-yellow-500/10",
  },
  {
    label: "Asset Library",
    desc: "Centralized vault to preview and download all media",
    href: "/library",
    icon: FolderKanban,
    badge: "Downloads",
    color: "text-pink-500 bg-pink-500/10",
  },
  {
    label: "Analytics Studio",
    desc: "Track generation velocity & engagement pipeline",
    href: "/analytics",
    icon: BarChart3,
    badge: "Insights",
    color: "text-indigo-500 bg-indigo-500/10",
  },
];

const SHOWCASE_CARDS = [
  {
    title: "Mythological & Character Storytelling",
    subtitle: "Lord Rama, Hanuman & Radiant Peacock (నెమలి / ನವಿಲು)",
    lang: "Telugu / Kannada / Hindi",
    image:
      "https://images.unsplash.com/photo-1548767797-d8c844163c4c?auto=format&fit=crop&w=800&q=80",
    promptPreview:
      "Young Rama sitting with Hanuman under sacred trees watching a radiant peacock spread its vibrant feathers.",
    href: "/ai-video",
  },
  {
    title: "African Wildlife Documentary",
    subtitle: "Majestic Lion in Shady Savannah Forest",
    lang: "BBC / National Geographic 8K",
    image:
      "https://images.unsplash.com/photo-1546182990-dffeafbe841d?auto=format&fit=crop&w=800&q=80",
    promptPreview:
      "A big lion slept under a shady tree in the green forest. A tiny mouse ran across his nose...",
    href: "/ai-video",
  },
  {
    title: "Viral Social Shorts & Reels",
    subtitle: "Instant 30s High-Energy Recap",
    lang: "TikTok / Instagram / Shorts",
    image:
      "https://images.unsplash.com/photo-1517838277536-f5f99be501cd?auto=format&fit=crop&w=800&q=80",
    promptPreview:
      "High-energy workout motivation condensed into 30 seconds with dramatic cinematic lighting.",
    href: "/upload",
  },
];

const DEMO_ACCOUNTS = [
  { label: "👑 Admin Ava", email: "admin@repurpose.ai", name: "Ava Thompson", role: "admin" as const, plan: "Enterprise" },
  { label: "🎨 Pro Creator", email: "creator@repurpose.ai", name: "Creator Pro", role: "user" as const, plan: "Pro" },
  { label: "⚡ Free User", email: "creator1@repurpose.ai", name: "Allison Hill", role: "user" as const, plan: "Free" },
];

export default function HomePage() {
  const router = useRouter();
  const { toast } = useToast();
  const { user, setUser, addRegisteredUser, logout } = useAppStore();

  const [mounted, setMounted] = useState(false);
  const [sideMenuOpen, setSideMenuOpen] = useState(false);
  const [authTab, setAuthTab] = useState<"login" | "register">("login");
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form states
  const [loginEmail, setLoginEmail] = useState("creator@repurpose.ai");
  const [loginPassword, setLoginPassword] = useState("creator123");

  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");

  useEffect(() => {
    setMounted(true);
  }, []);

  // Check if real user is authenticated (not guest)
  const isLoggedIn = mounted && Boolean(user && user.email && user.id !== "usr-guest" && user.name !== "Guest User");

  // Close on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSideMenuOpen(false);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const handleHomeLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!loginEmail.trim()) {
      toast({ title: "Email required", description: "Please enter your email address", variant: "destructive" });
      return;
    }
    if (!loginPassword || loginPassword.length < 4) {
      toast({ title: "Password required", description: "Please enter your password", variant: "destructive" });
      return;
    }

    setIsSubmitting(true);
    await new Promise((r) => setTimeout(r, 450));

    const isAdmin = loginEmail.toLowerCase().includes("admin");
    const name = isAdmin
      ? "Ava Thompson"
      : loginEmail.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

    setUser({
      name,
      email: loginEmail,
      role: isAdmin ? "admin" : "user",
      isAdmin,
      plan: isAdmin ? "Enterprise" : "Pro",
      status: "Active",
    });

    setIsSubmitting(false);
    toast({ title: "Welcome back!", description: `Signed in as ${name} (${loginEmail})`, variant: "success" });
    router.push("/dashboard");
  };

  const handleHomeRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!regName.trim()) {
      toast({ title: "Name required", description: "Please enter your full name", variant: "destructive" });
      return;
    }
    if (!regEmail.trim() || !regEmail.includes("@")) {
      toast({ title: "Valid email required", description: "Please enter a valid email address", variant: "destructive" });
      return;
    }
    if (!regPassword || regPassword.length < 6) {
      toast({ title: "Password too short", description: "Password must be at least 6 characters", variant: "destructive" });
      return;
    }

    setIsSubmitting(true);
    await new Promise((r) => setTimeout(r, 500));

    const newUser = {
      id: String(Date.now()),
      name: regName,
      email: regEmail,
      role: "user" as const,
      isAdmin: false,
      plan: "Pro",
      status: "Active" as const,
      joinedAt: "Today",
    };

    setUser(newUser);
    addRegisteredUser(newUser);

    setIsSubmitting(false);
    toast({ title: "Account Created!", description: `Welcome to Repurpose.ai, ${regName}! 5,000 credits added.`, variant: "success" });
    router.push("/dashboard");
  };

  const handleQuickDemoSelect = (acc: (typeof DEMO_ACCOUNTS)[0]) => {
    setLoginEmail(acc.email);
    setLoginPassword("password123");
    setUser({
      id: `usr-${acc.role}-${Date.now()}`,
      name: acc.name,
      email: acc.email,
      role: acc.role,
      isAdmin: acc.role === "admin",
      plan: acc.plan,
      status: "Active",
    });
    toast({ title: "Instant Demo Sign-In", description: `Signed in as ${acc.name} (${acc.plan})`, variant: "success" });
    router.push("/dashboard");
  };

  const initials = user?.name ? user.name.split(" ").map((n) => n[0]).join("").slice(0, 2) : "U";

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-background text-foreground selection:bg-primary selection:text-white">
      {/* Dynamic Background Mesh Glows */}
      <div className="pointer-events-none fixed inset-0 z-0">
        <div className="absolute top-[-10%] left-[-10%] h-[500px] w-[500px] rounded-full bg-primary/15 blur-[120px]" />
        <div className="absolute top-[20%] right-[-10%] h-[500px] w-[500px] rounded-full bg-accent/15 blur-[120px]" />
        <div className="absolute bottom-[10%] left-[30%] h-[400px] w-[400px] rounded-full bg-pink-500/10 blur-[140px]" />
      </div>

      {/* Clean Top Bar with Responsive Profile or Login/Sign Up Buttons */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-xl">
        <div className="container mx-auto flex h-16 items-center justify-between px-4 sm:px-6">
          {/* Logo & Side Menu Toggle Button */}
          <div className="flex items-center gap-3 sm:gap-4">
            <Logo />
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSideMenuOpen(true)}
              className="gap-2 text-xs font-semibold border-border bg-secondary/40 hover:bg-secondary text-foreground hover:border-primary/50 transition-all shadow-sm"
              aria-label="Open Features Menu"
            >
              <Menu className="h-4 w-4 text-primary" />
              <span>All Features</span>
              <Badge variant="gradient" className="text-[10px] px-1.5 py-0 h-4">
                9
              </Badge>
            </Button>
          </div>

          {/* Right Action Header Buttons */}
          <div className="flex items-center gap-2 sm:gap-2.5">
            <ThemeToggle />

            {/* If logged in: Show Profile Avatar & Menu, NOT Login or Sign Up */}
            {isLoggedIn ? (
              <div className="flex items-center gap-2 sm:gap-2.5">
                <Button size="sm" variant="outline" className="hidden sm:inline-flex gap-1.5 text-xs font-semibold" asChild>
                  <Link href="/dashboard">
                    <LayoutDashboard className="h-3.5 w-3.5" /> Dashboard
                  </Link>
                </Button>

                <Button
                  size="sm"
                  className="hidden md:inline-flex gap-1.5 text-xs font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md shadow-primary/20"
                  asChild
                >
                  <Link href="/ai-video">
                    <Sparkles className="h-3.5 w-3.5" /> Create Video
                  </Link>
                </Button>

                {/* Profile Dropdown Menu */}
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <button className="flex items-center gap-2 rounded-full ring-2 ring-primary/30 hover:ring-primary/70 p-0.5 transition-all focus:outline-none bg-secondary/60">
                      <Avatar className="h-8 w-8 cursor-pointer">
                        <AvatarFallback className="bg-primary/20 text-primary font-bold text-xs">
                          {initials}
                        </AvatarFallback>
                      </Avatar>
                      <span className="hidden lg:inline-block text-xs font-semibold text-foreground max-w-[110px] truncate pr-1.5">
                        {user.name}
                      </span>
                    </button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="w-56">
                    <DropdownMenuLabel>
                      <p className="font-semibold text-sm">{user.name}</p>
                      <p className="text-xs font-normal text-muted-foreground truncate">{user.email}</p>
                      <Badge variant="outline" className="mt-1 text-[10px] px-1.5 py-0 border-primary/40 text-primary">
                        {user.isAdmin ? "Admin" : user.plan || "Pro"}
                      </Badge>
                    </DropdownMenuLabel>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem asChild>
                      <Link href="/profile" className="cursor-pointer">
                        <User className="h-4 w-4 mr-2 text-primary" /> Profile
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/dashboard" className="cursor-pointer">
                        <LayoutDashboard className="h-4 w-4 mr-2" /> Workspace Dashboard
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/ai-video" className="cursor-pointer">
                        <Video className="h-4 w-4 mr-2" /> AI Video Studio
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuItem asChild>
                      <Link href="/settings" className="cursor-pointer">
                        <Settings className="h-4 w-4 mr-2" /> Settings
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem
                      onClick={() => {
                        logout();
                        toast({ title: "Signed out", description: "You have signed out successfully." });
                      }}
                      className="text-destructive focus:text-destructive cursor-pointer"
                    >
                      <LogOut className="h-4 w-4 mr-2" /> Log out
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
            ) : (
              /* If NOT logged in: Show Log In & Sign Up buttons */
              <div className="flex items-center gap-2 sm:gap-2.5">
                <Button size="sm" variant="ghost" asChild className="gap-1.5 text-xs font-semibold hover:text-primary">
                  <Link href="/login">
                    <LogIn className="h-3.5 w-3.5 text-primary" />
                    <span>Log In</span>
                  </Link>
                </Button>

                <Button
                  size="sm"
                  className="gap-1.5 text-xs font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md shadow-primary/20 hover:opacity-95"
                  asChild
                >
                  <Link href="/register">
                    <UserPlus className="h-3.5 w-3.5" />
                    <span>Sign Up</span>
                  </Link>
                </Button>

                <Button size="sm" variant="outline" className="hidden md:inline-flex gap-1.5 text-xs font-semibold" asChild>
                  <Link href="/dashboard">
                    <LayoutDashboard className="h-3.5 w-3.5" /> Dashboard
                  </Link>
                </Button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Sleek Side Menu Drawer (Opens from side when clicked) */}
      <AnimatePresence>
        {sideMenuOpen && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSideMenuOpen(false)}
              className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm transition-opacity"
            />

            {/* Side Drawer */}
            <motion.aside
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", damping: 25, stiffness: 220 }}
              className="fixed top-0 bottom-0 left-0 z-50 w-84 sm:w-96 border-r border-border bg-card/95 p-6 backdrop-blur-2xl shadow-2xl flex flex-col justify-between overflow-y-auto"
            >
              <div className="space-y-6">
                {/* Drawer Header */}
                <div className="flex items-center justify-between pb-4 border-b border-border">
                  <div className="flex items-center gap-2.5">
                    <Logo />
                  </div>
                  <button
                    onClick={() => setSideMenuOpen(false)}
                    className="rounded-lg p-1.5 text-muted-foreground hover:bg-secondary hover:text-foreground transition-colors"
                    aria-label="Close menu"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {/* Account / Profile Box in Drawer */}
                <div className="rounded-xl border border-primary/20 bg-primary/5 p-3.5 space-y-2.5">
                  {isLoggedIn ? (
                    <div className="space-y-3">
                      <div className="flex items-center gap-3">
                        <Avatar className="h-10 w-10 ring-2 ring-primary/30">
                          <AvatarFallback className="bg-primary/20 text-primary font-bold text-xs">
                            {initials}
                          </AvatarFallback>
                        </Avatar>
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-bold text-foreground truncate">{user.name}</p>
                          <p className="text-[11px] text-muted-foreground truncate">{user.email}</p>
                          <Badge variant="outline" className="mt-0.5 text-[10px] px-1.5 py-0 border-primary/30 text-primary">
                            {user.isAdmin ? "Admin" : user.plan || "Pro"}
                          </Badge>
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-2 pt-1">
                        <Link
                          href="/profile"
                          onClick={() => setSideMenuOpen(false)}
                          className="flex items-center justify-center gap-1.5 rounded-lg border border-border/70 bg-card py-2 px-2 text-xs font-semibold text-foreground hover:border-primary/50 hover:bg-secondary transition-all"
                        >
                          <User className="h-3.5 w-3.5 text-primary" /> Profile
                        </Link>
                        <button
                          type="button"
                          onClick={() => {
                            logout();
                            setSideMenuOpen(false);
                            toast({ title: "Signed out", description: "You have signed out." });
                          }}
                          className="flex items-center justify-center gap-1.5 rounded-lg border border-destructive/30 bg-destructive/10 py-2 px-2 text-xs font-semibold text-destructive hover:bg-destructive/20 transition-all"
                        >
                          <LogOut className="h-3.5 w-3.5" /> Log Out
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                          <User className="h-3.5 w-3.5 text-primary" />
                          Account Access
                        </span>
                        <Badge variant="outline" className="text-[10px] px-1.5 py-0 border-primary/30 text-primary">
                          Free Tier
                        </Badge>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <Link
                          href="/login"
                          onClick={() => setSideMenuOpen(false)}
                          className="flex items-center justify-center gap-1.5 rounded-lg border border-border/70 bg-card py-2 px-2 text-xs font-medium text-foreground hover:border-primary/50 hover:bg-secondary transition-all"
                        >
                          <LogIn className="h-3.5 w-3.5 text-primary" /> Log In
                        </Link>
                        <Link
                          href="/register"
                          onClick={() => setSideMenuOpen(false)}
                          className="flex items-center justify-center gap-1.5 rounded-lg bg-primary py-2 px-2 text-xs font-medium text-primary-foreground hover:opacity-90 transition-all shadow-sm shadow-primary/25"
                        >
                          <UserPlus className="h-3.5 w-3.5" /> Sign Up Free
                        </Link>
                      </div>
                    </div>
                  )}
                </div>

                {/* Subtitle */}
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-primary">
                    Platform Features
                  </p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Select any studio or tool to start creating
                  </p>
                </div>

                {/* Feature Navigation List */}
                <div className="space-y-1.5">
                  {SIDEBAR_FEATURES.map((item) => {
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setSideMenuOpen(false)}
                        className="group flex items-start gap-3 rounded-xl border border-transparent p-2.5 transition-all hover:border-border hover:bg-secondary/70"
                      >
                        <div
                          className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${item.color} shadow-sm`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between">
                            <p className="text-xs font-bold text-foreground group-hover:text-primary transition-colors">
                              {item.label}
                            </p>
                            <span className="text-[10px] font-semibold text-muted-foreground bg-secondary px-1.5 py-0.5 rounded border border-border">
                              {item.badge}
                            </span>
                          </div>
                          <p className="text-[11px] text-muted-foreground truncate mt-0.5">
                            {item.desc}
                          </p>
                        </div>
                        <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity mt-2.5" />
                      </Link>
                    );
                  })}
                </div>
              </div>

              {/* Drawer Bottom Quick Action */}
              <div className="pt-6 border-t border-border space-y-3">
                <Button
                  className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md"
                  asChild
                >
                  <Link href="/dashboard" onClick={() => setSideMenuOpen(false)}>
                    <LayoutDashboard className="h-4 w-4 mr-2" /> Open Workspace Dashboard
                  </Link>
                </Button>
                <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                  <span className="flex items-center gap-1.5">
                    <ShieldCheck className="h-3.5 w-3.5 text-success" /> Pro Features Active
                  </span>
                  <span>4 Languages Built-in</span>
                </div>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Hero Section */}
      <section className="relative z-10 pt-14 pb-12 md:pt-20 md:pb-16">
        <div className="container mx-auto px-4 sm:px-6 text-center">
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-4 py-1.5 text-xs font-semibold text-primary mb-6 shadow-sm"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>Next-Gen Photorealistic AI Video & 8K Visual Synthesis</span>
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="mx-auto max-w-4xl font-display text-4xl font-bold tracking-tight sm:text-6xl md:leading-[1.12]"
          >
            Generate Realistic Videos & Images for{" "}
            <span className="bg-gradient-to-r from-primary via-accent to-pink-500 bg-clip-text text-transparent">
              Any Character & Story
            </span>
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="mx-auto mt-6 max-w-2xl text-base text-muted-foreground sm:text-lg leading-relaxed"
          >
            From mythological tales with Lord Rama, Hanuman, and dancing peacocks, to wildlife
            documentaries, viral shorts, and AI video editing. Complete with multilingual voice
            narration in <strong className="text-foreground">English, Kannada, Telugu, and Hindi</strong>.
          </motion.p>

          {/* Main Action Buttons */}
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="mt-8 flex flex-wrap items-center justify-center gap-3"
          >
            <Button
              size="lg"
              className="gap-2 bg-gradient-to-r from-primary via-accent to-pink-500 text-white shadow-lg shadow-primary/25 font-semibold"
              asChild
            >
              <Link href="/ai-video">
                <Clapperboard className="h-4 w-4" /> Generate Realistic Video
              </Link>
            </Button>

            {/* If logged in: Show Workspace & Profile. If NOT logged in: Show Sign Up & Log In */}
            {isLoggedIn ? (
              <>
                <Button size="lg" variant="outline" className="gap-2 font-semibold border-primary/40 hover:bg-primary/10" asChild>
                  <Link href="/dashboard">
                    <LayoutDashboard className="h-4 w-4 text-primary" /> Open Workspace
                  </Link>
                </Button>

                <Button size="lg" variant="secondary" className="gap-2 font-semibold" asChild>
                  <Link href="/profile">
                    <User className="h-4 w-4 text-primary" /> Profile ({user.name.split(" ")[0]})
                  </Link>
                </Button>
              </>
            ) : (
              <>
                <Button
                  size="lg"
                  variant="outline"
                  className="gap-2 font-semibold border-primary/40 hover:bg-primary/10 hover:border-primary text-foreground"
                  asChild
                >
                  <Link href="/register">
                    <UserPlus className="h-4 w-4 text-primary" /> Sign Up Free (5k Credits)
                  </Link>
                </Button>

                <Button size="lg" variant="secondary" className="gap-2 font-semibold" asChild>
                  <Link href="/login">
                    <LogIn className="h-4 w-4 text-primary" /> Log In
                  </Link>
                </Button>

                <Button size="lg" variant="ghost" className="gap-2 font-semibold text-muted-foreground hover:text-foreground" asChild>
                  <Link href="/dashboard">
                    <LayoutDashboard className="h-4 w-4" /> Workspace
                  </Link>
                </Button>
              </>
            )}
          </motion.div>

          {/* Quick Stats Banner */}
          <div className="mx-auto mt-12 grid max-w-4xl grid-cols-2 gap-4 rounded-2xl border border-border/80 bg-secondary/30 p-4 backdrop-blur-md sm:grid-cols-4">
            <div>
              <p className="font-display text-2xl font-bold text-foreground">8K Quality</p>
              <p className="text-xs text-muted-foreground">Unreal Engine & Photorealism</p>
            </div>
            <div>
              <p className="font-display text-2xl font-bold text-primary">4 Languages</p>
              <p className="text-xs text-muted-foreground">English, ಕನ್ನಡ, తెలుగు, हिन्दी</p>
            </div>
            <div>
              <p className="font-display text-2xl font-bold text-accent">60 FPS</p>
              <p className="text-xs text-muted-foreground">Fluid Moving Video Playback</p>
            </div>
            <div>
              <p className="font-display text-2xl font-bold text-success">100% Free</p>
              <p className="text-xs text-muted-foreground">No Subscriptions or Paywalls</p>
            </div>
          </div>
        </div>
      </section>

      {/* DEDICATED IN-HOME LOGIN OR SIGN UP / PROFILE SECTION */}
      <section id="auth-section" className="relative z-10 py-10 sm:py-16">
        <div className="container mx-auto px-4 sm:px-6">
          <div className="mx-auto max-w-md rounded-3xl border border-border/80 bg-card/90 p-6 sm:p-8 backdrop-blur-2xl shadow-2xl relative overflow-hidden">
            {/* Ambient subtle glow background */}
            <div className="pointer-events-none absolute -top-24 -right-24 h-48 w-48 rounded-full bg-primary/20 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-24 -left-24 h-48 w-48 rounded-full bg-accent/20 blur-3xl" />

            {/* If user is already logged in: Display Active Profile card with quick actions */}
            {isLoggedIn ? (
              <div className="space-y-6 text-center">
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-tr from-primary to-accent text-white shadow-lg shadow-primary/30">
                  <span className="text-xl font-bold">{initials}</span>
                </div>
                <div>
                  <Badge variant="outline" className="mb-2 text-xs border-success/40 text-success bg-success/10">
                    <CheckCircle2 className="h-3 w-3 mr-1" /> Active Profile
                  </Badge>
                  <h3 className="font-display text-xl font-bold text-foreground">
                    {user.name}
                  </h3>
                  <p className="text-xs text-muted-foreground mt-1">
                    Signed in as <span className="font-medium text-foreground">{user.email}</span>
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-2 text-left rounded-xl border border-border/60 bg-secondary/40 p-3 text-xs">
                  <div>
                    <span className="text-muted-foreground">Account Plan:</span>
                    <p className="font-bold text-foreground">{user.plan || "Pro Unlimited"}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Access Role:</span>
                    <p className="font-bold capitalize text-primary">{user.role}</p>
                  </div>
                </div>

                <div className="space-y-2.5">
                  <Button className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md" asChild>
                    <Link href="/dashboard">
                      <LayoutDashboard className="h-4 w-4 mr-2" /> Enter Workspace Dashboard
                    </Link>
                  </Button>
                  <Button variant="outline" className="w-full font-semibold" asChild>
                    <Link href="/profile">
                      <User className="h-4 w-4 mr-2 text-primary" /> View Complete Profile
                    </Link>
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      logout();
                      toast({ title: "Signed out", description: "You have signed out. You can log in or register below." });
                    }}
                    className="w-full text-xs text-muted-foreground hover:text-destructive"
                  >
                    <LogOut className="h-3.5 w-3.5 mr-1.5" /> Sign Out / Switch Account
                  </Button>
                </div>
              </div>
            ) : (
              /* If not logged in: show the interactive Log In or Sign Up tabs directly on Home */
              <div>
                {/* Header Badge */}
                <div className="text-center mb-6">
                  <Badge variant="outline" className="mb-2 text-[11px] border-primary/30 text-primary bg-primary/5">
                    <Sparkles className="h-3 w-3 mr-1" /> Quick Access On Home
                  </Badge>
                  <h2 className="font-display text-2xl font-bold text-foreground">
                    {authTab === "login" ? "Log In to Repurpose.ai" : "Create Your Free Account"}
                  </h2>
                  <p className="text-xs text-muted-foreground mt-1">
                    {authTab === "login"
                      ? "Access your saved realistic videos, images, and tools"
                      : "Instant 5,000 free credits, no credit card required"}
                  </p>
                </div>

                {/* Tab Switcher */}
                <div className="grid grid-cols-2 gap-1 rounded-xl border border-border/80 bg-secondary/50 p-1 mb-6">
                  <button
                    type="button"
                    onClick={() => setAuthTab("login")}
                    className={`flex items-center justify-center gap-1.5 py-2 text-xs font-semibold rounded-lg transition-all ${
                      authTab === "login"
                        ? "bg-card text-foreground shadow-sm border border-border/60"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    <LogIn className="h-3.5 w-3.5 text-primary" /> Log In
                  </button>
                  <button
                    type="button"
                    onClick={() => setAuthTab("register")}
                    className={`flex items-center justify-center gap-1.5 py-2 text-xs font-semibold rounded-lg transition-all ${
                      authTab === "register"
                        ? "bg-card text-foreground shadow-sm border border-border/60"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    <UserPlus className="h-3.5 w-3.5 text-primary" /> Sign Up Free
                  </button>
                </div>

                {/* 1-Click Demo Accounts Bar */}
                {authTab === "login" && (
                  <div className="mb-5">
                    <p className="text-[11px] font-semibold text-muted-foreground mb-2 flex items-center justify-between">
                      <span>⚡ 1-Click Quick Demo Sign-In:</span>
                    </p>
                    <div className="grid grid-cols-3 gap-1.5">
                      {DEMO_ACCOUNTS.map((acc) => (
                        <button
                          key={acc.email}
                          type="button"
                          onClick={() => handleQuickDemoSelect(acc)}
                          className="rounded-lg border border-border/60 bg-secondary/40 py-1.5 px-2 text-[10px] font-medium text-foreground hover:border-primary/50 hover:bg-secondary transition-all text-center truncate"
                          title={`Sign in as ${acc.label}`}
                        >
                          {acc.label}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* TAB 1: LOG IN FORM */}
                {authTab === "login" ? (
                  <form onSubmit={handleHomeLogin} className="space-y-4">
                    <div className="space-y-1.5">
                      <Label htmlFor="home-login-email" className="text-xs font-medium">
                        Email Address
                      </Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="home-login-email"
                          type="email"
                          value={loginEmail}
                          onChange={(e) => setLoginEmail(e.target.value)}
                          placeholder="you@example.com"
                          className="pl-9 text-xs"
                          required
                        />
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <Label htmlFor="home-login-pass" className="text-xs font-medium">
                          Password
                        </Label>
                        <Link href="/forgot-password" className="text-[11px] text-primary hover:underline">
                          Forgot password?
                        </Link>
                      </div>
                      <div className="relative">
                        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="home-login-pass"
                          type={showPassword ? "text" : "password"}
                          value={loginPassword}
                          onChange={(e) => setLoginPassword(e.target.value)}
                          placeholder="••••••••"
                          className="pl-9 pr-9 text-xs"
                          required
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword(!showPassword)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                          aria-label="Toggle password visibility"
                        >
                          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                      </div>
                    </div>

                    <Button
                      type="submit"
                      disabled={isSubmitting}
                      className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md shadow-primary/20"
                    >
                      {isSubmitting ? "Signing in..." : "Log In to Workspace"}
                    </Button>

                    <div className="text-center pt-2">
                      <p className="text-xs text-muted-foreground">
                        Need full sign-in page?{" "}
                        <Link href="/login" className="font-semibold text-primary hover:underline">
                          Open Login Page →
                        </Link>
                      </p>
                    </div>
                  </form>
                ) : (
                  /* TAB 2: SIGN UP / REGISTER FORM */
                  <form onSubmit={handleHomeRegister} className="space-y-4">
                    <div className="space-y-1.5">
                      <Label htmlFor="home-reg-name" className="text-xs font-medium">
                        Full Name
                      </Label>
                      <div className="relative">
                        <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="home-reg-name"
                          type="text"
                          value={regName}
                          onChange={(e) => setRegName(e.target.value)}
                          placeholder="Jordan Lee"
                          className="pl-9 text-xs"
                          required
                        />
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="home-reg-email" className="text-xs font-medium">
                        Email Address
                      </Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="home-reg-email"
                          type="email"
                          value={regEmail}
                          onChange={(e) => setRegEmail(e.target.value)}
                          placeholder="jordan@example.com"
                          className="pl-9 text-xs"
                          required
                        />
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="home-reg-pass" className="text-xs font-medium">
                        Create Password
                      </Label>
                      <div className="relative">
                        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="home-reg-pass"
                          type={showPassword ? "text" : "password"}
                          value={regPassword}
                          onChange={(e) => setRegPassword(e.target.value)}
                          placeholder="At least 6 characters"
                          className="pl-9 pr-9 text-xs"
                          required
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword(!showPassword)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                          aria-label="Toggle password visibility"
                        >
                          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                      </div>
                    </div>

                    <div className="rounded-lg border border-border/70 bg-secondary/30 p-2.5 text-[11px] text-muted-foreground space-y-1">
                      <div className="flex items-center gap-1.5 text-foreground font-medium">
                        <Check className="h-3 w-3 text-success" />
                        <span>Instant 5,000 Free Credits Included</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <Check className="h-3 w-3 text-success" />
                        <span>All 8K Video Models & Multilingual Voices</span>
                      </div>
                    </div>

                    <Button
                      type="submit"
                      disabled={isSubmitting}
                      className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-md shadow-primary/20"
                    >
                      {isSubmitting ? "Creating Account..." : "Create Account & Start Free"}
                    </Button>

                    <div className="text-center pt-2">
                      <p className="text-xs text-muted-foreground">
                        Prefer the full registration page?{" "}
                        <Link href="/register" className="font-semibold text-primary hover:underline">
                          Open Sign Up Page →
                        </Link>
                      </p>
                    </div>
                  </form>
                )}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Realistic Visuals Showcase */}
      <section className="relative z-10 py-16 border-t border-border/60">
        <div className="container mx-auto px-4 sm:px-6">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <Badge variant="outline" className="mb-3 text-xs border-accent/30 text-accent">
              Character & Scene Fidelity
            </Badge>
            <h2 className="font-display text-3xl font-bold sm:text-4xl">
              From Sacred Stories to Modern Wildlife
            </h2>
            <p className="mt-3 text-sm text-muted-foreground">
              Every prompt generates its exact unique characters, atmosphere, and localized voice narration.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {SHOWCASE_CARDS.map((item, idx) => (
              <div
                key={idx}
                className="group overflow-hidden rounded-2xl border border-border bg-card shadow-lg flex flex-col justify-between"
              >
                <div className="relative aspect-video w-full overflow-hidden bg-black">
                  <img
                    src={item.image}
                    alt={item.title}
                    className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent" />
                  <span className="absolute bottom-3 left-3 text-[11px] font-semibold bg-black/60 backdrop-blur-md px-2.5 py-1 rounded-md text-white border border-white/20">
                    {item.lang}
                  </span>
                </div>
                <div className="p-5 flex-1 flex flex-col justify-between space-y-4">
                  <div>
                    <h3 className="font-bold text-base text-foreground">{item.title}</h3>
                    <p className="text-xs font-semibold text-primary mt-0.5">{item.subtitle}</p>
                    <p className="text-xs text-muted-foreground mt-2 italic line-clamp-2">
                      &ldquo;{item.promptPreview}&rdquo;
                    </p>
                  </div>
                  <Button size="sm" variant="outline" className="w-full gap-1.5 text-xs font-semibold" asChild>
                    <Link href={item.href}>
                      <Play className="h-3.5 w-3.5 fill-primary text-primary" /> Try In AI Video Studio
                    </Link>
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer with Direct Auth Links */}
      <footer className="relative z-10 border-t border-border/80 bg-background/90 py-10">
        <div className="container mx-auto flex flex-col items-center justify-between gap-6 px-4 text-center sm:flex-row sm:text-left">
          <div>
            <Logo />
            <p className="mt-2 text-xs text-muted-foreground">
              Repurpose.ai &mdash; Realistic AI Video, 8K Images & Multi-Platform Repurposing.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-4 text-xs text-muted-foreground font-medium">
            {isLoggedIn ? (
              <>
                <Link href="/profile" className="text-primary font-semibold hover:underline">Profile</Link>
                <Link href="/dashboard" className="hover:text-foreground transition-colors">Dashboard</Link>
              </>
            ) : (
              <>
                <Link href="/login" className="text-primary font-semibold hover:underline">Log In</Link>
                <Link href="/register" className="text-primary font-semibold hover:underline">Sign Up Free</Link>
                <Link href="/dashboard" className="hover:text-foreground transition-colors">Dashboard</Link>
              </>
            )}
            <Link href="/ai-video" className="hover:text-foreground transition-colors">AI Video</Link>
            <Link href="/video-editor" className="hover:text-foreground transition-colors">AI Video Editor</Link>
            <Link href="/ai-image" className="hover:text-foreground transition-colors">AI Image</Link>
            <Link href="/upload" className="hover:text-foreground transition-colors">Shorts Clipper</Link>
            <Link href="/templates" className="hover:text-foreground transition-colors">Templates</Link>
            <Link href="/library" className="hover:text-foreground transition-colors">Library</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
