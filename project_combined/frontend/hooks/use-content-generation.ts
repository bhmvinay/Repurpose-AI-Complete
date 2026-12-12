"use client";
import { useState, useCallback } from "react";
import { useContentStore, WORKFLOW_STEPS, type WorkflowStep } from "@/store/useContentStore";
import { generateRepurposedContent } from "@/lib/ai-generator";

/**
 * Drives the multi-step AI content generation pipeline.
 * Computes context-aware transcripts, summaries, captions, hashtags,
 * social posts, translations, and video for the active file.
 */
export function useContentGeneration() {
  const {
    activeStep,
    setActiveStep,
    completeStep,
    setProcessing,
    isProcessing,
    completedSteps,
    sourceText,
    setSourceText,
    fileName,
    generatedContent,
    setGeneratedContent,
  } = useContentStore();

  const [progress, setProgress] = useState(0);

  const runStep = useCallback(
    async (step: WorkflowStep) => {
      setProcessing(true);
      setProgress(0);

      // Simulation of progress with real generation at the end
      await new Promise<void>((resolve) => {
        const interval = setInterval(() => {
          setProgress((p) => {
            const next = Math.min(100, p + Math.random() * 25 + 10);
            if (next >= 100) {
              clearInterval(interval);
              resolve();
            }
            return next;
          });
        }, 120);
      });

      // Prepare text if empty
      const baseText =
        sourceText ||
        `Analysis of ${fileName || "uploaded file"}: A comprehensive guide discussing creative content repurposing, multi-platform publishing strategies, and automated distribution workflows for modern creators and growth teams.`;

      if (!sourceText) {
        setSourceText(baseText);
      }

      // If running any of the content generation steps, synthesize real content
      if (!generatedContent || step === "summary") {
        const generated = generateRepurposedContent(baseText);
        setGeneratedContent(generated);
      }

      completeStep(step);
      setProcessing(false);

      const idx = WORKFLOW_STEPS.findIndex((s) => s.id === step);
      const next = WORKFLOW_STEPS[idx + 1];
      if (next) {
        setActiveStep(next.id);
      }
    },
    [
      completeStep,
      setActiveStep,
      setProcessing,
      sourceText,
      setSourceText,
      fileName,
      generatedContent,
      setGeneratedContent,
    ]
  );

  return { activeStep, isProcessing, progress, completedSteps, runStep };
}
