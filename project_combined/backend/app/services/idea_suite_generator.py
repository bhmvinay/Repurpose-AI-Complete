"""
Comprehensive Idea to Full Content Suite Generator.
Produces structured, realistic, non-vague content packages for multiple social platforms:
- Content Strategy (angle, problem, thesis, hooks, CTA)
- Complete Spoken Video Script (word-for-word, natural language, matched to duration)
- Scene-by-Scene Video Production Guide (timestamped, exact visuals, exact spoken words, on-screen text, camera directions, b-roll, audio, editing notes, stock footage & image prompts)
- Platform-Specific Content (YouTube Shorts, Instagram Reels, TikTok, LinkedIn, Facebook, X)
- Additional Assets (Titles, hooks, SRT captions, thumbnail prompt, props & gear, checklists, verification notes)
"""

import math
import re
from typing import Any


def _extract_keywords(text: str, max_words: int = 6) -> list[str]:
    stopwords = {
        "the", "and", "that", "have", "for", "not", "with", "you", "this", "but",
        "his", "from", "they", "say", "her", "she", "will", "one", "all", "would",
        "there", "their", "what", "out", "about", "who", "get", "which", "go",
        "when", "make", "can", "like", "time", "just", "him", "know", "take",
        "people", "into", "year", "your", "good", "some", "could", "them", "see",
        "other", "than", "then", "now", "look", "only", "come", "its", "over",
        "think", "also", "back", "after", "use", "two", "how", "our", "work",
        "first", "well", "way", "even", "new", "want", "because", "any", "these",
        "give", "day", "most", "us", "are", "was", "were", "been", "being", "has",
        "had", "does", "did", "doing", "very", "much", "more", "tools", "help"
    }
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
    words = [w for w in clean.split() if len(w) > 3 and w not in stopwords]
    freq: dict[str, int] = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    sorted_words = sorted(freq.keys(), key=lambda w: (freq[w], len(w)), reverse=True)
    return [w.capitalize() for w in sorted_words[:max_words]]


def generate_full_content_suite(
    idea: str,
    target_audience: str = "Entrepreneurs & Creators",
    tone: str = "educational",
    duration: int = 60,
    language: str = "en",
    platforms: list[str] | None = None,
    video_style: str = "talking_head",
) -> dict[str, Any]:
    if platforms is None:
        platforms = ["youtube", "instagram", "tiktok", "linkedin", "facebook", "x"]

    clean_idea = idea.strip().rstrip(".!?")
    keywords = _extract_keywords(clean_idea, 5)
    primary_topic = keywords[0] if keywords else "Strategy"
    secondary_topic = keywords[1] if len(keywords) > 1 else "Execution"

    # 1. Target duration & realistic word count (avg speaking rate = ~2.3 words/sec or 140 WPM)
    target_duration = max(15, min(duration, 300))
    target_word_count = int(target_duration * 2.3)

    # 2. Tone adjustments
    tone_hooks = {
        "educational": [
            f"If you're trying to figure out {clean_idea.lower()}, you're probably looking at the wrong playbook.",
            f"Here is the counter-intuitive framework for {clean_idea.lower()} that schools and textbooks won't teach you.",
            f"Stop overcomplicating {clean_idea.lower()}. Here is the simple 3-step mechanism that actually works in 2026.",
        ],
        "funny": [
            f"Me pretending I understand {clean_idea.lower()} until I realized everyone else is just guessing too.",
            f"Why does nobody tell you the most ridiculous part about {clean_idea.lower()}?",
            f"If your current strategy for {clean_idea.lower()} feels like doing taxes in a burning building, watch this.",
        ],
        "motivational": [
            f"Every single day you delay taking action on {clean_idea.lower()}, someone with half your talent is moving ahead.",
            f"You don't need permission to succeed with {clean_idea.lower()}. You just need this one shift in focus.",
            f"The difference between where you are and mastering {clean_idea.lower()} is just one disciplined decision.",
        ],
        "storytelling": [
            f"Three months ago, a friend was completely stuck trying to figure out {clean_idea.lower()} until one conversation changed everything.",
            f"I used to believe that {clean_idea.lower()} required years of experience and luck, until I saw the real data.",
            f"It was 11 PM on a Sunday when the reality of {clean_idea.lower()} finally hit me.",
        ],
        "professional": [
            f"Strategic analysis reveals why traditional approaches to {clean_idea.lower()} fail 85% of the time in today's market.",
            f"For leaders and operators looking to capitalize on {clean_idea.lower()}, this is the operational roadmap.",
            f"How top performers leverage {clean_idea.lower()} to create asymmetric advantages in 2026.",
        ],
        "viral-style": [
            f"Stop scrolling right now! If you care about {clean_idea.lower()}, this 60-second video will save you 6 months of wasted effort.",
            f"The uncomfortable truth about {clean_idea.lower()} that industry gatekeepers don't want you to know:",
            f"99% of people are completely wrong about {clean_idea.lower()}. Here's what's actually happening:",
        ],
    }

    selected_tone_hooks = tone_hooks.get(tone, tone_hooks["educational"])
    primary_hook = selected_tone_hooks[0]

    # Content angle & strategy
    strategy = {
        "mainTopic": clean_idea,
        "centralMessage": f"Mastering '{clean_idea}' doesn't require endless trial-and-error—it requires focusing exclusively on high-leverage leverage points and rapid feedback loops.",
        "targetAudience": target_audience,
        "audienceProblem": f"Most {target_audience.lower()} get overwhelmed by noise and conflicting advice when tackling {clean_idea.lower()}, causing analysis paralysis and wasted resources.",
        "contentAngle": f"A contrarian, actionable breakdown that strips away fluff and provides a concrete, repeatable system for {clean_idea.lower()}.",
        "whyAudienceCares": f"In 2026, those who execute on {primary_topic.lower()} with speed and precision will outpace those relying on obsolete traditional workflows.",
        "alternativeHooks": [
            selected_tone_hooks[0],
            selected_tone_hooks[1],
            selected_tone_hooks[2],
        ],
        "callToAction": f"Save this guide right now, and drop a comment below with your biggest hurdle regarding {clean_idea.lower()}!",
    }

    # 3. Spoken script breakdown
    intro_text = f"Today we are cutting through the confusion around {clean_idea.lower()}. Here is the exact methodology you can put into practice starting today."
    
    point_1_title = f"1. Strip the Friction from {primary_topic}"
    point_1_exp = f"Stop trying to master every secondary tool at once. Focus 80% of your initial energy on the single core mechanism that produces real outcomes."
    point_1_ex = f"For example: Rather than learning 15 complex tools, master one reliable automated workflow that delivers immediate feedback."

    point_2_title = f"2. Build an Automated Feedback Loop"
    point_2_exp = f"The biggest mistake is operating in a vacuum. You need live validation signals within 48 hours to know whether your {secondary_topic.lower()} approach is hitting the mark."
    point_2_ex = f"For example: Deploy a prototype or submit an application today and track reply rates instead of polishing endlessly."

    point_3_title = f"3. Compound Your Advantages with {secondary_topic}"
    point_3_exp = f"Once the foundation produces consistent signals, double down on distribution and high-value relationships that amplify your results exponentially."
    point_3_ex = f"For example: Document your process publicly so opportunities come directly to your inbox."

    ending_text = f"Remember: Consistency beats intensity every single time. Take action on step one today, and follow along for the next tactical playbook."

    if target_duration <= 35:
        # Compact 30s version
        spoken_parts = [
            primary_hook,
            f"Here is the truth about {clean_idea.lower()}:",
            f"First: {point_1_exp}",
            f"Second: {point_2_exp}",
            strategy["callToAction"]
        ]
    elif target_duration <= 65:
        # Standard 60s version
        spoken_parts = [
            primary_hook,
            intro_text,
            f"Step 1: {point_1_exp} {point_1_ex}",
            f"Step 2: {point_2_exp} {point_2_ex}",
            f"Step 3: {point_3_exp}",
            strategy["callToAction"]
        ]
    else:
        # In-depth 90s+ version
        spoken_parts = [
            primary_hook,
            intro_text,
            f"Why does this matter? {strategy['whyAudienceCares']}",
            f"First Pillar: {point_1_title}. {point_1_exp} {point_1_ex}",
            f"Second Pillar: {point_2_title}. {point_2_exp} {point_2_ex}",
            f"Third Pillar: {point_3_title}. {point_3_exp} {point_3_ex}",
            ending_text,
            strategy["callToAction"]
        ]

    full_spoken_script = "\n\n".join(spoken_parts)
    actual_word_count = len(full_spoken_script.split())
    estimated_speaking_seconds = round(actual_word_count / 2.3)

    script_data = {
        "title": f"The Master Blueprint: {clean_idea}",
        "openingHook": primary_hook,
        "introduction": intro_text,
        "mainPoints": [
            {"title": point_1_title, "explanation": point_1_exp, "practicalExample": point_1_ex},
            {"title": point_2_title, "explanation": point_2_exp, "practicalExample": point_2_ex},
            {"title": point_3_title, "explanation": point_3_exp, "practicalExample": point_3_ex},
        ],
        "endingAndCta": f"{ending_text} {strategy['callToAction']}",
        "fullSpokenScript": full_spoken_script,
        "wordCount": actual_word_count,
        "estimatedDurationSeconds": estimated_speaking_seconds,
        "speakingRateWpm": 140,
        "pacingNotes": "Deliver hook at 155 WPM with high energy, settle into 135 WPM for core lessons, pause 0.5s before the final call to action.",
    }

    # 4. Scene-by-scene Production Guide
    # Calculate scene count: 30s -> 4 scenes, 60s -> 6 scenes, 90s -> 8 scenes
    num_scenes = 4 if target_duration <= 35 else (6 if target_duration <= 65 else 8)
    scene_duration = round(target_duration / num_scenes)

    scenes = []
    current_sec = 0

    scene_blueprints = [
        {
            "phase": "Opening Hook & Pattern Interrupt",
            "whatToShow": "Creator seated directly in front of camera at clean modern workstation, leaning forward with intense engaging eye contact. Key light at 45 degrees, warm ambient background light." if video_style == "talking_head" else "Fast cinematic hyper-lapse of modern city skyline and digital workspace with dramatic neon lighting and clean typography.",
            "cameraDirection": "Punchy close-up shot (Head and chest filling 65% of screen). Quick 0.2s snap-zoom on the first word.",
            "onScreenText": f"STOP SCROLLING ⚠️\n{clean_idea.upper()}",
            "bRoll": "Macro shot of hands typing furiously on backlit mechanical keyboard or smartphone notifications buzzing rapidly.",
            "audio": "Upbeat lo-fi hip-hop track begins at 30% volume. Subtle vinyl whoosh sound effect on opening frame.",
            "editingNotes": "Zero pre-roll. Jump cut immediately to dialogue without a single silent frame.",
            "stockTerms": [f"{primary_topic.lower()} technology", "modern office desk", "digital workflow", "focus professional"],
            "imagePrompt": f"Cinematic studio portrait of a passionate creator speaking directly to camera, 8k resolution, dramatic volumetric rim lighting, blurred modern workspace background, photorealistic.",
            "spoken": primary_hook
        },
        {
            "phase": "The Core Problem & Agitation",
            "whatToShow": "Creator shakes head slightly with an empathetic 'we have all been there' expression, gesturing with open palms before leaning in." if video_style == "talking_head" else "Screen recording of overwhelming search results, complex confusing spreadsheets, and error messages.",
            "cameraDirection": "Medium shot (Waist-up), camera gently tracking slightly to the right to create visual movement.",
            "onScreenText": f"THE PROBLEM:\nTraditional {primary_topic} is Broken ❌",
            "bRoll": "Split-screen comparison: traditional chaotic method vs streamlined modern approach.",
            "audio": "Bass drop micro-hit to accentuate the problem statement. Narration remains crisp and centered.",
            "editingNotes": "Cut on movement as creator raises hand. Add red highlight outline around the on-screen text.",
            "stockTerms": ["frustrated person at computer", "cluttered desk", "complex graphs declining"],
            "imagePrompt": f"Concept illustration of overwhelming digital information overload, glowing red holographic warning icons floating above a laptop, cinematic dark moody atmosphere.",
            "spoken": f"Here is why: {strategy['audienceProblem']}"
        },
        {
            "phase": "Pillar 1: High-Leverage Foundation",
            "whatToShow": "Creator physically counts 'One' on index finger, pointing firmly towards the screen graphic." if video_style == "talking_head" else "Clean, screen-capture walkthrough zooming into modern AI interface demonstrating the prompt and output in real time.",
            "cameraDirection": "Side-angle medium close-up (30 degrees offset), providing a documentary-style conversational feel.",
            "onScreenText": f"STEP 1 ⚡\n{point_1_title}",
            "bRoll": "Clean UI screen recording showing instant automated execution in under 5 seconds.",
            "audio": "Crisp digital 'click' sound effect when Step 1 title pops up on screen.",
            "editingNotes": "Highlight active cursor with glowing soft yellow ring. Dynamic slide-in transition from right.",
            "stockTerms": ["minimalist software dashboard", "fast progress bar", "clean interface"],
            "imagePrompt": f"Ultra clean modern software interface glowing on a glass tablet, minimalist design, neon blue accent glow, futuristic productivity tools.",
            "spoken": f"{point_1_exp} {point_1_ex}"
        },
        {
            "phase": "Pillar 2: Rapid Feedback Loops",
            "whatToShow": "Creator gestures with both hands shaping an imaginary framework, smiling confidently." if video_style == "talking_head" else "Split-screen showing an automated notification chime and an approved message landing in an inbox.",
            "cameraDirection": "Frontal close-up with slow digital push-in (zoom from 100% to 108% over 8 seconds).",
            "onScreenText": f"STEP 2 🔄\nValidate Within 48 Hours",
            "bRoll": "Montage of real-time communication badges, calendar bookings, and green checkmark animations.",
            "audio": "Pleasant digital notification chime (iOS glass style) reinforcing successful milestone.",
            "editingNotes": "Color grade slightly warmer for positive reinforcement. Kinetic caption words highlighted in bright cyan.",
            "stockTerms": ["email notification chime", "calendar invite accepted", "thumbs up meeting"],
            "imagePrompt": f"Visual of successful validation, glowing green verified checkmark hovering over a futuristic holographic dashboard, high tech cinematic lighting.",
            "spoken": f"{point_2_exp} {point_2_ex}"
        },
        {
            "phase": "Pillar 3: The Compounding Advantage",
            "whatToShow": "Creator leans in closely to camera with conspiratorial, insider energy." if video_style == "talking_head" else "3D isometric chart illustrating exponential compounding growth and scaling curve.",
            "cameraDirection": "Extreme close-up focusing on eyes and expression, creating maximum intimacy and trust.",
            "onScreenText": f"STEP 3 🚀\nCompound Your Advantage",
            "bRoll": "Fast-paced montage of analytics dashboards trending upward and inbound opportunity notifications.",
            "audio": "Subtle riser crescendo in background music, building anticipation toward the takeaway.",
            "editingNotes": "Pacing quickens. 1-second b-roll cutaways synchronized to the musical beat.",
            "stockTerms": ["growth curve chart", "handshake collaboration", "success celebration"],
            "imagePrompt": f"Futuristic exponential growth chart rendered in glowing golden neon light on a dark obsidian surface, cinematic, 8k render.",
            "spoken": f"{point_3_exp} {point_3_ex}"
        },
        {
            "phase": "Final Call To Action & Seamless Loop",
            "whatToShow": "Creator points both index fingers straight down towards the bottom comment/save button with warm, inviting smile." if video_style == "talking_head" else "Animated high-res graphic showing bookmark icon saving video and comment bubble glowing.",
            "cameraDirection": "Return to crisp centered medium shot with full headroom and open body posture.",
            "onScreenText": f"SAVE THIS GUIDE 🔖\nComment '{primary_topic.upper()}' for Template",
            "bRoll": "Over-the-shoulder view of smartphone user tapping the 'Save Post' and 'Follow' button.",
            "audio": "Music resolves on a crisp satisfying chord. Double-tap pop sound effect on button animation.",
            "editingNotes": "Design final spoken sentence so it loops seamlessly back into the opening hook without awkward silence.",
            "stockTerms": ["bookmark button animation", "phone user scrolling", "creator smiling goodbye"],
            "imagePrompt": f"Minimalist 3D rendered bookmark and share icon floating against a soft gradient dark violet background, studio render.",
            "spoken": strategy["callToAction"]
        },
    ]

    # Select appropriate number of scenes
    selected_blueprints = scene_blueprints[:num_scenes]
    for i, bp in enumerate(selected_blueprints):
        is_last = (i == len(selected_blueprints) - 1)
        dur = target_duration - current_sec if is_last else scene_duration
        start_min, start_sec = divmod(current_sec, 60)
        end_time = current_sec + dur
        end_min, end_sec = divmod(end_time, 60)
        ts = f"{start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d} ({dur}s)"
        current_sec = end_time

        scenes.append({
            "sceneNumber": i + 1,
            "timestamp": ts,
            "durationSeconds": dur,
            "phaseName": bp["phase"],
            "whatToShow": bp["whatToShow"],
            "whatToSay": bp["spoken"],
            "onScreenText": bp["onScreenText"],
            "cameraDirection": bp["cameraDirection"],
            "bRoll": bp["bRoll"],
            "audio": bp["audio"],
            "editingNotes": bp["editingNotes"],
            "stockFootageTerms": bp["stockTerms"],
            "imageGenerationPrompt": bp["imagePrompt"],
        })

    # 5. Platform-specific tailored adaptations
    platform_content: dict[str, Any] = {}

    if "youtube" in platforms or "youtube_shorts" in platforms:
        platform_content["youtubeShorts"] = {
            "videoTitle": f"{clean_idea}: The 60-Second Blueprint (2026)",
            "openingHook": primary_hook,
            "adaptedScript": full_spoken_script,
            "scenePlan": f"5 fast jump-cut scenes totaling {target_duration}s. Vertical 9:16 layout with captions positioned in the middle third.",
            "description": (
                f"Here is how to master {clean_idea.lower()} step by step without wasting time.\n\n"
                f"⏱️ TIMESTAMPS:\n"
                f"00:00 - The Big Myth\n"
                f"00:15 - Core Mechanism\n"
                f"00:35 - Real Example & Validation\n"
                f"00:50 - Next Action Step\n\n"
                f"🔔 Subscribe to the channel for daily breakdowns on {primary_topic.lower()} and productivity workflows!\n\n"
                f"#{primary_topic} #{secondary_topic} #Shorts #Productivity #CareerGrowth"
            ),
            "hashtags": [f"#{primary_topic}", f"#{secondary_topic}", "#Shorts", "#Tutorial", "#CareerTips", "#Tech2026"],
            "thumbnailConcept": f"High-contrast split image: Left side shows red cross with traditional confusion; Right side shows glowing green check with clean {primary_topic} solution and bold text: 'DO THIS INSTEAD'.",
            "pinnedComment": f"💬 What is your #1 question about {clean_idea.lower()}? Drop it below and I'll answer every single comment in the next 24 hours! 👇",
        }

    if "instagram" in platforms or "instagram_reels" in platforms:
        platform_content["instagramReels"] = {
            "reelHook": f"Stop scrolling if you've been overthinking {clean_idea.lower()} 👀",
            "spokenScript": full_spoken_script,
            "sceneAndOnScreenTextPlan": "High-contrast dynamic captions (Font: Montserrat Bold, yellow key word highlights). Background audio: Trending Lo-Fi audio at 20% volume.",
            "caption": (
                f"The truth about {clean_idea.lower()} that nobody mentions:\n\n"
                f"Most people think they need months of preparation. In reality, you only need 3 things:\n\n"
                f"1️⃣ {point_1_title}: {point_1_exp}\n"
                f"2️⃣ {point_2_title}: {point_2_exp}\n"
                f"3️⃣ {point_3_title}: {point_3_exp}\n\n"
                f"💡 Pro tip: {point_1_ex}\n\n"
                f"Save this reel for reference 🔖 and share with someone who needs to hear this today!\n\n"
                f"Drop a '🚀' in the comments if you want the full checklist sent to your DMs."
            ),
            "hashtags": [f"#{primary_topic.lower()}", f"#{secondary_topic.lower()}", "#reelsinstagram", "#creatorhacks", "#growthexecution", "#productivitytips"],
            "coverText": f"THE {primary_topic.upper()} SECRET",
            "callToAction": "Tap 'Save' in the bottom right so you don't lose this framework when you need it.",
        }

    if "tiktok" in platforms:
        platform_content["tiktok"] = {
            "nativeHook": f"TikTok, we need to talk about {clean_idea.lower()} because 90% of you are doing it backwards.",
            "spokenScript": full_spoken_script,
            "visualPlan": "Fast green-screen effect or creator holding phone close to mouth with relatable candid creator lighting. Native TikTok text overlays bouncing on screen.",
            "caption": f"If you're trying to figure out {clean_idea.lower()}, watch until the end 👀 What's your biggest struggle with this? #{primary_topic.lower()} #{secondary_topic.lower()} #learnontiktok #fyp",
            "hashtags": [f"#{primary_topic.lower()}", "#learnontiktok", "#careeradvice", "#techhacks", "#fyp", "#foryoupage"],
            "commentQuestion": f"Be honest: How many hours have you wasted on {clean_idea.lower()} this month? Let me know below 👇",
        }

    if "linkedin" in platforms:
        platform_content["linkedin"] = {
            "professionalOpeningLine": f"Most professionals overcomplicate {clean_idea.lower()}.",
            "professionalScript": (
                f"In 2026, the competitive landscape for {target_audience.lower()} has shifted dramatically.\n\n"
                f"{strategy['audienceProblem']}\n\n"
                f"Here is an executive summary of how high performers address {clean_idea.lower()}:\n\n"
                f"1. Systematic Simplicity: Focus exclusively on {primary_topic.lower()}.\n"
                f"2. Velocity Over Perfection: Test hypotheses within 48-hour sprints.\n"
                f"3. Compounding Assets: Document workflows so results scale without linear time investment.\n\n"
                f"Actionable takeaway: {point_1_ex}"
            ),
            "scenePlan": "Professional talking head in office setting, subtle depth of field, neutral color palette, subtitles in corporate clean sans-serif.",
            "postCaption": (
                f"Most professionals overcomplicate {clean_idea.lower()}.\n\n"
                f"Over the past several quarters, we've seen a noticeable shift in how top performers approach {primary_topic.lower()}.\n\n"
                f"The key difference isn't working longer hours—it's how they structure execution:\n\n"
                f"• Pillar 1: {point_1_title}\n  {point_1_exp}\n\n"
                f"• Pillar 2: {point_2_title}\n  {point_2_exp}\n\n"
                f"• Pillar 3: {point_3_title}\n  {point_3_exp}\n\n"
                f"Key insight: {strategy['whyAudienceCares']}\n\n"
                f"How is your team currently approaching this challenge in 2026? I would welcome your perspective in the comments below."
            ),
            "callToAction": "Repost this if your network would benefit from this framework ♻️",
            "hashtags": [f"#{primary_topic}", "#ProfessionalDevelopment", "#Leadership", "#Innovation", "#Productivity"],
        }

    if "facebook" in platforms:
        platform_content["facebook"] = {
            "suggestedTitle": f"The Practical Guide to {clean_idea} (Step-by-Step)",
            "adaptedScript": full_spoken_script,
            "postCaption": (
                f"🚨 If you've been feeling stuck with {clean_idea.lower()}, you are not alone.\n\n"
                f"We put together a simple 3-step breakdown to help {target_audience.lower()} get real results without the headaches:\n\n"
                f"👉 Step 1: {point_1_exp}\n"
                f"👉 Step 2: {point_2_exp}\n"
                f"👉 Step 3: {point_3_exp}\n\n"
                f"Check out the video above for the full walkthrough!\n\n"
                f"Tag a friend who needs to see this today 👇"
            ),
            "callToAction": "Like our page for more actionable business and career strategies every week!",
            "hashtags": [f"#{primary_topic}", "#TipsAndTricks", "#LifeHacks", "#SuccessHabits"],
        }

    if "x" in platforms or "twitter" in platforms:
        thread = [
            f"1/5 The harsh truth about {clean_idea.lower()}:\n\n90% of people fail not because of lack of talent, but because they start at the finish line.\n\nHere is the 3-step framework that actually works in 2026 🧵👇",
            f"2/5 The Foundation:\n\n{point_1_title}\n\n{point_1_exp}\n\n💡 Example: {point_1_ex}",
            f"3/5 The Feedback Loop:\n\n{point_2_title}\n\n{point_2_exp}\n\nOperate in public. Speed of iteration beats quality of initial draft.",
            f"4/5 The Multiplier:\n\n{point_3_title}\n\n{point_3_exp}\n\nWhen your base works, {secondary_topic.lower()} becomes your unfair advantage.",
            f"5/5 Summary:\n\n1. Strip friction in {primary_topic.lower()}\n2. Validate in 48 hours\n3. Scale distribution\n\nIf you found this valuable:\n• Retweet the first tweet\n• Follow for daily playbooks"
        ]
        platform_content["x"] = {
            "videoConceptAndScript": full_spoken_script,
            "concisePostText": f"Stop overcomplicating {clean_idea.lower()}.\n\nHere are the only 3 principles that move the needle in 2026 👇\n\n1. {point_1_title}\n2. {point_2_title}\n3. {point_3_title}\n\nWatch the full breakdown (60s):",
            "hookAndCta": f"Hook: {primary_hook}\nCTA: RT the post and follow for more actionable guides.",
            "hashtags": [f"#{primary_topic}", f"#{secondary_topic}", "#BuildInPublic", "#Productivity"],
            "thread": thread,
        }

    # 6. Additional Content Assets
    # Captions in standard SRT format
    srt_entries = []
    srt_sec = 0
    words = full_spoken_script.replace("\n", " ").split()
    words_per_chunk = 8
    chunk_count = math.ceil(len(words) / words_per_chunk)
    time_per_chunk = target_duration / max(1, chunk_count)

    for i in range(chunk_count):
        chunk_words = " ".join(words[i * words_per_chunk : (i + 1) * words_per_chunk])
        c_start = srt_sec
        c_end = min(target_duration, srt_sec + time_per_chunk)
        s_m, s_s = divmod(int(c_start), 60)
        s_ms = int((c_start - int(c_start)) * 1000)
        e_m, e_s = divmod(int(c_end), 60)
        e_ms = int((c_end - int(c_end)) * 1000)

        srt_entries.append(
            f"{i + 1}\n"
            f"00:{s_m:02d}:{s_s:02d},{s_ms:03d} --> 00:{e_m:02d}:{e_s:02d},{e_ms:03d}\n"
            f"{chunk_words}\n"
        )
        srt_sec = c_end

    captions_srt = "\n".join(srt_entries)

    additional_assets = {
        "alternativeTitles": [
            f"How to Master {clean_idea} (The 2026 Playbook)",
            f"Why 90% Fail at {clean_idea} (And How to Fix It)",
            f"The 3-Step System for {clean_idea} That Changes Everything",
        ],
        "alternativeHooks": [
            selected_tone_hooks[0],
            selected_tone_hooks[1],
            selected_tone_hooks[2],
            f"I spent 6 months dissecting {clean_idea.lower()} so you can learn it in 60 seconds:",
            f"If I had to start over with {clean_idea.lower()} from scratch today, here is day 1 through 30:",
        ],
        "captionsTranscript": captions_srt,
        "shortSummary": f"A comprehensive {target_duration}-second strategic guide to {clean_idea.lower()} focusing on practical execution, validation loops, and long-term leverage for {target_audience.lower()}.",
        "thumbnailImagePrompt": (
            f"Hyper-detailed YouTube thumbnail concept: high-impact split-screen composition featuring a charismatic creator with an expression of revelation on the right side, pointing left at a glowing holographic 3D icon representing {primary_topic.lower()}. Bold neon green and amber lighting accents, dark moody studio background, 8k resolution, cinematic color grade, no text overlay."
        ),
        "sceneImagePrompts": [s["imageGenerationPrompt"] for s in scenes],
        "propsAndTools": [
            "Smartphone or mirrorless camera (4K 24fps / 30fps vertical)",
            "Lavalier or shotgun microphone (crisp voice pickup without echo)",
            "Key light with softbox diffuser (45-degree angle) + ambient rim light",
            "Teleprompter app or second screen positioned right above the camera lens",
            "Screen recorder tool (OBS Studio or Loom) for high-res UI capture",
            "Video editor with auto-captioning and jump-cut support (CapCut, Premiere, or DaVinci)",
        ],
        "publishingChecklist": {
            "preRecording": [
                "Verify camera lens is thoroughly wiped clean",
                "Position key light to eliminate harsh facial shadows",
                "Run a 5-second audio test to ensure no clipping or room reverb",
                "Review spoken script twice to ensure natural conversational pacing",
            ],
            "recording": [
                "Deliver opening hook with 110% energy and locked eye contact",
                "Record 2-3 alternate takes for the first 5 seconds to maximize hook testing",
                "Leave 1 second of pause before and after each key point for clean cut points",
                "Hold final smile and gesture for 1 second to create a seamless video loop",
            ],
            "editing": [
                "Trim all silent pauses and breaths between sentences (tight jump cuts)",
                "Add dynamic bold captions in the center-safe vertical zone (1080x1920)",
                "Insert subtle sound effects (whoosh, pop, chime) at each scene transition",
                "Keep background music volume between -18dB and -22dB under spoken voice",
            ],
            "publishing": [
                "Upload natively to each selected platform (do not cross-post with third-party watermarks)",
                "Include platform-specific hook in the first line of the caption",
                "Pin the engagement question comment immediately after posting",
                "Engage with early comments within the first 30 minutes of publishing",
            ],
        },
        "verificationNotes": [
            f"[Verification Note] Confirm current 2026 terms and pricing for specific tools mentioned before recording.",
            f"[Verification Note] Ensure platform-specific hashtag limits are observed (e.g. 3-5 hashtags on LinkedIn, 5-8 on Instagram).",
            f"[Verification Note] Check that no proprietary or trademarked assets are shown in screen recordings without attribution.",
        ],
    }

    return {
        "metadata": {
            "idea": clean_idea,
            "targetAudience": target_audience,
            "contentTone": tone,
            "videoDuration": target_duration,
            "language": language,
            "selectedPlatforms": platforms,
            "videoStyle": video_style,
        },
        "strategy": strategy,
        "script": script_data,
        "scenes": scenes,
        "platformContent": platform_content,
        "additionalAssets": additional_assets,
    }
