"use client";
import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useRouter } from "next/navigation";
import { AuthShell } from "@/components/shared/auth-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Eye, EyeOff, Loader2, Check } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";
import { useAppStore } from "@/store/useAppStore";

const schema = z.object({
  name: z.string().min(2, "Enter your full name"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "At least 8 characters"),
});
type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const [showPassword, setShowPassword] = useState(false);
  const router = useRouter();
  const { toast } = useToast();
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<FormValues>({ resolver: zodResolver(schema) });
  const password = watch("password") || "";
  const rules = [
    { label: "8+ characters", pass: password.length >= 8 },
    { label: "1 number", pass: /\d/.test(password) },
    { label: "1 uppercase letter", pass: /[A-Z]/.test(password) },
  ];

  const { setUser, addRegisteredUser } = useAppStore();

  const onSubmit = async (data: FormValues) => {
    await new Promise((r) => setTimeout(r, 600));
    const newUser = {
      id: String(Date.now()),
      name: data.name,
      email: data.email,
      role: "user" as const,
      isAdmin: false,
      plan: "Pro",
      status: "Active" as const,
      joinedAt: "Today",
    };
    setUser(newUser);
    addRegisteredUser(newUser);
    toast({ title: "Account created", description: `Welcome to Repurpose, ${data.name.split(" ")[0]}!`, variant: "success" });
    router.push("/dashboard");
  };

  return (
    <AuthShell
      title="Create your account"
      description="Start turning one upload into every format your audience needs."
      footer={<>Already have an account? <Link href="/login" className="font-medium text-primary hover:underline">Log in</Link></>}
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div className="space-y-1.5">
          <Label htmlFor="name">Full name</Label>
          <Input id="name" placeholder="Jordan Lee" {...register("name")} />
          {errors.name && <p className="text-xs text-destructive">{errors.name.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" placeholder="you@example.com" {...register("email")} />
          {errors.email && <p className="text-xs text-destructive">{errors.email.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="password">Password</Label>
          <div className="relative">
            <Input id="password" type={showPassword ? "text" : "password"} placeholder="Create a password" {...register("password")} />
            <button type="button" onClick={() => setShowPassword((v) => !v)} className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground">
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          <div className="flex flex-wrap gap-3 pt-1">
            {rules.map((r) => (
              <span key={r.label} className={cn("flex items-center gap-1 text-xs", r.pass ? "text-success" : "text-muted-foreground")}>
                <Check className={cn("h-3 w-3", !r.pass && "opacity-30")} /> {r.label}
              </span>
            ))}
          </div>
        </div>
        <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />} Create account
        </Button>
        <p className="text-center text-xs text-muted-foreground">By continuing you agree to our Terms and Privacy Policy.</p>
      </form>
    </AuthShell>
  );
}
