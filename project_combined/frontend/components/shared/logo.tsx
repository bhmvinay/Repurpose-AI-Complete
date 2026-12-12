import { cn } from "@/lib/utils";

/**
 * Signature mark: an audio waveform resolving into a caption/hashtag glyph —
 * the visual thesis of the product (one source, many formats).
 */
export function Logo({ className, showWordmark = true }: { className?: string; showWordmark?: boolean }) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <svg width="30" height="30" viewBox="0 0 30 30" fill="none" xmlns="http://www.w3.org/2000/svg" className="shrink-0">
        <rect width="30" height="30" rx="9" fill="url(#logo-grad)" />
        <g stroke="white" strokeWidth="1.6" strokeLinecap="round">
          <line x1="7" y1="15" x2="7" y2="15" className="opacity-90">
            <animate attributeName="y1" values="12;18;12" dur="1.1s" repeatCount="indefinite" />
            <animate attributeName="y2" values="18;12;18" dur="1.1s" repeatCount="indefinite" />
          </line>
          <line x1="11" y1="9" x2="11" y2="21">
            <animate attributeName="y1" values="9;13;9" dur="1.3s" repeatCount="indefinite" />
            <animate attributeName="y2" values="21;17;21" dur="1.3s" repeatCount="indefinite" />
          </line>
          <line x1="15" y1="6" x2="15" y2="24">
            <animate attributeName="y1" values="6;11;6" dur="0.9s" repeatCount="indefinite" />
            <animate attributeName="y2" values="24;19;24" dur="0.9s" repeatCount="indefinite" />
          </line>
          <line x1="19" y1="9" x2="19" y2="21">
            <animate attributeName="y1" values="9;14;9" dur="1.2s" repeatCount="indefinite" />
            <animate attributeName="y2" values="21;16;21" dur="1.2s" repeatCount="indefinite" />
          </line>
          <line x1="23" y1="12" x2="23" y2="18">
            <animate attributeName="y1" values="12;15;12" dur="1s" repeatCount="indefinite" />
            <animate attributeName="y2" values="18;15;18" dur="1s" repeatCount="indefinite" />
          </line>
        </g>
        <defs>
          <linearGradient id="logo-grad" x1="0" y1="0" x2="30" y2="30" gradientUnits="userSpaceOnUse">
            <stop stopColor="#6366F1" />
            <stop offset="0.55" stopColor="#A855F7" />
            <stop offset="1" stopColor="#EC4899" />
          </linearGradient>
        </defs>
      </svg>
      {showWordmark && <span className="font-display text-lg font-bold tracking-tight">Repurpose<span className="text-gradient">.ai</span></span>}
    </div>
  );
}
