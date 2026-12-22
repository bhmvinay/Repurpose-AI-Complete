# Live Project Human Evaluation Protocol (Creator Time & Usability Study)

**No CSV reading required.** Participants simply use the **working Repurpose AI web app** vs. their **usual manual workflow**.  
**Time needed:** ~15–20 minutes per participant (`n = 5` pilot, or more if available).

---

## 1. Setup (Before Starting)
1. Start the app locally (backend + frontend):
   ```powershell
   .\run.ps1
   ```
   *(Frontend runs at `http://localhost:3000`; backend API at `http://localhost:8000`.)*
2. Use the same **3 short source texts (~3 min read / ~400 words each)**:
   - **T1:** Tech/tutorial article or transcript
   - **T2:** Conversational/interview transcript
   - **T3:** News/editorial snippet
3. Each participant produces the same **5 publish-ready outputs** per task:
   - Short summary + Instagram caption + X post + LinkedIn post + 10 hashtags.

## 2. Counterbalanced Order (Already Pre-Filled in `APP_USER_STUDY_FORM.csv`)
- **P01, P03, P05:** Start with **`manual`**, then **`app`**.
- **P02, P04:** Start with **`app`**, then **`manual`**.

## 3. What to Record in `APP_USER_STUDY_FORM.csv` (For Each Task)
- **`time_minutes`**: Minutes from start until all 5 outputs are **ready to publish** (include editing/fixing time).
- **`effort_1_to_5`**: `1` = very easy, `5` = very hard.
- **`edits_needed`**: Number of manual corrections made before accepting the outputs.
- **`tone_fit_1_to_5`**: How well captions matched Instagram/X/LinkedIn tone (`1` = poor, `5` = great).
- **`factual_ok_yes_no`**: Did the final summary/captions stay factually faithful to the source? (`yes` / `no`).
- **`would_publish_yes_no`**: Would you actually publish these outputs as-is? (`yes` / `no`).

## 4. When Done
Save `APP_USER_STUDY_FORM.csv` and run (or just tell me **"done"**):
```powershell
backend\.venv\Scripts\python.exe backend\scripts\analyze_app_user_study.py
```
This outputs `results/revision/app_user_study/app_user_study_results.json` with paired differences (`manual − app`), mean ± SD, 95% bootstrap CIs (`10,000` resamples, `seed=42`), Wilcoxon signed-rank `p`-values, factual-OK %, and publish-ready % — ready to fold straight into the 6-page IEEE paper!
