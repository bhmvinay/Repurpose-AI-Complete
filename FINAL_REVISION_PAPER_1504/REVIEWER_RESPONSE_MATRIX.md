# Reviewer Response Matrix

## Reviewer 1

| Concern | Correction performed | Final paper section/page | Status |
|---|---|---|---|
| 1. Relevant emerging topic | Preserved the practical digital-creators problem and platform motivation. | I; Sections I and VI | Addressed |
| 2. Detailed architecture and module interactions | Expanded four-layer architecture, inputs, provider routing, service flow, API, storage, and video editing. | III-A through III-G; Fig. 1 | Addressed |
| 3. Explain AI/ML techniques | Added Whisper, T5, GPT/Llama, Sentence-Transformers, DistilBERT, SDXL/SVD, and MMR/quality scoring descriptions. | III-C through III-F | Addressed |
| 4. Supported input types, including text/audio/video and only verified image support | Explicitly retained text, audio, and video; clarified image support is generation/keyframes rather than image-content extraction. | III-B; I | Addressed |
| 5. Processing time, accuracy, resource utilization | Added that no controlled benchmark or resource utilization data was found; retained only operational 18.4 s/212 ms context and no fabricated replacements. | IV-C, V-C, VI-A | Partially Addressed |
| 6. Compare with existing tools | Added commercial comparison for OpusClip, Repurpose.io, and Descript and stated that no controlled comparison was performed. | II-D, Table I | Addressed |
| 7. Illustrative platform examples | Added platform-specific preview figure and platform/tone conditioning description. | III-A, V-E, Fig. 2 | Addressed |
| 8. Consistency, context accuracy, meaning preservation | Added factual-hallucination, faithfulness, and source-preservation limitations. | VI-A through VI-D | Addressed |
| 9. Ethics, copyright, privacy, limitations | Added copyright/ownership, disclosure, third-party API privacy, creator responsibility, and failure-case discussion. | VI-B through VI-D | Addressed |
| 10. Grammar, terminology, figures, references | Replaced redundant title terminology, standardized digital creators, corrected language and methodology claims, enlarged extracted figures, and used complete bibliography entries. | Throughout | Addressed |

## Reviewer 2

| Concern | Correction performed | Final paper section/page | Status |
|---|---|---|---|
| A1. Origin, durations, languages of 50 samples | Added explicit evidence-status statement that source corpus was not found and that no origin/duration/language data can be claimed. | V-C | Partially Addressed |
| A2. Ground-truth transcript/reference procedure | Added that ground-truth transcripts and human reference summaries were not found and must be supplied or created independently. | V-C; VII dataset availability | Partially Addressed |
| A3. Extractive baseline | Removed reproducible T5-versus-extractive claims because the baseline implementation and raw data were unavailable. | V-C | Partially Addressed |
| A4. ROUGE variant/stemming | Added no reproducible ROUGE result claim; described the available evaluation scripts only as needing a real corpus. | V-C | Partially Addressed |
| A5. Caption rater count/rubric/agreement | Added that caption ratings and inter-rater agreement were not found. | V-C | Partially Addressed |
| A6. Hashtag relevance, query count, static baseline/trend index | Added no trend API or trend index implementation and no stored human judgment procedure. | III-D, V-C | Addressed |
| A7. Provider mode | Explicitly documented mock, live, and local modes and the requirement not to use mock output as real evaluation. | III, IV-A | Addressed |
| B1. Platform length/format/tone and preference checks | Documented implementation but stated no compliance, tone-adherence, preference, or rater evidence was found. | V-D | Partially Addressed |
| B2. Manual workflow or tool comparison | Stated no manual-workflow or commercial-tool user study was performed. | V-D | Addressed |
| C1. BART/PEGASUS/GPT-4o baselines | Added that these baselines were not run because a valid corpus and reference summaries were unavailable. | V-C, VII | Addressed |
| C2. Plain-prompt caption baseline | Added no stored plain-prompt caption outputs or ratings. | V-D | Addressed |
| C3. T5 labelled proposed | Changed contribution framing to integration and identified T5-base as pretrained/off-the-shelf. | I, III-D, VI-VII | Addressed |
| D1. Video analysis and 30-second recap | Explicitly identified fixed-proportion clip selection and fixed recap stages as prototype behavior, not content analysis. | III-F, V-E, Fig. 3 | Addressed |
| D2. 30-second moments | Added no transcript/timestamp/key-moment analysis. | V-E | Addressed |
| D3. VAD pre-filter | Documented faster-whisper VAD filtering; explicitly removed custom noise-reduction claims. | III-C | Addressed |
| D4. Content-quality score | Added the real four-component formula and clarified that the dashboard 94/100 value is not measured in this project evidence. | III-E | Addressed |
| D5. Embedding model | Documented all-MiniLM-L6-v2; removed unsupported BERT-for-hashtag-embedding claim. | III-D/E | Addressed |
| D6. Trend data source | Stated no trend API or trend index exists. | III-D, V-C | Addressed |
| D7. Text-to-video limits | Added Replicate/Bytez credential requirement, FFmpeg motion mode, and unavailable quality/time/cost evaluation. | III-F, VI-A | Addressed |
| E1. Multilingual claims | Removed evaluated multilingual claims and explicitly stated English and multilingual evidence were unavailable. | Abstract; V-C; VI-A; VII | Addressed |
| F1. 18.4-second meaning | Correctly identified it as an operational dashboard reading, not a controlled benchmark. | IV-C/V-C | Addressed |
| F2. 212-ms meaning | Identified 212 ms as API latency context, not reconciled end-to-end processing. | V-C | Addressed |
| F3. Per-stage timing/hardware/concurrency/cost | Stated not recorded in available evidence and required in future controlled benchmarks. | V-C, VII | Partially Addressed |
| F4. Cosine similarity | Removed unverified cosine/faithfulness claims and documented all-MiniLM-L6-v2 plus missing random-pair baseline. | III-E, V-C | Addressed |
| F5. Factual consistency/hallucination | Added hallucination/factual-inconsistency limitations and need for future checks. | VI-A through VI-D | Addressed |
| G1. Novelty positioning | Changed to honest integration of pretrained models in a unified workflow. | I, II-E, VII | Addressed |
| G2. Commercial gap | Added OpusClip, Repurpose.io, Descript and stated no comparable system claim was proven. | II-D, Table I | Addressed |
| G3. Citation/table corrections | Removed unsupported table and method claims and replaced doubtful entries with verified commercial/institutional references. | II-E, bibliography | Addressed |
| G4. Recent work | Added Wu, Melnik and a recent survey; did not fabricate additional citations. | II-C, bibliography | Addressed |
| H1-H5. Ethics and limitations | Added copyright, disclosure, privacy, creator responsibility, prototype/unevaluated components, and known implementation failure constraints. | VI-A through VI-D | Addressed |
| Minor: remove textbook equations | Removed central textbook-style WER and processing equations not supported by evidence; retained only implementation quality formula. | III-E | Addressed |
| Minor: terminology/title | Standardized digital creators and corrected redundant System Platform title. | Title and throughout | Addressed |
| Minor: references [3],[11],[13] | Reviewed and retained complete entries available in the revised PDF; unresolved old-source dubious entries were removed or qualified. | References | Addressed |
| Minor: figures readability | Retained extracted architecture, preview, prototype video, recap, and dashboard figures at page width. | Figs. 1-4 | Addressed |
| Minor: per-category results | Stated per-category source data unavailable and removed unsupported per-category claims. | V-C | Addressed |
| Minor: dataset/code availability | Added transparent availability statement. | VII | Addressed |
| Minor: awkward phrasing/placeholders | Removed all manuscript author placeholders and reworded the conclusions. | Throughout | Addressed |

## Reviewer 3

| Concern | Correction performed | Final paper section/page | Status |
|---|---|---|---|
| Good work / positive novelty and organization | Preserved the IEEE structure, technical architecture, and practical contribution. | Throughout | Addressed |
| No additional actionable technical concerns were stated | No unsupported additions were made. | N/A | Addressed |

## Unresolved Items Requiring Author Evidence

- Real 50-sample corpus and reference summaries.
- Ground-truth transcripts and language/duration metadata.
- Raw WER, ROUGE, caption, hashtag, and benchmark data.
- Rater count and inter-rater agreement.
- Platform-compliance and manual-workflow study.
- Controlled GPU/CPU benchmark and API cost records.
