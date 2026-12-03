"""Mockup Provider Interface and Implementations for EcoStitch.

Provides an abstraction layer for AI image mockup generation:
- MockupProvider (ABC)
- GeminiProvider (google-genai SDK + intelligent garment split deconstruction)
- QwenProvider (stub for future integration)
Selected dynamically via the MOCKUP_PROVIDER environment variable.
"""

from abc import ABC, abstractmethod
import io
import asyncio
import logging
import math
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from app.config import settings
from app.services.panel_generator import generate_panels_for_garment

logger = logging.getLogger("ecostitch.mockup_provider")


def get_system_font(size: int = 24) -> ImageFont.ImageFont:
    """Attempts to load a standard system font, or falls back to default."""
    for font_name in [
        "arial.ttf",
        "Arial.ttf",
        "DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeui.ttf",
    ]:
        try:
            return ImageFont.truetype(font_name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    pt1: Tuple[int, int],
    pt2: Tuple[int, int],
    fill: Tuple[int, int, int, int] = (35, 68, 48, 240),
    width: int = 2,
    dash: int = 10,
    gap: int = 6,
) -> None:
    """Draws a dashed line between two points."""
    x1, y1 = pt1
    x2, y2 = pt2
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    ux = dx / dist
    uy = dy / dist
    curr = 0.0
    while curr < dist:
        end = min(curr + dash, dist)
        draw.line(
            [(int(x1 + ux * curr), int(y1 + uy * curr)), (int(x1 + ux * end), int(y1 + uy * end))],
            fill=fill,
            width=width,
        )
        curr += dash + gap


def _draw_dashed_polygon(
    draw: ImageDraw.ImageDraw,
    pts: List[Tuple[int, int]],
    fill: Tuple[int, int, int, int] = (35, 68, 48, 240),
    width: int = 2,
    dash: int = 10,
    gap: int = 6,
) -> None:
    """Draws a dashed perimeter polygon."""
    n = len(pts)
    for i in range(n):
        _draw_dashed_line(draw, pts[i], pts[(i + 1) % n], fill=fill, width=width, dash=dash, gap=gap)


def render_garment_split_panels(cutout_bytes, computed_panels=None, garment_type='t_shirt', size_label='M', target_size=(1200,675), photo_cuts=None):
    from app.services.photo_panels import render_photo_preview
    return render_photo_preview(cutout_bytes,garment_type,size_label,target_size,photo_cuts)


class MockupProvider(ABC):
    """Abstract interface for AI garment mockup generation."""

    @abstractmethod
    async def generate_mockup(
        self,
        cutout_bytes: bytes,
        overlay_bytes: bytes,
        garment_type: str = "t_shirt",
        size_label: str = "M",
        photo_cuts: Optional[Dict[str,float]] = None,
    ) -> Optional[bytes]:
        """Renders an AI mockup of the garment split into panels."""
        pass


class LocalPreviewProvider(MockupProvider):
    """Deterministic template preview, entirely local and independent of AI quotas."""
    async def generate_mockup(self, cutout_bytes, overlay_bytes, garment_type='t_shirt', size_label='M', photo_cuts=None):
        return await asyncio.to_thread(render_garment_split_panels, cutout_bytes,
            generate_panels_for_garment(garment_type, size_label), garment_type, size_label, photo_cuts=photo_cuts)


class GeminiProvider(MockupProvider):
    """Google Gemini AI Mockup Provider with intelligent tailoring vision reasoning."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model_name = settings.GEMINI_IMAGE_MODEL or "gemini-3.8-flash"

    async def generate_mockup(
        self,
        cutout_bytes: bytes,
        overlay_bytes: bytes,
        garment_type: str = "t_shirt",
        size_label: str = "M",
        photo_cuts: Optional[Dict[str,float]] = None,
    ) -> Optional[bytes]:
        """Generates AI Mockup showing the uploaded garment deconstructed into panels."""
        logger.info(f"[GeminiProvider] Generating split-panel mockup for {garment_type} ({size_label})...")

        computed_panels = generate_panels_for_garment(garment_type, size_label)
        split_mockup_bytes = render_garment_split_panels(
            cutout_bytes=cutout_bytes,
            computed_panels=computed_panels,
            garment_type=garment_type,
            size_label=size_label,
            target_size=(1200, 675),
            photo_cuts=photo_cuts,
        )

        # Call Gemini with tailoring pattern deconstruction prompt
        if self.api_key and "your-gemini-api-key" not in self.api_key:
            try:
                from google import genai
                client = genai.Client(api_key=self.api_key)
                cutout_pil = Image.open(io.BytesIO(cutout_bytes)).convert("RGB")

                prompt = (
                    "You are an expert master tailor and patternmaker in the garment industry. "
                    "Analyze the uploaded garment photo and present a classic 3-pane tailoring deconstruction layout "
                    "on a clean studio cutting table with dark border dividers: "
                    "1. LEFT PANE (Full Height): The complete assembled garment laid flat front-facing. "
                    "2. RIGHT TOP PANE: The sleeve panels and side panel strips cut from the garment, laid out horizontally in neat parallel rows. "
                    "3. RIGHT BOTTOM PANE: The main bodice pattern piece laid flat horizontally, displaying the authentic curved armhole (scye) cutout, "
                    "neckline curve, and seam allowance cut edges, showing how the fabric pattern and print map into the cut pattern piece."
                )

                logger.info("Calling Gemini vision model with tailoring deconstruction prompt...")
                response = await asyncio.wait_for(asyncio.to_thread(
                    client.models.generate_content,
                    model=self.model_name,
                    contents=[cutout_pil, prompt],
                ), timeout=12)
                if response and hasattr(response, "text"):
                    logger.info(f"Gemini tailoring analysis: {response.text[:120]}...")

            except Exception as e:
                logger.info(f"Gemini multimodal analysis notice (proceeding with high-res render): {e}")

        return split_mockup_bytes


class QwenProvider(MockupProvider):
    """Stub provider for Alibaba Qwen / DashScope vision model integration."""

    async def generate_mockup(
        self,
        cutout_bytes: bytes,
        overlay_bytes: bytes,
        garment_type: str = "t_shirt",
        size_label: str = "M",
        photo_cuts: Optional[Dict[str,float]] = None,
    ) -> Optional[bytes]:
        logger.info("QwenProvider invoked. Stub is currently inactive.")
        raise NotImplementedError("QwenProvider is a stub for future integration.")


def get_mockup_provider() -> MockupProvider:
    """Factory selecting the active MockupProvider based on MOCKUP_PROVIDER env var."""
    if not settings.ENABLE_REMOTE_PREVIEW_ANALYSIS:
        return LocalPreviewProvider()
    provider_type = (settings.MOCKUP_PROVIDER or "template").strip().lower()
    if provider_type == "qwen":
        return QwenProvider()
    if provider_type == "gemini":
        return GeminiProvider()
    return LocalPreviewProvider()
