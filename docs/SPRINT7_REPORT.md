# Sprint 7 — Personalized stitching guides

Implementation and automated verification are complete. Browser acceptance is deferred to the user, as explicitly requested; no fresh Sprint 7 screenshots or 100% visual-acceptance claim is made. Stop after Sprint 7.

## Delivered

Stored English recipes cover all 10 active families and 12 supported catalogue sizes: tote (two sizes), mini tote, zipper pouch (two sizes), cushion cover, placemat, coaster, table runner, scarf, bookmark and patchwork patch. They include tools, materials, panel references, ordered assembly, allowances, preparation, finishing and fabric guidance. Review means engineering consistency review, not independent sewing-expert or sewn-sample validation.

After explicit cutting confirmation, the interface offers a stored guide or on-request local personalization. GET/navigation never invokes the LLM. Original predictions/facts remain separate from the selected wording. Ownership checks, immutable records, validated caching, cutting/source revision checks and stale-write rejection protect persistence. Upstream corrections invalidate access to old guides. Missing runtime/model, low RAM, busy inference, invalid output and timeouts return the stored guide.

Personalization deliberately selects reviewed wording variants; the server reconstructs the final JSON. The model cannot supply new measurements, quantities, supplies or assembly steps. All applicable fabric tips are required. This is constrained personalization, not free-form generation or an independently verified sewing advisor. A selected wording variant is not evidence of improved construction quality.

## Local installation and measured performance

Installed the officially signed **Ollama Inc.** Windows package, version **0.40.26**, at `E:\EcoStitch-local\ollama`. Download/cache/temp/log/model files for this work are on E:. The requested `qwen3:1.7b` tag downloaded successfully: 1,359,293,444 bytes; digest `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`. Ollama model storage is persistently configured to E:. Windows retains small installer registration/application metadata on C:; the repository remains in its existing location. Neither Python environment was modified.

Configuration: local loopback API, cloud disabled, CPU only, four threads, 2,048 context tokens, 384 output tokens, thinking disabled, temperature zero, 90-second timeout, one parallel request/loaded model and `keep_alive: 0`. Idle isolated vision workers are released; a shared lock serializes vision/rembg and local LLM requests within the deployed single API process. Both chat and explicit unload requests request unloading.

Hardware: Intel Core i5-1235U, 12 logical processors, 7,916.49 MB visible RAM. One cold offline diagnostic used the real confirmed repository-shirt fixture and Pocket tote product after regressions finished. The diagnostic temporarily bypassed the 2,500 MB application memory floor **in its separate process only**; production configuration remained unchanged. This distinction matters: the loaded laptop had only about 1.2 GB free, so its normal application correctly selected the stored fallback.

| Observation | Actual result |
|---|---:|
| Cold personalized guide, including loading/unload request | 34.140 s |
| Ollama-reported loading time | 9.336 s |
| Output / prompt tokens | 164 / 929 |
| Generation rate, excluding prompt/loading | 11.26 tokens/s |
| Sampled peak aggregate Ollama server + runner working set | 1,473.78 MB / 1.44 GiB |
| Sampled peak aggregate private committed memory | 1,755.39 MB / 1.71 GiB |
| Live stored-guide HTTP request | 1.124 s |
| Live stored-guide cache hit | 0.709 s |
| Installed-model low-memory fallback HTTP request | 1.542 s |

RAM sampling: 63 process samples at approximately 0.5-second intervals. Working set is resident RAM; private commit also includes pageable allocations. These are aggregate process measurements, not total system usage or an exact continuous peak. Client/API RSS is recorded separately in the evidence. After generation, `/api/ps` returned `models: []`, and the measured runner exited. Ollama logged an unsuccessful optional GPU-discovery probe, then selected CPU; the actual CPU generation succeeded.

## Stored versus actual local output

The measured guide retained all seven steps in order, identical locked project facts (including dimensions, quantities and layout), and identical materials. Only reviewed wording changed. Mean instruction length was 21.86 words per step for stored beginner wording versus 15.43 for the selected wording. This is a descriptive length comparison, not a human readability score. No physical sewing, strength, fit or user-study evaluation was performed; one successful sample does not establish reliability across all products.

Keep **stored guides as the default** on this laptop. Optional local wording selection works, but its 34-second latency and memory demand provide limited benefit over the immediate stored guide. The normal app requires 2,500 MB available RAM and will retain fallback under current memory pressure. Existing user documents/browser tabs were not force-closed. Only the newly installed idle Ollama GUI was closed during cleanup; its API was restarted with E: settings.

## Tests and evidence

| Check | Result |
|---|---|
| Full AI Python regression | 248 passed / 806.341 s |
| Original application regression | 95 passed / 113.375 s |
| Final focused guide tests | 10 passed / 57.824 s |
| Node UI/rendering regression | 14 passed / 276.308 ms |
| JavaScript syntax | Passed |
| Live stored/cache/unavailable/low-memory flows | Passed |
| Actual local guide, fact preservation, unload | Passed, one diagnostic sample |
| Desktop/mobile browser acceptance | Not executed; user chose to verify |
| Physical sewing, fitted accuracy, human readability study | Not executed |

The full AI run began before final tip/tool and cache-hardening refinements. The final focused run covers those refinements, including all-size prompt budgets, unsupported outputs, incorrect order, invalid JSON, timeout/unload, memory guard, thread exclusion, cache, persistence, ownership and upstream/racing changes. The original sibling worktree remains clean; no model retraining, paid APIs, new Python dependencies or later-sprint features were introduced.

Evidence: [evaluation.json](evidence/sprint7/evaluation.json), [actual measured guide](evidence/sprint7/measured-guide.json). Raw logs, RAM samples, the complete diagnostic output and downloads remain under `E:\EcoStitch-local`; credentials, uploaded data and weights are excluded from Git. These artifacts support functional correctness, modular design, resource evaluation, robustness and honest limitation reporting for the FYP rubric; they do not imply a rubric score.

## Changed files

- Knowledge/config: `config/stitching_guides.json`, `config/stitching_llm.json`.
- Services: `stitching_guides.py`, `stitching_llm.py`, `stitching_store.py`, `inference_budget.py`, `runtime_memory.py`.
- API/inference hooks: `app/routers/stitching.py`, `app/main.py`, `model01_client.py`, `segmentation.py`, `preprocessing.py`.
- UI: `web/stitching-guide.js`, `web/cutting-review.js`, `web/index.html`, `web/recommendations.css`.
- Scripts: `build_stitching_guides.py`, `evaluate_stitching.py`, `start_local_ollama.ps1`.
- Tests/docs: `test/test_stitching.py`, `test/stitching_ui.test.cjs`, `AGENTS.md`, `PROGRESS.md`, this report, setup instructions and evidence.

## User acceptance and Git reference

Refresh AI V1 on port 8081. Select a feasible product, generate/review/confirm cutting, then choose **Show stored guide**. Check panels, materials and numbered steps on desktop/mobile. Optionally request local personalization; low available RAM should visibly retain the stored guide. Changing upstream reviews should require cutting confirmation again.

Setup and reproduction: [STITCHING_SETUP.md](STITCHING_SETUP.md). Branch: `ai-v1/hybrid-panels`; implementation review tag: `ai-v1-sprint7-review`. Publication SHA and remote verification are recorded in `PROGRESS.md` after commit. Remaining acceptance: the user's desktop/mobile check. No subsequent sprint started.
