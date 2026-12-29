# Optional hosted Try-on Studio

The official Space is https://huggingface.co/spaces/fashn-ai/fashn-vton-1.5. Successful real inference was verified before application integration. This academic demo depends on a third-party free GPU queue; availability and quotas are not guaranteed.

## Isolated client on E:

No local model weights, Torch environment or paid API is needed. The existing application Python environments remain unchanged. Install only the HTTP/Gradio client in a separate environment:

```powershell
$env:TEMP='E:\EcoStitch-local\temp'
$env:TMP=$env:TEMP
$env:PIP_CACHE_DIR='E:\EcoStitch-local\pip-cache'
python -m venv E:\EcoStitch-local\sprint10-env
& E:\EcoStitch-local\sprint10-env\Scripts\python.exe -m pip install -r requirements-try-on.txt
$env:ECOSTITCH_VTON_PYTHON='E:\EcoStitch-local\sprint10-env\Scripts\python.exe'
$env:ECOSTITCH_TRY_ON_DIR='E:\EcoStitch-local\try-on-private'
```

These paths are the configured Windows defaults. Set the two `ECOSTITCH_` variables in the API server environment when using other locations/platforms. New input/result images and per-request download caches stay on E:; small owner/job metadata stays in the existing AI SQLite database. Legacy preparations remain readable. Temporary provider downloads are deleted after import; local originals/results persist until their owner deletes the preparation and associated previews.

Optional authentication: set `ECOSTITCH_HF_TOKEN` only in the server process environment before starting the API. Never put it in JavaScript, requests from the browser, tracked configuration, logs or screenshots. Without it, requests use the public service anonymously. Quota errors require waiting for the provider's renewal; no automatic inference resubmission or paid upgrade is performed.

## Usage

Open AI V1 at http://127.0.0.1:8081/ and select **Try-on** in the signed-in account bar. Upload a person photograph and either a garment photograph or select an owned garment. Choose tops, bottoms or one-pieces and flat-lay/model photo type. Read and explicitly check external-processing consent, then generate. No photographs are sent on page opening or selection.

The browser sends inputs to the authenticated local API; only an explicitly consented generation sends the two sanitized images to the official Space. EXIF orientation is applied, metadata is stripped through JPEG re-encoding, and images are bounded to 6 MB / 25 megapixels with a 1,600-pixel preparation limit. External processing/retention is controlled by Hugging Face/FASHN; deleting local files does not promise remote deletion.

The studio shows queued, processing, completed or failed states. Completed previews can be viewed side by side, marked saved privately and downloaded. Mobile layouts stack vertically. History and private image routes enforce ownership. Preparations can be deleted together with their previews after active generation finishes.

## Endpoint and limits

`config/try_on.json` records the tested Space revision and `/try_on` contract: 20 sampling steps, guidance 1.5, seed 42, segmentation-free true; the remote implementation fixes one output. The remote host controls future code/weight revisions. Tested client: `gradio_client==2.7.2`.

One local worker serializes hosted jobs, with one pending job per owner and three globally. Each remote job has a 180-second inference deadline and a 240-second parent-process bound. No application-level automatic resubmission occurs. Jobs/results persist; an application restart marks unfinished jobs failed when read instead of claiming completion or silently submitting them again. This is a single-API-process research queue, not a distributed production scheduler.

API: existing `/try-on/inputs` preparation/read/delete routes; `GET /try-on/inputs` lists own preparations; `POST /try-on/jobs` requires strict boolean `remote_processing_consent: true`; GET job/history, POST job `/save`, and owner-only GET job `/image?download=true`. An optional `project_id` must identify an owned project; no segmentation, measurement or cutting confirmation is required, and no core project state is modified.

## Verification limitations

Successful automated hosted tests covered tops. A subsequent bottoms request reached the free GPU quota and correctly failed without an output; further calls stopped, so one-pieces was not attempted. Category enums and routing are tested, but actual bottoms/one-piece image quality remains unverified. The preview may alter body shape, details, texture, identity, occlusion or background; it is not a physical fit/size guarantee.

Public report evidence uses official demo inputs/outputs only. Screenshots containing the user's selected photographs remain local under `E:\EcoStitch-local\sprint10` and are not committed to Git. See `SPRINT10_REPORT.md` for measured timings and actual test results.
