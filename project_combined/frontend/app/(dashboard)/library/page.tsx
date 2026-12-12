"use client";
import { useState } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Search,
  Grid3x3,
  List,
  Play,
  FileText,
  ImageIcon as ImgIcon,
  MoreVertical,
  Download,
  Share2,
  Trash2,
  Eye,
  X,
  Copy,
  Check,
  Plus,
  Clapperboard,
  Sparkles,
  Volume2,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/lib/utils";
import { useToast } from "@/hooks/use-toast";
import { useLibraryStore, LibraryItem } from "@/store/useLibraryStore";

const TYPE_FILTERS = ["All", "video", "image", "text", "audio"];

const TYPE_ICON: Record<string, any> = {
  video: Play,
  audio: Volume2,
  text: FileText,
  image: ImgIcon,
};

const STATUS_VARIANT: Record<string, any> = {
  completed: "success",
  processing: "warning",
  draft: "secondary",
  failed: "destructive",
};

export default function LibraryPage() {
  const { items, deleteItem, addItem } = useLibraryStore();
  const [view, setView] = useState<"grid" | "list">("grid");
  const [activeFilter, setActiveFilter] = useState("All");
  const [query, setQuery] = useState("");
  const [selectedItem, setSelectedItem] = useState<LibraryItem | null>(null);
  const [copied, setCopied] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newType, setNewType] = useState<"video" | "image" | "text" | "audio">("text");
  const [newContent, setNewContent] = useState("");
  const [newPlatform, setNewPlatform] = useState("Instagram");
  const { toast } = useToast();

  const filtered = items.filter((i) => {
    const matchesFilter = activeFilter === "All" || i.type === activeFilter;
    const matchesQuery =
      i.title.toLowerCase().includes(query.toLowerCase()) ||
      i.platform.toLowerCase().includes(query.toLowerCase()) ||
      (i.content && i.content.toLowerCase().includes(query.toLowerCase()));
    return matchesFilter && matchesQuery;
  });

  const handleCopy = (text?: string) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    toast({ title: "Copied to clipboard", variant: "success" });
  };

  const handleDownload = (item: LibraryItem) => {
    toast({ title: `Downloading "${item.title}"...`, variant: "success" });
    if (item.type === "text" || !item.previewUrl) {
      const blob = new Blob([item.content || item.title], { type: "text/plain" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${item.title.toLowerCase().replace(/\s+/g, "_")}.txt`;
      a.click();
      URL.revokeObjectURL(url);
    } else {
      const a = document.createElement("a");
      a.href = item.previewUrl;
      a.download = `${item.title.toLowerCase().replace(/\s+/g, "_")}.${
        item.type === "video" ? "mp4" : "jpg"
      }`;
      a.target = "_blank";
      a.click();
    }
  };

  const handleCreateAsset = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;

    addItem({
      title: newTitle.trim(),
      type: newType,
      platform: newPlatform,
      status: "completed",
      content: newContent.trim() || `Generated asset for ${newPlatform}`,
      gradient:
        newType === "video"
          ? "from-pink-500 to-purple-500"
          : newType === "image"
          ? "from-amber-500 to-orange-500"
          : "from-sky-400 to-blue-500",
    });

    setNewTitle("");
    setNewContent("");
    setShowAddModal(false);
    toast({ title: "Asset added to library", variant: "success" });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Content Library"
          title="Your content library"
          description="Every piece of content you've uploaded, generated, and repurposed, in one place."
        />
        <Button onClick={() => setShowAddModal(true)} className="gap-1.5 font-semibold text-xs">
          <Plus className="h-4 w-4" /> Add to Library
        </Button>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-1.5">
          {TYPE_FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setActiveFilter(f)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-xs font-medium capitalize transition-colors",
                activeFilter === f
                  ? "border-primary bg-primary text-white"
                  : "border-border text-muted-foreground hover:bg-secondary hover:text-foreground"
              )}
            >
              {f === "All" ? "All Formats" : f + "s"}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search assets, topics..."
              className="h-9 pl-9 text-xs"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-1 rounded-lg border border-border p-1">
            <button
              onClick={() => setView("grid")}
              className={cn("rounded-md p-1.5 transition", view === "grid" && "bg-secondary text-foreground")}
              aria-label="Grid view"
            >
              <Grid3x3 className="h-4 w-4" />
            </button>
            <button
              onClick={() => setView("list")}
              className={cn("rounded-md p-1.5 transition", view === "list" && "bg-secondary text-foreground")}
              aria-label="List view"
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {filtered.length === 0 && (
        <Card className="border-border">
          <CardContent className="flex flex-col items-center justify-center py-16 text-center text-muted-foreground">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-secondary mb-3">
              <Search className="h-6 w-6 text-muted-foreground/60" />
            </div>
            <p className="font-semibold text-foreground">No assets found</p>
            <p className="text-xs max-w-sm mt-1">Try another search keyword or switch filter.</p>
          </CardContent>
        </Card>
      )}

      {/* Grid or List Display */}
      <div className={cn(view === "grid" ? "grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3" : "space-y-3")}>
        {filtered.map((item) => {
          const Icon = TYPE_ICON[item.type] || FileText;
          return view === "grid" ? (
            <Card
              key={item.id}
              className="card-hover group cursor-pointer overflow-hidden border-border transition hover:border-primary/50"
              onClick={() => setSelectedItem(item)}
            >
              <div className={cn("relative flex h-40 items-center justify-center bg-gradient-to-br p-4", item.gradient)}>
                {item.previewUrl ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={item.previewUrl} alt={item.title} className="h-full w-full object-cover rounded-md opacity-80" />
                ) : (
                  <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-black/30 backdrop-blur-sm text-white shadow-lg">
                    <Icon className="h-7 w-7" />
                  </div>
                )}
                <Badge
                  variant={STATUS_VARIANT[item.status]}
                  className="absolute right-3 top-3 bg-black/60 text-white backdrop-blur-sm uppercase text-[10px]"
                >
                  {item.status}
                </Badge>
                {item.duration && (
                  <span className="absolute bottom-3 right-3 rounded bg-black/70 px-2 py-0.5 text-[10px] font-mono text-white">
                    {item.duration}
                  </span>
                )}
              </div>
              <CardContent className="p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold text-foreground group-hover:text-primary transition-colors">
                      {item.title}
                    </p>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {item.platform} &middot; {item.date}
                    </p>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger
                      onClick={(e) => e.stopPropagation()}
                      className="rounded p-1 hover:bg-secondary"
                    >
                      <MoreVertical className="h-4 w-4 text-muted-foreground" />
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" onClick={(e) => e.stopPropagation()}>
                      <DropdownMenuItem onClick={() => setSelectedItem(item)}>
                        <Eye className="h-4 w-4" /> Open Preview
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => handleDownload(item)}>
                        <Download className="h-4 w-4" /> Download
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        className="text-destructive focus:text-destructive"
                        onClick={() => {
                          deleteItem(item.id);
                          toast({ title: "Asset deleted", variant: "default" });
                        }}
                      >
                        <Trash2 className="h-4 w-4" /> Delete
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </CardContent>
            </Card>
          ) : (
            <Card
              key={item.id}
              className="cursor-pointer border-border transition hover:bg-secondary/30"
              onClick={() => setSelectedItem(item)}
            >
              <CardContent className="flex items-center gap-4 p-4">
                <div
                  className={cn(
                    "flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-sm",
                    item.gradient
                  )}
                >
                  <Icon className="h-6 w-6" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold text-foreground">{item.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {item.platform} &middot; {item.type.toUpperCase()} &middot; {item.date}
                  </p>
                </div>
                <Badge variant={STATUS_VARIANT[item.status]}>{item.status}</Badge>
                <Button
                  variant="outline"
                  size="sm"
                  className="h-8 text-xs gap-1.5"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedItem(item);
                  }}
                >
                  <Eye className="h-3.5 w-3.5" /> View
                </Button>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Asset Viewer & Player Modal */}
      {selectedItem && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-md"
          onClick={() => setSelectedItem(null)}
        >
          <div
            className="relative w-full max-w-2xl overflow-hidden rounded-2xl border border-border bg-card shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between border-b border-border p-4 bg-secondary/30">
              <div className="flex items-center gap-2.5">
                <div
                  className={cn(
                    "flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br text-white",
                    selectedItem.gradient
                  )}
                >
                  {(() => {
                    const Icon = TYPE_ICON[selectedItem.type] || FileText;
                    return <Icon className="h-4 w-4" />;
                  })()}
                </div>
                <div>
                  <p className="font-semibold text-sm text-foreground">{selectedItem.title}</p>
                  <p className="text-[11px] text-muted-foreground">
                    {selectedItem.platform} &middot; {selectedItem.type.toUpperCase()}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setSelectedItem(null)}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-secondary hover:text-foreground"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-5 space-y-4 max-h-[75vh] overflow-y-auto">
              {/* Media Preview Stage */}
              {selectedItem.previewUrl && (
                <div className="relative overflow-hidden rounded-xl border border-border bg-black aspect-video flex items-center justify-center">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={selectedItem.previewUrl}
                    alt={selectedItem.title}
                    className="h-full w-full object-contain"
                  />
                  {selectedItem.type === "video" && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/30">
                      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary text-white shadow-xl">
                        <Play className="h-7 w-7 fill-white translate-x-0.5" />
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Text / Transcript Content */}
              {selectedItem.content && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                      Content / Script Details
                    </span>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-7 text-xs gap-1"
                      onClick={() => handleCopy(selectedItem.content)}
                    >
                      {copied ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                      {copied ? "Copied" : "Copy"}
                    </Button>
                  </div>
                  <div className="rounded-xl border border-border bg-secondary/30 p-4 font-mono text-xs whitespace-pre-wrap leading-relaxed text-foreground">
                    {selectedItem.content}
                  </div>
                </div>
              )}

              {selectedItem.tags && selectedItem.tags.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-2">
                  {selectedItem.tags.map((t) => (
                    <Badge key={t} variant="secondary" className="text-xs">
                      #{t}
                    </Badge>
                  ))}
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="flex items-center justify-between border-t border-border p-4 bg-secondary/20">
              <Button
                variant="destructive"
                size="sm"
                className="gap-1.5 text-xs"
                onClick={() => {
                  deleteItem(selectedItem.id);
                  setSelectedItem(null);
                  toast({ title: "Asset deleted from library", variant: "default" });
                }}
              >
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </Button>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1.5 text-xs"
                  onClick={() => {
                    handleCopy(selectedItem.content || selectedItem.title);
                  }}
                >
                  <Copy className="h-3.5 w-3.5" /> Copy Text
                </Button>
                <Button
                  size="sm"
                  className="gap-1.5 text-xs font-semibold"
                  onClick={() => handleDownload(selectedItem)}
                >
                  <Download className="h-3.5 w-3.5" /> Download Asset
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Add New Asset Modal */}
      {showAddModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
          onClick={() => setShowAddModal(false)}
        >
          <div
            className="relative w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-3">
              <h3 className="font-bold text-base text-foreground">Add Asset to Library</h3>
              <button onClick={() => setShowAddModal(false)} className="rounded-lg p-1 text-muted-foreground hover:bg-secondary">
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleCreateAsset} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-muted-foreground">Asset Title</label>
                <Input
                  placeholder="e.g. 5 AI Productivity Tools Reel"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">Type</label>
                  <select
                    className="w-full h-9 rounded-lg border border-border bg-secondary/50 px-3 text-xs text-foreground"
                    value={newType}
                    onChange={(e) => setNewType(e.target.value as any)}
                  >
                    <option value="text">Text / Post</option>
                    <option value="video">Video</option>
                    <option value="image">Image</option>
                    <option value="audio">Audio</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">Platform</label>
                  <select
                    className="w-full h-9 rounded-lg border border-border bg-secondary/50 px-3 text-xs text-foreground"
                    value={newPlatform}
                    onChange={(e) => setNewPlatform(e.target.value)}
                  >
                    <option value="Instagram">Instagram</option>
                    <option value="YouTube">YouTube</option>
                    <option value="TikTok">TikTok</option>
                    <option value="Twitter">Twitter / X</option>
                    <option value="LinkedIn">LinkedIn</option>
                    <option value="Podcast">Podcast</option>
                  </select>
                </div>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-muted-foreground">Content / Script</label>
                <textarea
                  rows={4}
                  className="w-full rounded-lg border border-border bg-secondary/50 p-3 text-xs text-foreground"
                  placeholder="Paste or write the text content here..."
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setShowAddModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" className="font-semibold">
                  Save to Library
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
