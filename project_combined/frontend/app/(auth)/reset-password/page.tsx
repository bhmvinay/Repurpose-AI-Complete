"use client";
import Link from "next/link";
import { useState, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthShell } from "@/components/shared/auth-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ArrowLeft, Loader2, CheckCircle2, KeyRound, ArrowRight, Eye, EyeOff, ShieldCheck } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { useAppStore } from "@/store/useAppStore";
import { Suspense } from "react";

function ResetPasswordContent() {
  const searchParams = useSearchParams();
  const initialEmail = searchParams?.get("email") || "you@example.com";

  const [email, setEmail] = useState(initialEmail);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const router = useRouter();
  const { toast } = useToast();
  const { setUser } = useAppStore();

  useEffect(() => {
    const token = searchParams?.get("token");
    if (!token) {
      router.replace("/forgot-password");
    }
  }, [searchParams, router]);

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword.length < 6) {
      setErrorMsg("Password must be at least 6 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorMsg("Passwords do not match.");
      return;
    }

    setErrorMsg("");
    setIsSubmitting(true);
    await new Promise((r) => setTimeout(r, 600));
    setIsSubmitting(false);

    const isAdmin = email.toLowerCase().includes("admin");
    const name = email.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    setUser({
      name,
      email,
      role: isAdmin ? "admin" : "user",
      isAdmin,
    });

    setDone(true);
    toast({
      title: "Password reset complete!",
      description: "You are logged in with your new password.",
      variant: "success",
    });
  };

  return (
    <AuthShell
      title={done ? "Password Updated" : "Choose New Password"}
      description={done ? "Your password has been changed successfully." : "Enter your new credentials below."}
      footer={
        <Link href="/login" className="inline-flex items-center gap-1 font-medium text-primary hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to login
        </Link>
      }
    >
      {done ? (
        <div className="space-y-4 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-success/15 text-success shadow-inner">
            <ShieldCheck className="h-8 w-8" />
          </div>
          <p className="text-sm text-muted-foreground">You can now proceed to your workspace home page.</p>
          <Button
            className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white"
            size="lg"
            onClick={() => router.push("/")}
          >
            Go to Home Page <ArrowRight className="h-4 w-4 ml-1.5" />
          </Button>
        </div>
      ) : (
        <form onSubmit={handleUpdate} className="space-y-4">
          <div className="rounded-xl border border-success/30 bg-success/10 p-3.5 flex items-start gap-2.5">
            <CheckCircle2 className="h-5 w-5 text-success shrink-0 mt-0.5" />
            <div className="text-xs">
              <p className="font-semibold text-foreground">Verified Reset Session</p>
              <p className="text-muted-foreground mt-0.5">Account: {email}</p>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="newPassword">New Password</Label>
            <div className="relative">
              <Input
                id="newPassword"
                type={showPassword ? "text" : "password"}
                placeholder="At least 6 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="confirmPassword">Confirm Password</Label>
            <Input
              id="confirmPassword"
              type={showPassword ? "text" : "password"}
              placeholder="Confirm new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
            />
          </div>

          {errorMsg && <p className="text-xs text-destructive">{errorMsg}</p>}

          <Button type="submit" className="w-full font-semibold" size="lg" disabled={isSubmitting}>
            {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <KeyRound className="h-4 w-4" />}
            Save & Continue to Home
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<div className="flex min-h-screen items-center justify-center">Loading...</div>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
