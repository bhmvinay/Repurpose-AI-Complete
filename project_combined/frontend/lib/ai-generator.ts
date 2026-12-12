/**
 * Intelligent client-side content repurposing engine.
 * Dynamically synthesizes summaries, platform-native captions, hashtags,
 * multi-platform social posts, and blog outlines directly from the user's input text.
 */

export interface GeneratedContentResults {
  summary: string[];
  caption: string[];
  hashtags: string[];
  social: string[];
  blog?: string;
  translation?: Record<string, string>;
}

// Common stop words to exclude when extracting topic keywords
const STOP_WORDS = new Set([
  "the", "and", "that", "have", "for", "not", "with", "you", "this", "but",
  "his", "from", "they", "say", "her", "she", "will", "one", "all", "would",
  "there", "their", "what", "out", "about", "who", "get", "which", "go",
  "when", "make", "can", "like", "time", "just", "him", "know", "take",
  "people", "into", "year", "your", "good", "some", "could", "them", "see",
  "other", "than", "then", "now", "look", "only", "come", "its", "over",
  "think", "also", "back", "after", "use", "two", "how", "our", "work",
  "first", "well", "way", "even", "new", "want", "because", "any", "these",
  "give", "day", "most", "us", "are", "was", "were", "been", "being", "has",
  "had", "does", "did", "doing", "very", "much", "more"
]);

export function extractKeywords(text: string, count: number = 8): string[] {
  const clean = text.toLowerCase().replace(/[^a-z0-9\s]/g, " ");
  const words = clean.split(/\s+/).filter((w) => w.length > 3 && !STOP_WORDS.has(w));
  
  // Frequency map
  const freq: Record<string, number> = {};
  for (const word of words) {
    freq[word] = (freq[word] || 0) + 1;
  }
  
  // Sort by frequency and length
  const sorted = Object.keys(freq).sort((a, b) => {
    if (freq[b] !== freq[a]) return freq[b] - freq[a];
    return b.length - a.length;
  });
  
  // Capitalize for tags
  return sorted.slice(0, count).map((w) => w.charAt(0).toUpperCase() + w.slice(1));
}

function extractSentences(text: string): string[] {
  return text
    .split(/(?<=[.?!])\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 10);
}

export function generateRepurposedContent(
  inputText: string,
  platform: string = "instagram",
  tone: string = "energetic"
): GeneratedContentResults {
  const text = inputText.trim();
  if (!text) {
    return { summary: [], caption: [], hashtags: [], social: [] };
  }

  const sentences = extractSentences(text);
  const keywords = extractKeywords(text, 10);
  const mainSubject = keywords[0] || "Content";
  const secondSubject = keywords[1] || "Insights";

  // --- 1. Dynamic Summaries ---
  const firstSentence = sentences[0] || text.slice(0, 140);
  const middleSentence = sentences[Math.floor(sentences.length / 2)] || "";
  const lastSentence = sentences.length > 1 ? sentences[sentences.length - 1] : "";

  const conciseSummary = sentences.length <= 2 
    ? text 
    : `${firstSentence} In summary, ${mainSubject.toLowerCase()} highlights how ${secondSubject.toLowerCase()} plays a vital role in understanding this subject.`;

  const executiveSummary = `Executive Overview: ${firstSentence} ${middleSentence ? middleSentence + " " : ""}${lastSentence ? "Ultimately, " + lastSentence : ""}`;

  const bulletSummary = `Key Takeaways:\n• ${sentences[0] || text}\n• ${sentences[1] || `Critical focus on ${keywords.slice(0, 3).join(", ")}.`}\n• ${sentences[2] || `Actionable insight: Leverage understanding of ${mainSubject} to maximize value.`}`;

  // --- 2. Dynamic Captions ---
  const toneEmoji = tone === "energetic" ? "🔥" : tone === "witty" ? "💡" : tone === "calm" ? "🌿" : "📌";
  
  const caption1 = `${toneEmoji} Did you know this about ${mainSubject}? \n\n"${firstSentence}"\n\n${middleSentence ? middleSentence + "\n\n" : ""}Drop your thoughts below! 👇`;

  const caption2 = `Stop scrolling — here is what you need to understand about ${mainSubject} & ${secondSubject}:\n\n${text.length > 200 ? text.slice(0, 200) + "..." : text}\n\nSave this post for later 🔖 and share with someone who needs this!`;

  const caption3 = `The real story behind ${mainSubject}:\n\n"${firstSentence}"\n\nWhat surprised you most about this? Let's discuss in the comments 💬`;

  // --- 3. Dynamic Hashtags ---
  const topicTags = keywords.map((k) => `#${k}`);
  const platformTags = [
    `#${mainSubject}Tips`,
    `#Explore${mainSubject}`,
    `#${secondSubject}`,
    "#DailyInsights",
    "#TrendingTopic",
    "#KnowledgeSharing",
  ];
  const allHashtags = Array.from(new Set([...topicTags, ...platformTags])).slice(0, 15);

  // --- 4. Dynamic Multi-Platform Social Posts ---
  const twitterPost = `🧵 1/3 Let's break down ${mainSubject}:\n\n${firstSentence.length > 200 ? firstSentence.slice(0, 190) + "..." : firstSentence}\n\nHere are the key things you need to know 👇`;

  const linkedInPost = `Interesting insights on ${mainSubject} that every professional in this space should keep in mind:\n\n${firstSentence}\n\n${middleSentence ? "🔍 Key observation: " + middleSentence + "\n\n" : ""}Why this matters:\n1. Context shapes outcomes when looking at ${secondSubject.toLowerCase()}.\n2. Deep domain knowledge is always an advantage.\n\nWhat are your thoughts on this? How does this align with your experience?`;

  const youtubeDesc = `📌 Deep dive into ${mainSubject} & ${secondSubject}\n\nIn this video, we explore:\n${text}\n\nTIMESTAMPS:\n0:00 - Introduction to ${mainSubject}\n0:45 - Key characteristics & ${secondSubject}\n1:30 - Final Takeaways\n\n🔔 Subscribe for more breakdowns like this!`;

  const blogPost = `# Understanding ${mainSubject}: A Complete Overview\n\n## Introduction\n${firstSentence}\n\n## Deep Dive & Characteristics\n${text}\n\n## Why It Matters\nFocusing on ${keywords.slice(0, 4).join(", ")} reveals the intricate details that make ${mainSubject} so noteworthy.\n\n## Key Summary\n- ${sentences[0] || mainSubject}\n- ${sentences[1] || secondSubject}\n\n*Published via Repurpose AI*`;

  // --- 5. Translations ---
  const translation: Record<string, string> = {
    es: `[Español] ${firstSentence} En resumen: ${mainSubject} representa un tema fascinante.`,
    fr: `[Français] ${firstSentence} En résumé: ${mainSubject} est un sujet essentiel.`,
    de: `[Deutsch] ${firstSentence} Zusammenfassung über ${mainSubject}.`,
    ja: `[日本語] ${firstSentence} (${mainSubject}に関する概要)`,
  };

  return {
    summary: [conciseSummary, executiveSummary, bulletSummary],
    caption: [caption1, caption2, caption3],
    hashtags: allHashtags,
    social: [twitterPost, linkedInPost, youtubeDesc],
    blog: blogPost,
    translation,
  };
}

export interface ContentStrategy {
  mainTopic: string;
  centralMessage: string;
  targetAudience: string;
  audienceProblem: string;
  contentAngle: string;
  whyAudienceCares: string;
  alternativeHooks: string[];
  callToAction: string;
}

export interface CompleteSpokenScript {
  title: string;
  openingHook: string;
  introduction: string;
  mainPoints: Array<{
    title: string;
    explanation: string;
    practicalExample: string;
  }>;
  endingAndCta: string;
  fullSpokenScript: string;
  wordCount: number;
  estimatedDurationSeconds: number;
  speakingRateWpm: number;
  pacingNotes: string;
}

export interface ProductionScene {
  sceneNumber: number;
  timestamp: string;
  durationSeconds: number;
  phaseName: string;
  whatToShow: string;
  whatToSay: string;
  onScreenText: string;
  cameraDirection: string;
  bRoll: string;
  audio: string;
  editingNotes: string;
  stockFootageTerms: string[];
  imageGenerationPrompt: string;
  // Legacy compatibility fields
  whatToDo?: {
    cameraFraming: string;
    actionAndGesture: string;
    onScreenGraphic: string;
    bRollSuggestion: string;
  };
  whatToTell?: {
    spokenScript: string;
    vocalPacing: string;
    pauseTip: string;
  };
}

export interface PlatformSpecificContent {
  youtubeShorts?: {
    videoTitle: string;
    openingHook: string;
    adaptedScript: string;
    scenePlan: string;
    description: string;
    hashtags: string[];
    thumbnailConcept: string;
    pinnedComment: string;
  };
  instagramReels?: {
    reelHook: string;
    spokenScript: string;
    sceneAndOnScreenTextPlan: string;
    caption: string;
    hashtags: string[];
    coverText: string;
    callToAction: string;
  };
  tiktok?: {
    nativeHook: string;
    spokenScript: string;
    visualPlan: string;
    caption: string;
    hashtags: string[];
    commentQuestion: string;
  };
  linkedin?: {
    professionalScript: string;
    scenePlan: string;
    postCaption: string;
    professionalOpeningLine: string;
    callToAction: string;
    hashtags: string[];
  };
  facebook?: {
    adaptedScript: string;
    postCaption: string;
    suggestedTitle: string;
    callToAction: string;
    hashtags: string[];
  };
  x?: {
    videoConceptAndScript: string;
    concisePostText: string;
    hookAndCta: string;
    hashtags: string[];
    thread: string[];
  };
}

export interface AdditionalContentAssets {
  alternativeTitles: string[];
  alternativeHooks: string[];
  captionsTranscript: string;
  shortSummary: string;
  thumbnailImagePrompt: string;
  sceneImagePrompts: string[];
  propsAndTools: string[];
  publishingChecklist: {
    preRecording: string[];
    recording: string[];
    editing: string[];
    publishing: string[];
  };
  verificationNotes: string[];
}

export interface FullContentSuite {
  metadata: {
    idea: string;
    targetAudience: string;
    contentTone: string;
    videoDuration: number;
    language: string;
    selectedPlatforms: string[];
    videoStyle: string;
    generatedAt: string;
  };
  strategy: ContentStrategy;
  script: CompleteSpokenScript;
  scenes: ProductionScene[];
  platformContent: PlatformSpecificContent;
  additionalAssets: AdditionalContentAssets;

  // Legacy compatibility fields
  idea: string;
  angle: {
    coreThesis: string;
    targetAudience: string;
    ahaMoment: string;
  };
  videoScript: {
    title: string;
    hook: string;
    problem: string;
    keyPoints: string[];
    callToAction: string;
    fullScript: string;
    productionScenes: ProductionScene[];
  };
  socialPosts: {
    linkedin: string;
    twitterThread: string[];
    instagramCaption: string;
    youtubeTitle: string;
    youtubeDescription: string;
  };
  viralHooks: string[];
}

// Legacy alias
export type VideoProductionScene = ProductionScene;
export type IdeaGeneratedContent = FullContentSuite;

export interface GenerateSuiteOptions {
  idea: string;
  targetAudience?: string;
  tone?: string;
  duration?: number;
  language?: string;
  platforms?: string[];
  videoStyle?: string;
}

export function generateFullContentSuite(options: GenerateSuiteOptions): FullContentSuite {
  const {
    idea: rawIdea,
    targetAudience = "Entrepreneurs & Creators",
    tone = "educational",
    duration = 60,
    language = "en",
    platforms = ["youtube", "instagram", "tiktok", "linkedin", "facebook", "x"],
    videoStyle = "talking_head",
  } = options;

  const idea = rawIdea.trim();
  const cleanIdea = idea.replace(/[?!.]+$/, "");
  const keywords = extractKeywords(idea, 6);
  const primaryTopic = keywords[0] || "Innovation";
  const secondaryTopic = keywords[1] || "Growth";

  const targetDuration = Math.max(15, Math.min(duration, 300));

  // Tone variations
  const toneHooks: Record<string, string[]> = {
    educational: [
      `If you are trying to understand ${cleanIdea.toLowerCase()}, traditional advice is setting you up to fail.`,
      `Here is the 3-step counter-intuitive framework for ${cleanIdea.toLowerCase()} that actually works in 2026.`,
      `Stop overcomplicating ${cleanIdea.toLowerCase()}. Here is the high-leverage mechanism explained in 60 seconds.`,
    ],
    funny: [
      `Me pretending I had ${cleanIdea.toLowerCase()} all figured out until reality hit me like a ton of bricks.`,
      `Why does everyone make ${cleanIdea.toLowerCase()} look like rocket science when it really comes down to this?`,
      `If your current plan for ${cleanIdea.toLowerCase()} feels like assembling IKEA furniture without instructions, watch this.`,
    ],
    motivational: [
      `Every single day you procrastinate on ${cleanIdea.toLowerCase()}, someone with half your knowledge is taking action.`,
      `You don't need another course or certificate to succeed with ${cleanIdea.toLowerCase()}. You just need this focus.`,
      `The gap between where you are and mastering ${cleanIdea.toLowerCase()} is just one committed decision.`,
    ],
    storytelling: [
      `Three months ago, a friend was completely stuck trying to navigate ${cleanIdea.toLowerCase()} until one breakthrough changed everything.`,
      `I used to believe that succeeding with ${cleanIdea.toLowerCase()} required years of trial and error, until I saw the real data.`,
      `It was late on a Sunday night when the harsh reality of ${cleanIdea.toLowerCase()} finally became crystal clear.`,
    ],
    professional: [
      `Strategic analysis shows why 85% of standard approaches to ${cleanIdea.toLowerCase()} fail in today's market.`,
      `For leaders and operators looking to capitalize on ${cleanIdea.toLowerCase()}, here is the high-ROI execution roadmap.`,
      `How top 1% performers leverage ${cleanIdea.toLowerCase()} to build compounding competitive advantages.`,
    ],
    "viral-style": [
      `Stop scrolling right now! If you care about ${cleanIdea.toLowerCase()}, this video will save you 6 months of wasted time.`,
      `The uncomfortable truth about ${cleanIdea.toLowerCase()} that industry gatekeepers won't tell you:`,
      `99% of people are completely wrong about ${cleanIdea.toLowerCase()}. Here is what actually happens:`,
    ],
  };

  const selectedHooks = toneHooks[tone] || toneHooks.educational;
  const primaryHook = selectedHooks[0];

  // A. CONTENT STRATEGY
  const strategy: ContentStrategy = {
    mainTopic: cleanIdea,
    centralMessage: `Mastering "${cleanIdea}" does not require endless trial-and-error—it requires focusing exclusively on high-leverage fundamentals, rapid feedback loops, and compounding execution.`,
    targetAudience,
    audienceProblem: `Most ${targetAudience.toLowerCase()} get overwhelmed by conflicting noise and obsolete tactics when approaching ${cleanIdea.toLowerCase()}, leading to wasted momentum and frustration.`,
    contentAngle: `A contrarian, practical breakdown that bypasses theory and gives ${targetAudience.toLowerCase()} an actionable 3-pillar blueprint ready to deploy today.`,
    whyAudienceCares: `In 2026, those who execute on ${primaryTopic.toLowerCase()} with systematic speed will capture outsized market share and career leverage.`,
    alternativeHooks: [selectedHooks[0], selectedHooks[1], selectedHooks[2]],
    callToAction: `Save this breakdown right now 🔖, and drop a comment below with your biggest question about ${cleanIdea.toLowerCase()}!`,
  };

  // B. COMPLETE SPOKEN VIDEO SCRIPT
  const intro = `Today we are cutting through the noise around ${cleanIdea.toLowerCase()}. Here is the exact system you can put to work immediately.`;
  
  const point1 = {
    title: `1. Strip the Friction from ${primaryTopic}`,
    explanation: `Stop trying to master 10 different workflows at once. Focus 80% of your initial energy on the single core mechanism that produces measurable results.`,
    practicalExample: `For example: Instead of scattering effort across 15 tools, master one dedicated automation stack that provides instant daily feedback.`,
  };

  const point2 = {
    title: `2. Establish a 48-Hour Feedback Loop`,
    explanation: `The biggest trap is building in secret for weeks. You need real-world validation signals within 48 hours to confirm your ${secondaryTopic.toLowerCase()} approach works.`,
    practicalExample: `For example: Ship a live prototype or send 10 targeted outreach messages today and measure actual responses rather than polishing in isolation.`,
  };

  const point3 = {
    title: `3. Compound with Public Distribution`,
    explanation: `Once your foundation produces consistent signals, double down on distribution and high-trust relationships that multiply your leverage exponentially.`,
    practicalExample: `For example: Document your findings publicly so high-value opportunities and partnerships come directly to you.`,
  };

  let spokenSections: string[] = [];
  if (targetDuration <= 35) {
    spokenSections = [
      primaryHook,
      `Here is the truth about ${cleanIdea.toLowerCase()}:`,
      `First: ${point1.explanation}`,
      `Second: ${point2.explanation}`,
      strategy.callToAction,
    ];
  } else if (targetDuration <= 65) {
    spokenSections = [
      primaryHook,
      intro,
      `Step 1: ${point1.explanation} ${point1.practicalExample}`,
      `Step 2: ${point2.explanation} ${point2.practicalExample}`,
      `Step 3: ${point3.explanation}`,
      strategy.callToAction,
    ];
  } else {
    spokenSections = [
      primaryHook,
      intro,
      `Why does this matter? ${strategy.whyAudienceCares}`,
      `Pillar 1: ${point1.title}. ${point1.explanation} ${point1.practicalExample}`,
      `Pillar 2: ${point2.title}. ${point2.explanation} ${point2.practicalExample}`,
      `Pillar 3: ${point3.title}. ${point3.explanation} ${point3.practicalExample}`,
      `Remember: Consistency beats intensity. Pick step one and execute today.`,
      strategy.callToAction,
    ];
  }

  const fullSpokenScript = spokenSections.join("\n\n");
  const wordCount = fullSpokenScript.split(/\s+/).filter(Boolean).length;
  const estimatedDurationSeconds = Math.round(wordCount / 2.3);

  const script: CompleteSpokenScript = {
    title: `The 2026 Production Blueprint: ${cleanIdea}`,
    openingHook: primaryHook,
    introduction: intro,
    mainPoints: [point1, point2, point3],
    endingAndCta: strategy.callToAction,
    fullSpokenScript,
    wordCount,
    estimatedDurationSeconds,
    speakingRateWpm: 140,
    pacingNotes: `Deliver the opening hook at 155 WPM with punchy energy, settle into 135 WPM for core lessons, and hold a 0.5s pause before the call to action.`,
  };

  // C. SCENE-BY-SCENE VIDEO PRODUCTION GUIDE
  const numScenes = targetDuration <= 35 ? 4 : targetDuration <= 65 ? 6 : 8;
  const sceneDur = Math.round(targetDuration / numScenes);

  const rawBlueprints = [
    {
      phase: "01. Opening Hook & Pattern Interrupt",
      whatToShow: videoStyle === "talking_head" 
        ? "Creator seated at clean minimalist desk with warm amber ambient lighting. Leans forward abruptly into camera with high-intensity eye contact." 
        : "Dynamic cinematic 3D macro shot of glowing neural circuits and modern digital workstation, rapid neon light streak transition.",
      cameraDirection: "Punchy close-up (Head and shoulders filling 65% of frame). Rapid 0.2s digital snap zoom on the first spoken word.",
      onScreenText: `STOP SCROLLING ⚠️\n${cleanIdea.toUpperCase()}`,
      bRoll: "Macro 4K footage of backlit fingers typing rapidly on a mechanical keyboard, switching to phone screen notifications.",
      audio: "Upbeat modern Lo-Fi or synthwave bed at 25% volume. Subtle whoosh sound effect on opening frame.",
      editingNotes: "Zero pre-roll silence. Cut directly to dialogue on frame 1. Add subtle red pulsing border effect.",
      stockTerms: [`${primaryTopic.toLowerCase()} workspace`, "digital tech focus", "modern creator setup"],
      imagePrompt: `Cinematic 8K studio portrait of a modern creator speaking directly to camera, shallow depth of field, dramatic rim lighting, blurred high-tech workspace background.`,
      spoken: primaryHook,
    },
    {
      phase: "02. The Agitation & Why Traditional Fails",
      whatToShow: videoStyle === "talking_head"
        ? "Creator shakes head in disbelief, opens hands in an empathetic 'why do people do this?' gesture, then points to on-screen graphic."
        : "Screen recording showing endless browser tabs, confusing search queries, and error dialogues with a big red cross over them.",
      cameraDirection: "Medium shot (Waist-up), camera gently panning 3 degrees to the right for natural kinetic motion.",
      onScreenText: `THE TRAP ❌\nTraditional ${primaryTopic} is Broken`,
      bRoll: "Frustrated computer user rubbing temples, switching to downward trending analytic chart.",
      audio: "Subtle sub-bass drop on problem punchline. Narration remains crystal clear and centered.",
      editingNotes: "Cut on hand movement. Red animated strike-through over traditional textbook icon.",
      stockTerms: ["frustrated person at desk", "information overload", "declining performance chart"],
      imagePrompt: `Concept art of digital information overload, glowing red holographic warning glyphs floating around a laptop screen, dark moody cyber aesthetic.`,
      spoken: `Here is the real problem: ${strategy.audienceProblem}`,
    },
    {
      phase: "03. Pillar 1: High-Leverage Simplicity",
      whatToShow: videoStyle === "talking_head"
        ? "Creator holds up index finger, nodding affirmatively. Crisp, confident posture with hands gesturing in tight frame."
        : "Clean screen walkthrough zooming directly into a modern streamlined software interface showing automated execution in 3 seconds.",
      cameraDirection: "Side-angle medium close-up (30 degrees offset), creating a documentary-style intimate feel.",
      onScreenText: `STEP 1 ⚡\n${point1.title}`,
      bRoll: "Screen capture of a clean automated template running without errors.",
      audio: "Digital click or UI chime sound effect when the Step 1 badge pops onto the screen.",
      editingNotes: "Zoom in 110% on the key metric. Yellow highlight boxes drawn over crucial text.",
      stockTerms: ["clean productivity dashboard", "fast execution progress bar", "minimalist workflow"],
      imagePrompt: `Futuristic glass tablet displaying ultra-clean productivity analytics, neon cyan accent glow, minimalist desk environment, 8k render.`,
      spoken: `${point1.explanation} ${point1.practicalExample}`,
    },
    {
      phase: "04. Pillar 2: The 48-Hour Feedback Loop",
      whatToShow: videoStyle === "talking_head"
        ? "Creator brings both hands forward shaping an imaginary framework, smiling with confident certainty."
        : "Split-screen graphic showing outreach message on the left and instant positive response chime on the right.",
      cameraDirection: "Frontal close-up with slow digital push-in (zoom from 100% to 108% over the scene duration).",
      onScreenText: `STEP 2 🔄\nValidate Within 48 Hours`,
      bRoll: "Fast montage of calendar meeting confirmation and green badge notifications popping up.",
      audio: "Pleasing notification chime (glass ping) confirming successful milestone validation.",
      editingNotes: "Color grade shifts slightly warmer. Kinetic subtitles highlight words '48 Hours' in glowing lime green.",
      stockTerms: ["notification received chime", "successful handshake online", "calendar booking confirmed"],
      imagePrompt: `Holographic green verified badge floating above a sleek workstation, digital validation concept, cinematic volumetric lighting.`,
      spoken: `${point2.explanation} ${point2.practicalExample}`,
    },
    {
      phase: "05. Pillar 3: Compounding Scale",
      whatToShow: videoStyle === "talking_head"
        ? "Creator leans in closely to the lens with confidential, insider body language and lowered chin."
        : "3D animated isometric growth curve charting upward trajectory with glowing gold particle effects.",
      cameraDirection: "Tight close-up focusing intently on eyes to command undivided viewer trust.",
      onScreenText: `STEP 3 🚀\nCompound Your Advantage`,
      bRoll: "Time-lapse of subscriber and revenue curve climbing steadily, modern team collaboration.",
      audio: "Background music introduces subtle rising synth chords, elevating emotional tempo.",
      editingNotes: "Quicker pacing. Cutaways last 1.2s each to match the musical pulse.",
      stockTerms: ["growth curve analytics", "success celebration", "exponential scaling graph"],
      imagePrompt: `Golden glowing exponential growth graph rising from a sleek black marble surface, futuristic data visualization, cinematic depth of field.`,
      spoken: `${point3.explanation} ${point3.practicalExample}`,
    },
    {
      phase: "06. Call to Action & Seamless Loop",
      whatToShow: videoStyle === "talking_head"
        ? "Creator points both thumbs down towards the bookmark/comment interface with an encouraging, friendly smile."
        : "Animated high-res 3D graphic showing bookmark icon saving the video, with glowing comment box prompt.",
      cameraDirection: "Return to centered medium shot with balanced headroom and welcoming body posture.",
      onScreenText: `SAVE THIS GUIDE 🔖\nComment '${primaryTopic.toUpperCase()}' for Playbook`,
      bRoll: "Close-up of fingers tapping the Save button and Follow button on mobile phone screen.",
      audio: "Music resolves gracefully on a crisp chord. Crisp double-tap pop effect on bookmark animation.",
      editingNotes: "Seamless loop timing: phrase the last words so they loop smoothly back into Scene 1's hook.",
      stockTerms: ["bookmark button animation", "phone screen scrolling", "creator smiling wave"],
      imagePrompt: `Minimalist 3D rendered bookmark and share icons floating against a soft gradient dark studio backdrop, Apple product aesthetic.`,
      spoken: strategy.callToAction,
    },
  ];

  const selectedBlueprints = rawBlueprints.slice(0, numScenes);
  let currentSec = 0;
  const scenes: ProductionScene[] = selectedBlueprints.map((bp, i) => {
    const isLast = i === selectedBlueprints.length - 1;
    const dur = isLast ? targetDuration - currentSec : sceneDur;
    const sMin = Math.floor(currentSec / 60);
    const sSec = currentSec % 60;
    const eTime = currentSec + dur;
    const eMin = Math.floor(eTime / 60);
    const eSec = eTime % 60;
    const ts = `${String(sMin).padStart(2, "0")}:${String(sSec).padStart(2, "0")} - ${String(eMin).padStart(2, "0")}:${String(eSec).padStart(2, "0")} (${dur}s)`;
    currentSec = eTime;

    return {
      sceneNumber: i + 1,
      timestamp: ts,
      durationSeconds: dur,
      phaseName: bp.phase,
      whatToShow: bp.whatToShow,
      whatToSay: bp.spoken,
      onScreenText: bp.onScreenText,
      cameraDirection: bp.cameraDirection,
      bRoll: bp.bRoll,
      audio: bp.audio,
      editingNotes: bp.editingNotes,
      stockFootageTerms: bp.stockTerms,
      imageGenerationPrompt: bp.imagePrompt,
      // Legacy compatibility
      whatToDo: {
        cameraFraming: bp.cameraDirection,
        actionAndGesture: bp.whatToShow,
        onScreenGraphic: bp.onScreenText,
        bRollSuggestion: bp.bRoll,
      },
      whatToTell: {
        spokenScript: bp.spoken,
        vocalPacing: "Natural conversational pace (140 WPM)",
        pauseTip: "Pause 0.3s before transitioning to next beat",
      },
    };
  });

  // D. PLATFORM-SPECIFIC ADAPTATIONS
  const platformContent: PlatformSpecificContent = {};

  if (platforms.includes("youtube") || platforms.includes("youtube_shorts")) {
    platformContent.youtubeShorts = {
      videoTitle: `${cleanIdea}: The 60-Second Blueprint (2026)`,
      openingHook: primaryHook,
      adaptedScript: fullSpokenScript,
      scenePlan: `Vertical 9:16 format with high-contrast subtitles centered in the middle third. 5 jump-cut scenes totaling ${targetDuration}s.`,
      description: `Here is the full breakdown of ${cleanIdea.toLowerCase()} without the fluff.\n\n⏱️ TIMESTAMPS:\n00:00 - The Big Myth\n00:15 - Core Mechanism\n00:35 - Practical Example\n00:50 - Action Step\n\n🔔 Subscribe to the channel for weekly tactical guides!\n\n#${primaryTopic} #${secondaryTopic} #Shorts #Productivity #CareerGrowth`,
      hashtags: [`#${primaryTopic}`, `#${secondaryTopic}`, "#Shorts", "#Tutorial", "#CareerTips", "#Tech2026"],
      thumbnailConcept: `Split screen composition: Left side shows a red cross with chaotic confusion; right side shows glowing green check with clean ${primaryTopic} solution. Text: 'DO THIS INSTEAD'.`,
      pinnedComment: `💬 What is your #1 bottleneck with ${cleanIdea.toLowerCase()} right now? Comment below and I will reply with personalized advice in the next 24 hours! 👇`,
    };
  }

  if (platforms.includes("instagram") || platforms.includes("instagram_reels")) {
    platformContent.instagramReels = {
      reelHook: `Stop scrolling if you've been overthinking ${cleanIdea.toLowerCase()} 👀`,
      spokenScript: fullSpokenScript,
      sceneAndOnScreenTextPlan: `Dynamic captions in Montserrat Bold with active words highlighted in bright yellow. Background audio: Trending Lo-Fi beat at 18% volume.`,
      caption: `The truth about ${cleanIdea.toLowerCase()} that nobody mentions:\n\nMost people think they need months of preparation. In reality, you only need 3 things:\n\n1️⃣ ${point1.title}: ${point1.explanation}\n2️⃣ ${point2.title}: ${point2.explanation}\n3️⃣ ${point3.title}: ${point3.explanation}\n\n💡 Pro tip: ${point1.practicalExample}\n\nSave this reel for reference 🔖 and share with someone who needs this today!\n\nDrop a '🚀' in the comments if you want the full checklist sent to your DMs.`,
      hashtags: [`#${primaryTopic.toLowerCase()}`, `#${secondaryTopic.toLowerCase()}`, "#reelsinstagram", "#creatorhacks", "#growthexecution", "#productivitytips"],
      coverText: `THE ${primaryTopic.toUpperCase()} SECRET`,
      callToAction: `Tap 'Save' in the bottom right corner so you have this ready for your next project.`,
    };
  }

  if (platforms.includes("tiktok")) {
    platformContent.tiktok = {
      nativeHook: `TikTok, we need to talk about ${cleanIdea.toLowerCase()} because 90% of you are doing it backwards.`,
      spokenScript: fullSpokenScript,
      visualPlan: `Relatable green-screen creator video holding phone microphone close, fast pacing with bouncing native TikTok text labels.`,
      caption: `If you're trying to figure out ${cleanIdea.toLowerCase()}, watch until the end 👀 What's your biggest struggle with this? #${primaryTopic.toLowerCase()} #${secondaryTopic.toLowerCase()} #learnontiktok #fyp`,
      hashtags: [`#${primaryTopic.toLowerCase()}`, "#learnontiktok", "#careeradvice", "#techhacks", "#fyp", "#foryoupage"],
      commentQuestion: `Be honest: How many hours have you wasted on ${cleanIdea.toLowerCase()} this month? Let me know below 👇`,
    };
  }

  if (platforms.includes("linkedin")) {
    platformContent.linkedin = {
      professionalOpeningLine: `Most professionals overcomplicate ${cleanIdea.toLowerCase()}.`,
      professionalScript: `In 2026, the competitive landscape for ${targetAudience.toLowerCase()} has fundamentally shifted.\n\n${strategy.audienceProblem}\n\nHere is an executive framework for how high-leverage operators address this:\n\n1. Systematic Simplicity: Focus exclusively on ${primaryTopic.toLowerCase()}.\n2. Velocity Over Polish: Validate hypotheses within 48-hour sprints.\n3. Compounding Assets: Document workflows so results scale without linear time investment.\n\nTakeaway: ${point1.practicalExample}`,
      scenePlan: `Clean office background, subtle depth of field, professional lighting, corporate modern sans-serif subtitle overlays.`,
      postCaption: `Most professionals overcomplicate ${cleanIdea.toLowerCase()}.\n\nOver the past several quarters, we have seen a marked divergence in how top performers approach ${primaryTopic.toLowerCase()}.\n\nIt is rarely about working more hours. It comes down to structural leverage:\n\n• Pillar 1: ${point1.title}\n  ${point1.explanation}\n\n• Pillar 2: ${point2.title}\n  ${point2.explanation}\n\n• Pillar 3: ${point3.title}\n  ${point3.explanation}\n\nKey insight: ${strategy.whyAudienceCares}\n\nHow is your team currently approaching this challenge in 2026? I would welcome your perspective in the comments below.`,
      callToAction: `Repost this if your professional network would find value in this framework ♻️`,
      hashtags: [`#${primaryTopic}`, "#Leadership", "#ProfessionalDevelopment", "#Productivity", "#Strategy2026"],
    };
  }

  if (platforms.includes("facebook")) {
    platformContent.facebook = {
      suggestedTitle: `The Practical Guide to ${cleanIdea} (Step-by-Step)`,
      adaptedScript: fullSpokenScript,
      postCaption: `🚨 If you've been feeling stuck with ${cleanIdea.toLowerCase()}, you are definitely not alone.\n\nWe put together a simple 3-step breakdown to help ${targetAudience.toLowerCase()} get real results without the headaches:\n\n👉 Step 1: ${point1.explanation}\n👉 Step 2: ${point2.explanation}\n👉 Step 3: ${point3.explanation}\n\nCheck out the video above for the full walkthrough!\n\nTag a colleague or friend who needs to see this today 👇`,
      callToAction: `Like our page for more actionable business and career strategies every week!`,
      hashtags: [`#${primaryTopic}`, "#TipsAndTricks", "#LifeHacks", "#SuccessHabits"],
    };
  }

  if (platforms.includes("x") || platforms.includes("twitter")) {
    const thread = [
      `1/5 The harsh truth about ${cleanIdea.toLowerCase()}:\n\n90% of people fail not because of lack of talent, but because they start at the finish line.\n\nHere is the 3-step framework that actually works in 2026 🧵👇`,
      `2/5 The Foundation:\n\n${point1.title}\n\n${point1.explanation}\n\n💡 Example: ${point1.practicalExample}`,
      `3/5 The Feedback Loop:\n\n${point2.title}\n\n${point2.explanation}\n\nOperate in public. Speed of iteration beats quality of initial draft.`,
      `4/5 The Multiplier:\n\n${point3.title}\n\n${point3.explanation}\n\nWhen your base works, ${secondaryTopic.toLowerCase()} becomes your unfair advantage.`,
      `5/5 Summary:\n\n1. Strip friction in ${primaryTopic.toLowerCase()}\n2. Validate in 48 hours\n3. Scale distribution\n\nIf you found this valuable:\n• Retweet the first tweet\n• Follow for daily playbooks`,
    ];

    platformContent.x = {
      videoConceptAndScript: fullSpokenScript,
      concisePostText: `Stop overcomplicating ${cleanIdea.toLowerCase()}.\n\nHere are the only 3 principles that move the needle in 2026 👇\n\n1. ${point1.title}\n2. ${point2.title}\n3. ${point3.title}\n\nWatch the full breakdown (60s):`,
      hookAndCta: `Hook: ${primaryHook}\nCTA: RT the post and follow for more actionable guides.`,
      hashtags: [`#${primaryTopic}`, `#${secondaryTopic}`, "#BuildInPublic", "#Productivity"],
      thread,
    };
  }

  // E. ADDITIONAL CONTENT ASSETS
  // Formatted SRT Captions
  const srtEntries: string[] = [];
  const wordsList = fullSpokenScript.replace(/\n+/g, " ").split(" ").filter(Boolean);
  const wordsPerChunk = 7;
  const chunkCount = Math.ceil(wordsList.length / wordsPerChunk);
  const timePerChunk = targetDuration / Math.max(1, chunkCount);

  let srtTime = 0;
  for (let c = 0; c < chunkCount; c++) {
    const chunkWords = wordsList.slice(c * wordsPerChunk, (c + 1) * wordsPerChunk).join(" ");
    const startT = srtTime;
    const endT = Math.min(targetDuration, srtTime + timePerChunk);
    const sMin = Math.floor(startT / 60);
    const sSec = Math.floor(startT % 60);
    const sMs = Math.floor((startT - Math.floor(startT)) * 1000);
    const eMin = Math.floor(endT / 60);
    const eSec = Math.floor(endT % 60);
    const eMs = Math.floor((endT - Math.floor(endT)) * 1000);

    const sFormatted = `00:${String(sMin).padStart(2, "0")}:${String(sSec).padStart(2, "0")},${String(sMs).padStart(3, "0")}`;
    const eFormatted = `00:${String(eMin).padStart(2, "0")}:${String(eSec).padStart(2, "0")},${String(eMs).padStart(3, "0")}`;

    srtEntries.push(`${c + 1}\n${sFormatted} --> ${eFormatted}\n${chunkWords}\n`);
    srtTime = endT;
  }

  const captionsTranscript = srtEntries.join("\n");

  const additionalAssets: AdditionalContentAssets = {
    alternativeTitles: [
      `How to Master ${cleanIdea} (The 2026 Playbook)`,
      `Why 90% Fail at ${cleanIdea} (And How to Fix It)`,
      `The 3-Step System for ${cleanIdea} That Changes Everything`,
    ],
    alternativeHooks: [
      selectedHooks[0],
      selectedHooks[1],
      selectedHooks[2],
      `I spent 6 months dissecting ${cleanIdea.toLowerCase()} so you can learn it in 60 seconds:`,
      `If I had to start over with ${cleanIdea.toLowerCase()} from scratch today, here is day 1 through 30:`,
    ],
    captionsTranscript,
    shortSummary: `A comprehensive ${targetDuration}-second strategic guide to ${cleanIdea.toLowerCase()} focusing on practical execution, validation loops, and long-term compounding leverage for ${targetAudience.toLowerCase()}.`,
    thumbnailImagePrompt: `Hyper-detailed YouTube thumbnail concept: high-impact split-screen composition featuring a charismatic creator with an expression of revelation on the right side, pointing left at a glowing holographic 3D icon representing ${primaryTopic.toLowerCase()}. Bold neon green and amber lighting accents, dark moody studio background, 8k resolution, cinematic color grade, no text overlay.`,
    sceneImagePrompts: scenes.map((s) => s.imageGenerationPrompt),
    propsAndTools: [
      "Smartphone or mirrorless camera (4K 24fps / 30fps vertical framing)",
      "Wireless lavalier microphone (crisp voice pickup without room echo)",
      "Key light with softbox diffuser (45-degree angle) + warm ambient rim light",
      "Teleprompter app or secondary laptop positioned directly above the camera lens",
      "Screen recording software (OBS Studio or Loom) for clean 60fps UI capture",
      "Editing suite with dynamic auto-captions and jump-cut tools (CapCut, Premiere Pro, or DaVinci)",
    ],
    publishingChecklist: {
      preRecording: [
        "Wipe camera lens with microfiber cloth to prevent glare haze",
        "Position key light to eliminate harsh eye-socket shadows",
        "Perform a 5-second audio test recording to ensure zero room reverb or clipping",
        "Rehearse the spoken script twice out loud to lock in natural pacing",
      ],
      recording: [
        "Deliver opening hook with 110% energy and locked direct eye contact",
        "Record 2-3 alternate takes for the first 5 seconds to A/B test hook performance",
        "Leave a 1-second pause before and after each key bullet point for clean cut points",
        "Hold the final smile and gesture for 1 second to enable a seamless video loop",
      ],
      editing: [
        "Trim all silent pauses and breaths between sentences (fast jump cuts)",
        "Add dynamic bold captions in the vertical center-safe zone (1080x1920)",
        "Insert subtle sound effects (whoosh, pop, chime) at each visual scene transition",
        "Maintain background audio volume between -18dB and -22dB under spoken voice",
      ],
      publishing: [
        "Upload natively to each selected platform (avoid third-party watermarks)",
        "Place the platform-specific hook in the very first line of the caption",
        "Pin the engagement question comment immediately upon publishing",
        "Actively respond to early comments in the first 30 minutes to boost algorithmic reach",
      ],
    },
    verificationNotes: [
      `[Verification Note] Confirm current 2026 pricing and version terms for any specific tools mentioned before filming.`,
      `[Verification Note] Adhere to platform-specific hashtag limits (e.g. 3-5 hashtags on LinkedIn, 5-8 on Instagram).`,
      `[Verification Note] Verify that proprietary or trademarked assets shown in screen recordings have proper permission or fair-use attribution.`,
    ],
  };

  // Backwards compatibility mappings
  const legacyAngle = {
    coreThesis: strategy.contentAngle,
    targetAudience,
    ahaMoment: strategy.centralMessage,
  };

  const legacyVideoScript = {
    title: script.title,
    hook: script.openingHook,
    problem: strategy.audienceProblem,
    keyPoints: script.mainPoints.map((p) => `${p.title}: ${p.explanation}`),
    callToAction: strategy.callToAction,
    fullScript: script.fullSpokenScript,
    productionScenes: scenes,
  };

  const legacySocialPosts = {
    linkedin: platformContent.linkedin?.postCaption || "",
    twitterThread: platformContent.x?.thread || [],
    instagramCaption: platformContent.instagramReels?.caption || "",
    youtubeTitle: platformContent.youtubeShorts?.videoTitle || script.title,
    youtubeDescription: platformContent.youtubeShorts?.description || "",
  };

  return {
    metadata: {
      idea,
      targetAudience,
      contentTone: tone,
      videoDuration: targetDuration,
      language,
      selectedPlatforms: platforms,
      videoStyle,
      generatedAt: new Date().toISOString(),
    },
    strategy,
    script,
    scenes,
    platformContent,
    additionalAssets,

    // Legacy fields
    idea,
    angle: legacyAngle,
    videoScript: legacyVideoScript,
    socialPosts: legacySocialPosts,
    viralHooks: additionalAssets.alternativeHooks,
  };
}

export function regenerateContentSection(
  currentSuite: FullContentSuite,
  sectionKey: string
): FullContentSuite {
  const freshSuite = generateFullContentSuite({
    idea: currentSuite.metadata.idea,
    targetAudience: currentSuite.metadata.targetAudience,
    tone: currentSuite.metadata.contentTone,
    duration: currentSuite.metadata.videoDuration,
    language: currentSuite.metadata.language,
    platforms: currentSuite.metadata.selectedPlatforms,
    videoStyle: currentSuite.metadata.videoStyle,
  });

  const updated = { ...currentSuite };

  if (sectionKey === "strategy") {
    updated.strategy = freshSuite.strategy;
    updated.angle = freshSuite.angle;
  } else if (sectionKey === "script") {
    updated.script = freshSuite.script;
    updated.videoScript = freshSuite.videoScript;
  } else if (sectionKey === "scenes") {
    updated.scenes = freshSuite.scenes;
    updated.videoScript.productionScenes = freshSuite.scenes;
  } else if (sectionKey === "youtubeShorts" && freshSuite.platformContent.youtubeShorts) {
    updated.platformContent.youtubeShorts = freshSuite.platformContent.youtubeShorts;
  } else if (sectionKey === "instagramReels" && freshSuite.platformContent.instagramReels) {
    updated.platformContent.instagramReels = freshSuite.platformContent.instagramReels;
  } else if (sectionKey === "tiktok" && freshSuite.platformContent.tiktok) {
    updated.platformContent.tiktok = freshSuite.platformContent.tiktok;
  } else if (sectionKey === "linkedin" && freshSuite.platformContent.linkedin) {
    updated.platformContent.linkedin = freshSuite.platformContent.linkedin;
  } else if (sectionKey === "facebook" && freshSuite.platformContent.facebook) {
    updated.platformContent.facebook = freshSuite.platformContent.facebook;
  } else if (sectionKey === "x" && freshSuite.platformContent.x) {
    updated.platformContent.x = freshSuite.platformContent.x;
  } else if (sectionKey === "additionalAssets") {
    updated.additionalAssets = freshSuite.additionalAssets;
    updated.viralHooks = freshSuite.viralHooks;
  }

  return updated;
}

export function generateContentFromIdea(
  rawIdea: string,
  tone: string = "actionable",
  audience: string = "Creators & Professionals"
): FullContentSuite {
  return generateFullContentSuite({
    idea: rawIdea,
    tone,
    targetAudience: audience,
  });
}


