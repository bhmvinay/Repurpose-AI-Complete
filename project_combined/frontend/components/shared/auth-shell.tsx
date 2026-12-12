"use client";
import { motion } from "framer-motion";
import { Logo } from "@/components/shared/logo";
import { Waveform } from "@/components/shared/waveform";
import { ReactNode } from "react";
import { ThemeToggle } from "@/components/shared/theme-toggle";

export function AuthShell({
  title, description, children, footer,
}: { title: string; description: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden flex-col justify-between overflow-hidden bg-grad-brand p-12 text-white lg:flex">
        <div className="absolute inset-0 bg-black/10" />
        <div className="absolute -left-24 -top-24 h-72 w-72 animate-float rounded-full bg-white/10 blur-3xl" />
        <div className="absolute -bottom-32 -right-16 h-96 w-96 animate-float rounded-full bg-white/10 blur-3xl" style={{ animationDelay: "2s" }} />
        <Logo className="relative z-10 [&_span]:text-white" />
        <div className="relative z-10 space-y-8">
          <blockquote className="font-display text-3xl font-semibold leading-tight">
            &ldquo;One podcast upload turned into 14 pieces of content before lunch.&rdquo;
          </blockquote>
          <p className="text-white/70">— Every creator, eventually</p>
          <Waveform bars={30} className="h-10 opacity-80" />
        </div>
        <p className="relative z-10 text-sm text-white/60">Trusted by 40,000+ digital creators worldwide</p>
      </div>

      <div className="flex flex-col justify-center px-6 py-12 sm:px-12 lg:px-20">
        <div className="mb-8 flex items-center justify-between lg:hidden">
          <Logo />
          <ThemeToggle />
        </div>
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }} className="mx-auto w-full max-w-sm">
          <h1 className="font-display text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
          <p className="mt-2 text-sm text-muted-foreground">{description}</p>
          <div className="mt-8">{children}</div>
          {footer && <div className="mt-6 text-center text-sm text-muted-foreground">{footer}</div>}
        </motion.div>
      </div>
    </div>
  );
}
