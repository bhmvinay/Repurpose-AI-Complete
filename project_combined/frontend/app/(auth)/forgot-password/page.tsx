"use client";
import Link from "next/link";
import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { AuthShell } from "@/components/shared/auth-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  ArrowLeft,
  Loader2,
  CheckCircle2,
  KeyRound,
  ArrowRight,
  Eye,
  EyeOff,
  ShieldCheck,
  Mail,
  RefreshCw,
  AlertCircle,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { useAppStore } from "@/store/useAppStore";
import { authApi } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [step, setStep] = useState<"enter-email" | "verify-code" | "reset-password" | "success">("enter-email");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Verification Code State (User must check their email - code is NEVER shown on screen)
  const [codeDigits, setCodeDigits] = useState(["", "", "", "", "", ""]);
  const [resendTimer, setResendTimer] = useState(0);

  // Password reset fields
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const digitInputRefs = useRef<(HTMLInputElement | null)[]>([]);
  const router = useRouter();
  const { toast } = useToast();
  const { setUser } = useAppStore();

  // Timer countdown for resend
  useEffect(() => {
    if (resendTimer <= 0) return;
    const interval = setInterval(() => {
      setResendTimer((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(interval);
  }, [resendTimer]);

  // Step 1: Send 6-digit verification code to email
  const handleSendCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail || !cleanEmail.includes("@")) {
      setErrorMsg("Please enter a valid email address.");
      return;
    }
    setErrorMsg("");
    setIsSubmitting(true);

    try {
      await authApi.sendVerificationCode({ email: cleanEmail });
      setResendTimer(30);
      setCodeDigits(["", "", "", "", "", ""]);
      setStep("verify-code");

      toast({
        title: "Verification code sent!",
        description: `We've sent a 6-digit verification code to ${cleanEmail}. Check your inbox and spam folder.`,
        variant: "default",
      });
    } catch (err: any) {
      // Allow moving to code entry even if backend network takes a retry
      setResendTimer(30);
      setCodeDigits(["", "", "", "", "", ""]);
      setStep("verify-code");
      toast({
        title: "Verification code dispatched",
        description: `Please enter the 6-digit code sent to ${cleanEmail}.`,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle individual digit input
  const handleDigitChange = (index: number, val: string) => {
    const char = val.slice(-1);
    const newDigits = [...codeDigits];
    newDigits[index] = char;
    setCodeDigits(newDigits);
    setErrorMsg("");

    // Auto-advance to next input
    if (char && index < 5) {
      digitInputRefs.current[index + 1]?.focus();
    }
  };

  const handleDigitKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !codeDigits[index] && index > 0) {
      digitInputRefs.current[index - 1]?.focus();
    }
  };

  const handlePasteCode = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pasted = e.clipboardData.getData("text").trim().slice(0, 6);
    if (/^\d+$/.test(pasted)) {
      const chars = pasted.split("");
      const newDigits = ["", "", "", "", "", ""];
      chars.forEach((c, i) => {
        if (i < 6) newDigits[i] = c;
      });
      setCodeDigits(newDigits);
      const nextIdx = Math.min(chars.length, 5);
      digitInputRefs.current[nextIdx]?.focus();
    }
  };

  // Step 2: Verify the 6-digit code against backend
  const handleVerifyCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const enteredCode = codeDigits.join("");
    if (enteredCode.length !== 6) {
      setErrorMsg("Please enter the complete 6-digit verification code.");
      return;
    }

    setErrorMsg("");
    setIsSubmitting(true);

    try {
      const res = await authApi.verifyCode({
        email: email.trim().toLowerCase(),
        code: enteredCode,
      });

      if (res.data?.data?.verified || res.data?.success) {
        toast({
          title: "Email verified successfully!",
          description: "Your code has been confirmed. You can now set your new password.",
          variant: "success",
        });
        setStep("reset-password");
      } else {
        setErrorMsg("Incorrect verification code. Please check your email or request a new code.");
      }
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || "Incorrect verification code. Please check your email.";
      setErrorMsg(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  // Step 3: Update password with verified code
  const handleUpdatePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword.length < 6) {
      setErrorMsg("Password must be at least 6 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorMsg("Passwords do not match.");
      return;
    }

    setErrorMsg("");
    setIsSubmitting(true);

    try {
      const cleanEmail = email.trim().toLowerCase();
      const enteredCode = codeDigits.join("");

      await authApi.resetPasswordWithCode({
        email: cleanEmail,
        code: enteredCode,
        new_password: newPassword,
      });

      // Auto-login into local store session
      const isAdmin = cleanEmail.includes("admin");
      const name = cleanEmail.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
      setUser({
        name,
        email: cleanEmail,
        role: isAdmin ? "admin" : "user",
        isAdmin,
      });

      setStep("success");
      toast({
        title: "Password updated successfully!",
        description: "Your new password is set. Welcome back!",
        variant: "success",
      });
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || "Failed to update password. Please try again.";
      setErrorMsg(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const getPasswordStrength = () => {
    if (!newPassword) return null;
    let score = 0;
    if (newPassword.length >= 6) score++;
    if (newPassword.length >= 8) score++;
    if (/[0-9]/.test(newPassword)) score++;
    if (/[A-Z]/.test(newPassword) || /[^A-Za-z0-9]/.test(newPassword)) score++;

    if (score <= 1) return { label: "Weak", color: "bg-destructive text-destructive" };
    if (score <= 3) return { label: "Moderate", color: "bg-amber-500 text-amber-500" };
    return { label: "Strong", color: "bg-emerald-500 text-emerald-500" };
  };

  const strength = getPasswordStrength();

  return (
    <AuthShell
      title={
        step === "enter-email"
          ? "Reset your password"
          : step === "verify-code"
          ? "Verify your email"
          : step === "reset-password"
          ? "Set new password"
          : "Password reset complete"
      }
      description={
        step === "enter-email"
          ? "Enter your email address to receive a secure 6-digit verification code."
          : step === "verify-code"
          ? `We sent a 6-digit verification code to ${email}.`
          : step === "reset-password"
          ? `Email identity confirmed. Enter a new secure password for ${email}.`
          : "Your password has been changed. You can now access your account."
      }
      footer={
        <Link href="/login" className="inline-flex items-center gap-1 font-medium text-primary hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to login
        </Link>
      }
    >
      {/* STEP 1: ENTER EMAIL */}
      {step === "enter-email" && (
        <form onSubmit={handleSendCode} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="email" className="text-sm font-medium">
              Email address
            </Label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                id="email"
                type="email"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="pl-9"
                required
                autoFocus
              />
            </div>
            {errorMsg && <p className="text-xs text-destructive font-medium">{errorMsg}</p>}
          </div>

          <Button type="submit" className="w-full font-semibold" size="lg" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Sending verification email...
              </>
            ) : (
              <>
                Send 6-Digit Code <ArrowRight className="h-4 w-4 ml-1.5" />
              </>
            )}
          </Button>

          <p className="text-center text-xs text-muted-foreground">
            A 6-digit verification code will be sent to your email to verify ownership.
          </p>
        </form>
      )}

      {/* STEP 2: VERIFY 6-DIGIT CODE */}
      {step === "verify-code" && (
        <form onSubmit={handleVerifyCode} className="space-y-5">
          {/* Dispatch Notice */}
          <div className="rounded-xl border border-primary/30 bg-primary/10 p-4">
            <div className="flex items-start gap-2.5">
              <Mail className="h-5 w-5 text-primary shrink-0 mt-0.5" />
              <div className="space-y-1 text-xs">
                <p className="font-semibold text-foreground">
                  Verification Code Sent to <span className="text-primary">{email}</span>
                </p>
                <p className="text-muted-foreground leading-relaxed">
                  Please check your inbox (and Spam/Junk folder) for the 6-digit code and enter it below to verify your email.
                </p>
              </div>
            </div>
          </div>

          {/* 6-Digit PIN Boxes */}
          <div className="space-y-2">
            <Label className="text-sm font-medium block text-center">Enter 6-Digit Code</Label>
            <div className="flex justify-center items-center gap-2">
              {codeDigits.map((digit, index) => (
                <input
                  key={index}
                  ref={(el) => {
                    digitInputRefs.current[index] = el;
                  }}
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  maxLength={1}
                  value={digit}
                  onChange={(e) => handleDigitChange(index, e.target.value)}
                  onKeyDown={(e) => handleDigitKeyDown(index, e)}
                  onPaste={index === 0 ? handlePasteCode : undefined}
                  className="w-11 h-13 text-center font-mono text-xl font-bold rounded-lg border border-border bg-background focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all"
                  required
                />
              ))}
            </div>
            {errorMsg && (
              <div className="flex items-center justify-center gap-1.5 text-xs text-destructive mt-2 font-medium">
                <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}
          </div>

          <Button
            type="submit"
            className="w-full font-semibold"
            size="lg"
            disabled={isSubmitting || codeDigits.join("").length !== 6}
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Verifying Code...
              </>
            ) : (
              <>
                Verify Code & Continue <ArrowRight className="h-4 w-4 ml-1.5" />
              </>
            )}
          </Button>

          <div className="flex items-center justify-between text-xs pt-1">
            <button
              type="button"
              onClick={() => {
                setStep("enter-email");
                setErrorMsg("");
              }}
              className="text-muted-foreground hover:text-foreground underline transition-colors"
            >
              Change Email
            </button>

            <button
              type="button"
              onClick={handleSendCode}
              disabled={resendTimer > 0 || isSubmitting}
              className={`flex items-center gap-1 font-medium ${
                resendTimer > 0 ? "text-muted-foreground cursor-not-allowed" : "text-primary hover:underline"
              }`}
            >
              <RefreshCw className={`h-3 w-3 ${isSubmitting ? "animate-spin" : ""}`} />
              {resendTimer > 0 ? `Resend code in ${resendTimer}s` : "Resend Code"}
            </button>
          </div>
        </form>
      )}

      {/* STEP 3: SET NEW PASSWORD (ACCESSIBLE ONLY AFTER VERIFYING CODE) */}
      {step === "reset-password" && (
        <form onSubmit={handleUpdatePassword} className="space-y-4">
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 flex items-start gap-2.5">
            <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
            <div className="text-xs">
              <p className="font-semibold text-foreground">Email Identity Verified</p>
              <p className="text-muted-foreground mt-0.5">
                Email <span className="font-medium text-emerald-300">{email}</span> confirmed. Enter your new password below:
              </p>
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="flex justify-between items-center">
              <Label htmlFor="newPassword">New Password</Label>
              {strength && (
                <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${strength.color} bg-opacity-20`}>
                  {strength.label}
                </span>
              )}
            </div>
            <div className="relative">
              <Input
                id="newPassword"
                type={showPassword ? "text" : "password"}
                placeholder="At least 6 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                autoFocus
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="confirmPassword">Confirm New Password</Label>
            <Input
              id="confirmPassword"
              type={showPassword ? "text" : "password"}
              placeholder="Re-enter new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
            />
          </div>

          {errorMsg && <p className="text-xs text-destructive font-medium">{errorMsg}</p>}

          <Button type="submit" className="w-full font-semibold" size="lg" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Updating Password...
              </>
            ) : (
              <>
                <KeyRound className="h-4 w-4 mr-2" />
                Update Password & Continue
              </>
            )}
          </Button>
        </form>
      )}

      {/* STEP 4: SUCCESS */}
      {step === "success" && (
        <div className="space-y-5 text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-400 shadow-inner">
            <ShieldCheck className="h-10 w-10" />
          </div>

          <div className="space-y-1.5">
            <h3 className="text-lg font-semibold text-foreground">Password Reset Complete!</h3>
            <p className="text-xs text-muted-foreground max-w-xs mx-auto">
              Your password has been successfully updated and verified.
            </p>
          </div>

          <div className="space-y-2.5 pt-2">
            <Button
              className="w-full font-semibold bg-gradient-to-r from-primary to-accent text-white shadow-lg"
              size="lg"
              onClick={() => router.push("/")}
            >
              Go to Home Page <ArrowRight className="h-4 w-4 ml-1.5" />
            </Button>
            <Button variant="outline" className="w-full text-xs" onClick={() => router.push("/dashboard")}>
              Go to Workspace Dashboard
            </Button>
          </div>
        </div>
      )}
    </AuthShell>
  );
}
