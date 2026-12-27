"""EcoStitch FastAPI Application.

Main entrypoint for the garment transformation & upcycling backend.
Step 3 Preprocessing pipeline:
  POST /garments/{garment_id}/preprocess
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import garments, local_data, auth, marketplace, try_on, segmentation, measurements, damage, fabric, panels, cutting, stitching
from app.services import local_store

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("ecostitch.main")

app = FastAPI(
    title="EcoStitch Garment Preprocessing API",
    description=(
        "Backend service for EcoStitch sustainable garment transformation. "
        "Handles background removal via rembg, OpenCV reference coin detection, "
        "and SQLite/local file persistence."
    ),
    version="1.0.0",
)

# Include API Routers
app.include_router(auth.router)
app.include_router(cutting.router)
app.include_router(stitching.router)
app.include_router(marketplace.router)
app.include_router(try_on.router)
app.include_router(local_data.router)
app.include_router(segmentation.router)
app.include_router(measurements.router)
app.include_router(damage.router)
app.include_router(fabric.router)
app.include_router(panels.router)
app.include_router(garments.router)


# Authentication protects APIs and assets, not just dashboard visibility.
@app.middleware('http')
async def authentication_boundary(request, call_next):
    import re
    from starlette.responses import JSONResponse
    from app.services import auth_service
    if request.method=='OPTIONS':return await call_next(request)
    origin=request.headers.get('origin')
    allowed={auth.frontend(),'http://localhost:8080','http://127.0.0.1:8080','http://localhost:8000','http://127.0.0.1:8000'}
    if request.method not in ('GET','HEAD','OPTIONS') and origin and origin not in allowed:
        return JSONResponse({'detail':'Request origin is not allowed'},status_code=403)
    protected=request.url.path.startswith(('/local/','/garments/','/marketplace/','/try-on/')) or request.url.path in ('/generate-panels','/generate-ai-mockup','/export-pdf')
    if not protected:
        response=await call_next(request)
        if request.url.path.startswith('/auth/'):
            response.headers['Cache-Control']='no-store'
        return response
    user=auth_service.session_user(auth.token_of(request))
    if not user:return JSONResponse({'detail':'Sign in to continue'},status_code=401)
    if not user.get('profile_complete',True):
        return JSONResponse({'detail':'Confirm your full name before opening your workspace','code':'profile_required'},status_code=403)
    token=auth_service.actor.set(user['id'])
    try:
        identifier=None
        match=re.search(r'/garments/([^/]+)(?:/|$)',request.url.path)
        reserved={'preprocess-image','generate-panels','generate-ai-mockup','export-pdf'}
        if match and match.group(1) not in reserved:identifier=match.group(1)
        if request.method in ('POST','PUT') and request.headers.get('content-type','').startswith('application/json'):
            try:
                body=await request.json()
                if isinstance(body,dict) and isinstance(body.get('garment_id'),str) and re.fullmatch(r'[0-9a-fA-F-]{32,36}',body['garment_id']):identifier=body['garment_id']
            except Exception:pass
        if identifier and not local_store.get_garment_by_id(identifier):
            return JSONResponse({'detail':'Garment not found'},status_code=404)
        downstream = request.url.path in ('/generate-panels','/generate-ai-mockup','/export-pdf') or any(
            part in request.url.path for part in ('/generate-panels','/generate-ai-mockup','/export-pdf',
                '/recommendations','/selection','/product-blueprint','/product-pattern.pdf','/cutting-review','/cutting-pattern.pdf','/stitching-guide'))
        downstream = downstream or (request.method == 'PUT' and request.url.path.endswith('/completion'))
        if downstream and request.method != 'OPTIONS':
            if not identifier:
                return JSONResponse({'detail':'Choose a saved garment and confirm its segmentation first'},status_code=409)
            from app.services.segmentation_store import require_confirmation
            try:
                require_confirmation(identifier)
                from app.services.measurement_store import require_confirmation as require_measurements
                require_measurements(identifier)
                from app.services.damage_store import require_confirmation as require_damage
                require_damage(identifier)
                from app.services.fabric_store import require_confirmation as require_fabric
                require_fabric(identifier)
                if any(part in request.url.path for part in ('/recommendations','/selection','/product-blueprint','/product-pattern.pdf','/export-pdf','/completion','/cutting-review','/cutting-pattern.pdf','/stitching-guide')):
                    from app.services.panel_store import require_confirmation as require_panels
                    require_panels(identifier)
            except ValueError as exc:
                return JSONResponse({'detail':str(exc)},status_code=409)
            if request.method in ('POST','PUT') and request.headers.get('content-type','').startswith('application/json'):
                body=await request.json()
                chosen=body.get('garment_type') if isinstance(body,dict) else None
                if chosen and chosen != local_store.get_garment_by_id(identifier)['garment_type']:
                    return JSONResponse({'detail':'Confirm the changed garment category before continuing'},status_code=409)
        response=await call_next(request)
        response.headers['Cache-Control']='no-store'
        return response
    finally:auth_service.actor.reset(token)


# Enable CORS for frontend applications (Flutter web, local dev, mobile emulators)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[auth.frontend(), "http://127.0.0.1:8080", "http://localhost:8080"],
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1):[0-9]+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Direct Root-level Aliases matching API specifications
@app.post(
    "/generate-panels",
    tags=["Panels & Mockups"],
    summary="Direct root endpoint to generate panels",
)
async def root_generate_panels(payload: garments.GeneratePanelsRequest):
    return await garments.execute_generate_panels(
        garment_id=payload.garment_id,
        garment_type_override=payload.garment_type,
        size_label_override=payload.size_label,
    )


@app.post(
    "/generate-ai-mockup",
    tags=["Panels & Mockups"],
    summary="Direct root endpoint to generate AI mockup",
)
async def root_generate_ai_mockup(payload: garments.GenerateMockupRequest):
    return await garments.execute_generate_ai_mockup(
        garment_id=payload.garment_id,
        image_data=payload.image_data,
        garment_type_override=payload.garment_type,
        size_label_override=payload.size_label,
        photo_cuts=payload.photo_cuts,
    )


@app.post(
    "/export-pdf",
    tags=["Panels & Mockups"],
    summary="Direct root endpoint to export pattern PDF",
)
async def root_export_pdf(payload: garments.ExportPdfRequest):
    return await garments.export_pattern_pdf_endpoint(payload)


@app.on_event("startup")
async def startup_event():
    """Pre-warms the rembg neural network session so first user inference has zero latency."""
    for garment_type in ("t_shirt", "sweater", "pants", "jeans", "maxi_dress"):
        local_store.size_chart(garment_type)
    logger.info("Pre-warming rembg neural network session for instant zero-latency processing...")
    from app.services.preprocessing import get_rembg_session
    try:
        get_rembg_session()
        logger.info("rembg session pre-warmed and ready!")
    except Exception as e:
        logger.warning(f"rembg pre-warm notice: {e}")


@app.get("/", tags=["General"])
async def root():
    """Root metadata endpoint."""
    return {
        "service": "EcoStitch Preprocessing API",
        "version": "1.0.0",
        "status": "online",
        "docs": "/docs",
    }


@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint validating service configuration."""
    with local_store.connection() as db:
        db.execute('SELECT 1').fetchone()
    return {'status':'healthy', 'database':'sqlite', 'storage':'local', 'cloud_required':False}


@app.on_event('shutdown')
def close_model01_worker():
    from app.services.model01_client import client
    client.close()
    from app.services.model02_client import client as pose_client
    pose_client.close()
    from app.services.model03_client import client as damage_client
    damage_client.close()
    from app.services.model04_client import client as fabric_client
    fabric_client.close()



if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
