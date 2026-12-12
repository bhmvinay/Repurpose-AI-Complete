"use client";
import { useState, useEffect } from "react";
import { useToast } from "@/hooks/use-toast";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import {
  Camera,
  Youtube,
  Instagram,
  Twitter,
  Linkedin,
  Video,
  Link2,
  CheckCircle2,
  Loader2,
  Unlink,
  ExternalLink,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { useAppStore, ConnectedPlatform } from "@/store/useAppStore";

export default function ProfilePage() {
  const { user, setUser, metrics, connectedPlatforms, connectPlatform, disconnectPlatform } = useAppStore();
  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);
  const [bio, setBio] = useState("Content creator focused on productivity & AI video repurposing.");
  const { toast } = useToast();

  // Active platform connection modal state
  const [connectingPlatform, setConnectingPlatform] = useState<ConnectedPlatform | null>(null);
  const [handleInput, setHandleInput] = useState("");
  const [isAuthorizing, setIsAuthorizing] = useState(false);

  useEffect(() => {
    setName(user.name);
    setEmail(user.email);
  }, [user]);

  const handleSave = () => {
    setUser({ name, email });
    toast({
      title: "Profile updated",
      description: `Saved changes for ${name}`,
      variant: "success",
    });
  };

  // Open connect modal with default suggested handle
  const handleOpenConnect = (platform: ConnectedPlatform) => {
    const fallbackHandle = `@${(name || "creator").toLowerCase().replace(/[^a-z0-9]/g, "")}_${platform.id}`;
    setHandleInput(platform.handle || fallbackHandle);
    setConnectingPlatform(platform);
  };

  // Simulate OAuth connection with live feedback
  const handleConfirmConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!connectingPlatform) return;

    setIsAuthorizing(true);
    await new Promise((r) => setTimeout(r, 700));

    const finalHandle = handleInput.trim() || `@${(name || "creator").toLowerCase()}`;
    connectPlatform(connectingPlatform.id, finalHandle);

    setIsAuthorizing(false);
    toast({
      title: `Connected to ${connectingPlatform.name}!`,
      description: `Account linked as ${finalHandle}. Ready to publish clips & reels.`,
      variant: "success",
    });
    setConnectingPlatform(null);
  };

  const handleDisconnect = (platform: ConnectedPlatform) => {
    disconnectPlatform(platform.id);
    toast({
      title: `Disconnected from ${platform.name}`,
      description: "Account link has been safely removed.",
    });
  };

  // Calculate dynamic follower reach based on connected platforms
  const calculateFollowers = () => {
    const connected = connectedPlatforms.filter((p) => p.connected);
    if (connected.length === 0) return "0";
    let sumK = 0;
    connected.forEach((p) => {
      const num = parseFloat((p.followers || "0").replace(/[^0-9.]/g, ""));
      sumK += isNaN(num) ? 5 : num;
    });
    return `${sumK.toFixed(1)}K`;
  };

  const getPlatformIcon = (id: string) => {
    switch (id) {
      case "youtube":
        return <Youtube className="h-5 w-5 text-red-500" />;
      case "instagram":
        return <Instagram className="h-5 w-5 text-pink-500" />;
      case "twitter":
        return <Twitter className="h-5 w-5 text-sky-400" />;
      case "linkedin":
        return <Linkedin className="h-5 w-5 text-blue-500" />;
      case "tiktok":
      default:
        return <Video className="h-5 w-5 text-purple-400" />;
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Account"
        title="Profile & Connected Channels"
        description="Manage your creator identity, publishing permissions, and connected social channels."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Profile Summary Card */}
        <Card className="lg:col-span-1 h-fit border-border/60 shadow-md">
          <CardContent className="flex flex-col items-center gap-4 p-8 text-center">
            <div className="relative">
              <Avatar className="h-24 w-24 text-2xl ring-2 ring-primary/30">
                <AvatarFallback className="bg-primary/20 text-primary font-bold">
                  {(user.name || "User")
                    .split(" ")
                    .map((n) => n[0])
                    .join("")}
                </AvatarFallback>
              </Avatar>
              <button
                type="button"
                className="absolute bottom-0 right-0 flex h-8 w-8 items-center justify-center rounded-full bg-primary text-white shadow-lg hover:scale-105 transition-transform"
                title="Update avatar"
              >
                <Camera className="h-4 w-4" />
              </button>
            </div>

            <div>
              <p className="font-display text-xl font-bold">{user.name}</p>
              <p className="text-sm text-muted-foreground">{user.email}</p>
            </div>

            <Badge variant="gradient" className="px-3 py-1 font-semibold text-xs tracking-wider">
              {user.role ? user.role.toUpperCase() : "CREATOR"}
            </Badge>

            {/* Dynamic Activity and Follower Stats */}
            <div className="grid w-full grid-cols-3 gap-2 border-t border-border/60 pt-4 text-center">
              <div>
                <p className="font-display text-lg font-bold text-foreground">
                  {metrics.contentGenerated.toLocaleString()}
                </p>
                <p className="text-xs text-muted-foreground">Content</p>
              </div>
              <div>
                <p className="font-display text-lg font-bold text-foreground">
                  {metrics.videosGenerated.toLocaleString()}
                </p>
                <p className="text-xs text-muted-foreground">Videos</p>
              </div>
              <div>
                <p className="font-display text-lg font-bold text-primary">{calculateFollowers()}</p>
                <p className="text-xs text-muted-foreground">Reach</p>
              </div>
            </div>

            <div className="w-full pt-2">
              <div className="rounded-xl border border-primary/20 bg-primary/5 p-3 text-xs flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0" />
                <span className="text-left text-muted-foreground">
                  {connectedPlatforms.filter((p) => p.connected).length} platforms linked & verified
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {/* Personal Information Card */}
          <Card className="border-border/60 shadow-sm">
            <CardHeader>
              <CardTitle>Personal information</CardTitle>
              <CardDescription>Update your creator profile details</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="name">Full name</Label>
                  <Input id="name" value={name} onChange={(e) => setName(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="email">Email</Label>
                  <Input id="email" value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="bio">Bio</Label>
                <Textarea
                  id="bio"
                  rows={3}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  placeholder="Tell your audience what content you create..."
                />
              </div>
              <Button onClick={handleSave} className="font-semibold">
                Save changes
              </Button>
            </CardContent>
          </Card>

          {/* Functional Connected Platforms Card */}
          <Card className="border-border/60 shadow-sm">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle className="text-lg">Connected platforms</CardTitle>
                <CardDescription>Click Connect to authorize channels for 1-click video publishing</CardDescription>
              </div>
              <Badge variant="outline" className="text-xs">
                {connectedPlatforms.filter((p) => p.connected).length} / {connectedPlatforms.length} Active
              </Badge>
            </CardHeader>

            <CardContent className="space-y-3">
              {connectedPlatforms.map((p) => (
                <div
                  key={p.id}
                  className={`flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border p-4 transition-colors ${
                    p.connected
                      ? "border-emerald-500/30 bg-emerald-500/5"
                      : "border-border/60 bg-muted/15 hover:bg-muted/30"
                  }`}
                >
                  <div className="flex items-center gap-3.5">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-background border border-border/70 shadow-sm shrink-0">
                      {getPlatformIcon(p.id)}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-sm text-foreground">{p.name}</span>
                        {p.connected && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                            <CheckCircle2 className="h-3 w-3" /> Connected
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {p.connected ? (
                          <span className="text-foreground font-mono font-medium">
                            {p.handle} &bull; <span className="text-muted-foreground">{p.followers} audience</span>
                          </span>
                        ) : (
                          "Not linked &mdash; connect to auto-publish shorts & posts"
                        )}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {p.connected ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDisconnect(p)}
                        className="text-xs text-destructive hover:bg-destructive/10 hover:text-destructive border-border/60"
                      >
                        <Unlink className="h-3.5 w-3.5 mr-1" /> Disconnect
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        onClick={() => handleOpenConnect(p)}
                        className="text-xs font-semibold bg-gradient-to-r from-primary to-accent hover:opacity-95 text-white shadow-sm"
                      >
                        <Link2 className="h-3.5 w-3.5 mr-1" /> Connect {p.name}
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* OAuth Connection Modal */}
      {connectingPlatform && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm p-4 animate-in fade-in duration-150">
          <div className="relative w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-2xl space-y-5">
            <button
              type="button"
              onClick={() => setConnectingPlatform(null)}
              className="absolute right-4 top-4 text-muted-foreground hover:text-foreground"
            >
              <X className="h-5 w-5" />
            </button>

            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 border border-primary/20">
                {getPlatformIcon(connectingPlatform.id)}
              </div>
              <div>
                <h3 className="font-display font-bold text-lg">Connect {connectingPlatform.name}</h3>
                <p className="text-xs text-muted-foreground">Authorize account permissions for Repurpose AI</p>
              </div>
            </div>

            <form onSubmit={handleConfirmConnect} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="channelHandle" className="text-xs font-medium">
                  {connectingPlatform.name} Channel / Account Handle
                </Label>
                <Input
                  id="channelHandle"
                  value={handleInput}
                  onChange={(e) => setHandleInput(e.target.value)}
                  placeholder={`@your_${connectingPlatform.id}_handle`}
                  className="font-mono text-sm"
                  required
                  autoFocus
                />
                <p className="text-[11px] text-muted-foreground">
                  Grant Repurpose AI publishing access to post clips, reels, and descriptions directly.
                </p>
              </div>

              <div className="rounded-xl border border-border/60 bg-muted/20 p-3 text-xs space-y-1.5">
                <div className="flex items-center gap-1.5 text-foreground font-semibold">
                  <Sparkles className="h-3.5 w-3.5 text-primary" /> Permissions Requested:
                </div>
                <ul className="list-disc list-inside text-muted-foreground text-[11px] space-y-0.5">
                  <li>Upload & schedule reels and video shorts</li>
                  <li>Sync comments and analytics performance</li>
                </ul>
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setConnectingPlatform(null)}
                  disabled={isAuthorizing}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  size="sm"
                  disabled={isAuthorizing}
                  className="bg-gradient-to-r from-primary to-accent text-white font-semibold"
                >
                  {isAuthorizing ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin mr-1.5" />
                      Authorizing...
                    </>
                  ) : (
                    <>
                      <ExternalLink className="h-3.5 w-3.5 mr-1.5" />
                      Authorize & Connect
                    </>
                  )}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
