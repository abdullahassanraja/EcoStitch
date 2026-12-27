# Local stitching guides

Stored guides work without Ollama. In the AI V1 application, select a feasible product, generate and explicitly confirm its cutting layout, then choose **Show stored guide** or **Personalize with local Qwen**. Opening the page never starts LLM inference.

## E: installation

The authorized official Windows installer is downloaded from https://ollama.com/download/windows and its Authenticode signer must be **Ollama Inc.**, status **Valid**. Install into `E:\EcoStitch-local\ollama`, with installer/temporary files under `E:\EcoStitch-local`. Keep model storage at `E:\EcoStitch-local\models`. Do not install packages into either application's Python environment.

Start the local API from the AI worktree:

```powershell
.\scripts\start_local_ollama.ps1
& E:\EcoStitch-local\ollama\ollama.exe pull qwen3:1.7b
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

The launcher uses loopback only, disables Ollama cloud access, sets E: model/temp/log paths, permits one loaded model and one parallel request, and defaults to unloading after use. Ollama itself is separate from the original application and its virtual environment. Windows may retain small installer registration/shortcut metadata on the system drive.

## CPU and memory limits

`config/stitching_llm.json` fixes `qwen3:1.7b`, thinking off, CPU inference, four threads, 2,048-token context, 384 output tokens, temperature zero and a 90-second request timeout. Generation releases idle isolated vision workers and shares a lock with vision/rembg inference. Later vision requests restart their workers lazily.

Generation requires at least 2,500 MB of available system RAM after idle workers are released. This conservative guard protects an 8 GB laptop; close unnecessary applications if the interface reports low available memory. Do not terminate someone else's work to free RAM. The stored guide remains available on missing runtime/model, low memory, busy inference, timeout or invalid output.

Both the chat request and explicit unload request use `keep_alive: 0`. Check unloading with:

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/ps
```

An empty `models` list means no model is currently loaded. Cache hits run no LLM inference. Failed personalization is not cached as a successful personalized guide, so installing the runtime or freeing memory permits a later retry.

## Validation and limits

Personalization selects among reviewed English wording variants. The server reconstructs the guide from the knowledge base; generated free text, altered numbers, extra panels, changed assembly order and missing applicable fabric guidance are rejected. All dimensions, quantities, supplies, allowance values and layout facts remain locked. This is intentionally constrained personalization, not unrestricted instruction generation.

Ten active families and twelve catalogue sizes are covered. Engineering consistency checks do not establish physical sewing quality, strength, fit or independently reviewed sewing expertise. Quick/manual measurement limitations remain visible. Follow garment care instructions, check real cut pieces and test stitches on scrap.

Official references: [Windows installation](https://docs.ollama.com/windows), [Qwen3-1.7B](https://ollama.com/library/qwen3:1.7b), [local API](https://docs.ollama.com/api/introduction).
