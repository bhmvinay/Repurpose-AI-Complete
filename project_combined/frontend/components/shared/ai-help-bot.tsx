"use client";
import { useState, useRef, useEffect } from "react";
import {
  Sparkles,
  X,
  Send,
  Bot,
  Copy,
  Check,
  RotateCcw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { useToast } from "@/hooks/use-toast";
import { copilotApi } from "@/lib/api";
import { MarkdownMessage } from "@/components/shared/markdown-message";

interface Message {
  id: string;
  sender: "user" | "bot";
  text: string;
  timestamp: string;
}

const PRESET_QUESTIONS = [
  "✂️ How do I turn a lengthy video into Shorts & Reels?",
  "🔥 Give me 5 viral hooks for my video",
  "🎙️ How does the AI Video voice narration work?",
  "📋 How do I use the Content Templates?",
  "🚀 What is the fastest way to repurpose a podcast?",
];

export function AiHelpBot() {
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "m-welcome",
      sender: "bot",
      text: "👋 Hi! I'm your **Repurpose AI Copilot**.\n\nI can help you with:\n• **Video Editor** tools (multi-track timeline, trim, split, auto captions, AI voiceover)\n• **Idea Incubator & Repurposing** (scripts, hooks, cross-platform posts)\n• **AI Video Generation** (text-to-video with Replicate minimax/video-01)\n• **Real-Time Dashboard & Analytics** guidance\n\nWhat would you like to know or create today?",
      timestamp: "Just now",
    },
  ]);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const { toast } = useToast();

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isOpen]);

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
    toast({ title: "Copied answer to clipboard", variant: "success" });
  };

  const handleSend = async (textToSend?: string) => {
    const query = (textToSend || input).trim();
    if (!query) return;

    const userMsg: Message = {
      id: `msg-${Date.now()}`,
      sender: "user",
      text: query,
      timestamp: "Just now",
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsTyping(true);

    try {
      const historyPayload = messages.map((m) => ({
        sender: m.sender,
        text: m.text,
      }));

      const res = await copilotApi.chat(query, historyPayload);
      const responseData = res.data?.data;
      const botReply = responseData?.reply || "Unable to retrieve response from AI service.";

      const botMsg: Message = {
        id: `bot-${Date.now()}`,
        sender: "bot",
        text: botReply,
        timestamp: "Just now",
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      const errorDetail =
        err?.response?.data?.data?.reply ||
        err?.response?.data?.message ||
        err?.message ||
        "Could not communicate with the AI Copilot service.";

      const errorMsg: Message = {
        id: `bot-${Date.now()}`,
        sender: "bot",
        text: `**AI Copilot Notice:**\n\n${errorDetail}`,
        timestamp: "Just now",
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <>
      {/* Floating Trigger Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="fixed bottom-6 right-6 z-50 flex items-center gap-2.5 rounded-full bg-gradient-to-r from-primary via-accent to-pink-500 p-3.5 text-white shadow-2xl shadow-primary/40 transition-all hover:scale-105 active:scale-95 group"
          aria-label="Open AI Copilot"
        >
          <div className="relative">
            <Sparkles className="h-5 w-5 animate-pulse" />
            <span className="absolute -top-1 -right-1 h-2.5 w-2.5 rounded-full bg-success ring-2 ring-background" />
          </div>
          <span className="font-semibold text-xs tracking-wide pr-1 hidden sm:inline">
            Ask AI Copilot
          </span>
        </button>
      )}

      {/* Floating Chat Drawer / Window */}
      {isOpen && (
        <div className="fixed bottom-6 right-6 z-50 flex w-full max-w-sm sm:max-w-md flex-col overflow-hidden rounded-2xl border border-border bg-card/95 shadow-2xl backdrop-blur-xl transition-all animate-in fade-in slide-in-from-bottom-5">
          {/* Header */}
          <div className="flex items-center justify-between border-b border-border bg-secondary/40 p-3.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-accent text-white shadow-sm">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <p className="font-bold text-xs text-foreground flex items-center gap-1.5">
                  Repurpose AI Copilot
                </p>
                <p className="text-[10px] text-success flex items-center gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-success animate-ping" />
                  Online &middot; Ready to assist
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                onClick={() =>
                  setMessages([
                    {
                      id: "m-welcome",
                      sender: "bot",
                      text: "👋 Chat reset! How can I help you repurpose content or create viral shorts today?",
                      timestamp: "Just now",
                    },
                  ])
                }
                className="rounded-lg p-1 text-muted-foreground hover:bg-secondary hover:text-foreground"
                title="Reset conversation"
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={() => setIsOpen(false)}
                className="rounded-lg p-1 text-muted-foreground hover:bg-secondary hover:text-foreground"
                aria-label="Close chat"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Messages Thread */}
          <div className="flex-1 space-y-3.5 p-4 max-h-[380px] overflow-y-auto text-xs">
            {messages.map((m) => (
              <div
                key={m.id}
                className={cn(
                  "flex gap-2.5",
                  m.sender === "user" ? "justify-end" : "justify-start"
                )}
              >
                {m.sender === "bot" && (
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/15 text-primary">
                    <Sparkles className="h-3.5 w-3.5" />
                  </div>
                )}
                <div
                  className={cn(
                    "relative max-w-[85%] rounded-2xl p-3 leading-relaxed",
                    m.sender === "user"
                      ? "bg-primary text-white rounded-br-none shadow-md"
                      : "bg-secondary/70 text-foreground rounded-bl-none border border-border"
                  )}
                >
                  <MarkdownMessage content={m.text} />

                  {m.sender === "bot" && (
                    <div className="mt-2 flex items-center justify-between border-t border-border/40 pt-1.5 text-[10px] text-muted-foreground">
                      <span>{m.timestamp}</span>
                      <button
                        onClick={() => handleCopy(m.id, m.text)}
                        className="flex items-center gap-1 hover:text-foreground"
                      >
                        {copiedId === m.id ? (
                          <Check className="h-3 w-3 text-success" />
                        ) : (
                          <Copy className="h-3 w-3" />
                        )}
                        <span>{copiedId === m.id ? "Copied" : "Copy"}</span>
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {isTyping && (
              <div className="flex items-center gap-2 text-muted-foreground text-xs">
                <div className="flex h-6 w-6 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <Sparkles className="h-3 w-3 animate-spin" />
                </div>
                <span className="animate-pulse">Copilot is drafting response...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick Prompts Chips */}
          <div className="border-t border-border/60 bg-secondary/20 p-2 overflow-x-auto no-scrollbar flex gap-1.5">
            {PRESET_QUESTIONS.map((q) => (
              <button
                key={q}
                onClick={() => handleSend(q)}
                className="whitespace-nowrap rounded-full border border-border bg-card px-2.5 py-1 text-[10px] font-medium text-muted-foreground transition hover:border-primary hover:text-foreground"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Input Box */}
          <div className="border-t border-border p-3 bg-card flex items-center gap-2">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="Ask anything (e.g. viral hooks, shorts, templates)..."
              className="h-9 text-xs flex-1"
            />
            <Button
              size="sm"
              onClick={() => handleSend()}
              disabled={isTyping || !input.trim()}
              className="h-9 w-9 p-0 shrink-0"
            >
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </>
  );
}
