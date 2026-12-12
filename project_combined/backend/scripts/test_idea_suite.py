import httpx

ideas = [
    "How students can use AI tools to get jobs.",
    "Why saving money early matters.",
    "How a small business can attract more customers."
]

results = {}
for idea in ideas:
    res = httpx.post(
        "http://127.0.0.1:8000/api/v1/generation/idea-suite",
        json={"idea": idea, "duration": 60, "tone": "educational", "target_audience": "Target Audience"},
        timeout=10.0
    )
    assert res.status_code == 200, f"Failed for {idea}: {res.text}"
    data = res.json()["data"]
    results[idea] = data

print("=== AUTOMATED VERIFICATION OF 3 TEST IDEAS ===")
for idx, (idea, data) in enumerate(results.items(), 1):
    print(f"\nTEST IDEA {idx}: \"{idea}\"")
    strat = data["strategy"]
    script = data["script"]
    scenes = data["scenes"]
    plats = data["platformContent"]
    assets = data["additionalAssets"]
    
    print("1. Strategy Main Topic:", strat["mainTopic"])
    print("   Central Message:", strat["centralMessage"][:75] + "...")
    print("   Alternative Hooks Count:", len(strat["alternativeHooks"]))
    
    print("2. Spoken Script Word Count:", script["wordCount"], "| Est Duration:", script["estimatedDurationSeconds"], "s")
    print("   Has Intro:", bool(script["introduction"]))
    print("   Has Points:", len(script["mainPoints"]))
    print("   Has CTA:", bool(script["endingAndCta"]))
    
    print("3. Scenes Count:", len(scenes))
    for s in scenes:
        assert s["whatToShow"], "Scene missing whatToShow"
        assert s["whatToSay"], "Scene missing whatToSay"
        assert s["onScreenText"], "Scene missing onScreenText"
        assert s["cameraDirection"], "Scene missing cameraDirection"
        assert s["imageGenerationPrompt"], "Scene missing image prompt"
    print("   All scenes have exact dialogue & visual directions: PASSED")
    print("   First scene:", scenes[0]["timestamp"], "|", scenes[0]["phaseName"])
    print("   Last scene:", scenes[-1]["timestamp"], "|", scenes[-1]["phaseName"])
    
    print("4. Platform Content Adapted:")
    for p in ["youtubeShorts", "instagramReels", "tiktok", "linkedin", "facebook", "x"]:
        assert p in plats, f"Missing platform {p}"
    print("   - YouTube Title:", plats["youtubeShorts"]["videoTitle"])
    print("   - Instagram Reel Hook:", plats["instagramReels"]["reelHook"][:50] + "...")
    print("   - TikTok Native Hook:", plats["tiktok"]["nativeHook"][:50] + "...")
    print("   - LinkedIn Opening:", plats["linkedin"]["professionalOpeningLine"])
    print("   - Facebook Title:", plats["facebook"]["suggestedTitle"])
    print("   - X Thread Count:", len(plats["x"]["thread"]))
    
    print("5. Assets & Checklists:")
    print("   - Alternative Titles:", len(assets["alternativeTitles"]))
    print("   - Formatted SRT Captions Length:", len(assets["captionsTranscript"]), "chars")
    print("   - Props & Gear Items:", len(assets["propsAndTools"]))
    print("   - Verification Flags:", len(assets["verificationNotes"]))

# Verify content changes meaningfully
assert results[ideas[0]]["strategy"]["mainTopic"] != results[ideas[1]]["strategy"]["mainTopic"]
assert results[ideas[1]]["strategy"]["mainTopic"] != results[ideas[2]]["strategy"]["mainTopic"]
assert results[ideas[0]]["script"]["fullSpokenScript"] != results[ideas[1]]["script"]["fullSpokenScript"]
print("\nContent distinctness test across all 3 ideas: PASSED")

# Verify error handling
err_res = httpx.post("http://127.0.0.1:8000/api/v1/generation/idea-suite", json={"idea": "a", "duration": 60})
assert err_res.status_code == 422, f"Expected validation error, got {err_res.status_code}"
print("Invalid/short input error handling test: PASSED (HTTP 422)")
