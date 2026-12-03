"""Deterministic Overlay Generator for EcoStitch Garment Panels.

Renders transparent PNG overlay using Pillow, with panel boundaries,
dashed cut-lines, and swing-tag styled labels (A1, A2, B1...).
"""

import io
import math
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    pt1: Tuple[int, int],
    pt2: Tuple[int, int],
    fill: Tuple[int, int, int, int],
    width: int = 3,
    dash_length: int = 12,
    gap_length: int = 8,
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
        end = min(curr + dash_length, dist)
        sx = int(x1 + ux * curr)
        sy = int(y1 + uy * curr)
        ex = int(x1 + ux * end)
        ey = int(y1 + uy * end)
        draw.line([(sx, sy), (ex, ey)], fill=fill, width=width)
        curr += dash_length + gap_length


def _draw_dashed_polygon(
    draw: ImageDraw.ImageDraw,
    points: List[Tuple[int, int]],
    fill_stroke: Tuple[int, int, int, int],
    width: int = 3,
) -> None:
    """Draws the perimeter of a polygon using dashed line segments."""
    n = len(points)
    for i in range(n):
        _draw_dashed_line(draw, points[i], points[(i + 1) % n], fill_stroke, width=width)


def get_font(size: int = 24) -> ImageFont.ImageFont:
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


def render_panels_overlay(
    computed_panels: List[Dict[str, Any]],
    target_size: Tuple[int, int] = (1024, 1024),
) -> bytes:
    """Renders a transparent PNG containing the deterministic panel cutlines & labels.

    Args:
        computed_panels: List of panel spec dicts (id, shape, dimensions, normalized_rect)
        target_size: (width, height) in pixels

    Returns:
        PNG image bytes of the rendered overlay
    """
    w, h = target_size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    # EcoStitch Palette
    green_deep = (35, 68, 48, 235)       # #234430
    gold_thread = (185, 138, 62, 235)     # #B98A3E
    panel_fill_1 = (35, 68, 48, 45)
    panel_fill_2 = (185, 138, 62, 45)
    cream = (248, 246, 240, 255)

    badge_font = get_font(size=max(18, int(w * 0.026)))
    label_font = get_font(size=max(12, int(w * 0.018)))

    for idx, panel in enumerate(computed_panels):
        panel_id = panel.get("id", f"P{idx+1}")
        panel_name = panel.get("name", "")
        shape = panel.get("shape", "rectangle")
        rect = panel.get("normalized_rect", {"x": 0.2, "y": 0.2, "w": 0.6, "h": 0.6})

        px = int(rect["x"] * w)
        py = int(rect["y"] * h)
        pw = max(int(rect["w"] * w), 40)
        ph = max(int(rect["h"] * h), 40)

        fill_color = panel_fill_1 if idx % 2 == 0 else panel_fill_2
        stroke_color = green_deep if idx % 2 == 0 else gold_thread

        # 1. Render Shape
        if panel.get('outline'):
            pts = [(int(px + x * pw), int(py + y * ph)) for x, y in panel['outline']]
            draw.polygon(pts, fill=fill_color)
            _draw_dashed_polygon(draw, pts, stroke_color, width=3)
        elif shape == "curved_neckline":
            # Bodice with scooped neckline
            neck_drop = int(ph * 0.22)
            pts = [
                (px, py + neck_drop),                       # Left shoulder
                (px + int(pw * 0.35), py + neck_drop),     # Left neckline start
                (px + pw // 2, py + int(ph * 0.35)),       # Scoop center
                (px + int(pw * 0.65), py + neck_drop),     # Right neckline start
                (px + pw, py + neck_drop),                 # Right shoulder
                (px + pw, py + ph),                        # Bottom right
                (px, py + ph),                             # Bottom left
            ]
            draw.polygon(pts, fill=fill_color)
            _draw_dashed_polygon(draw, pts, stroke_color, width=3)

        elif shape == "trapezoid":
            # Trapezoid (e.g. sleeves or skirt tiers)
            dim = panel.get("dimensions_cm", {})
            top_w = dim.get("top_width", pw)
            bot_w = dim.get("bottom_width", pw)
            ratio = float(top_w) / max(float(bot_w), 1.0)
            ratio = min(max(ratio, 0.4), 1.6)

            if ratio <= 1.0:
                top_inset = int(pw * (1.0 - ratio) * 0.5)
                pts = [
                    (px + top_inset, py),
                    (px + pw - top_inset, py),
                    (px + pw, py + ph),
                    (px, py + ph),
                ]
            else:
                bot_inset = int(pw * (1.0 - (1.0 / ratio)) * 0.5)
                pts = [
                    (px, py),
                    (px + pw, py),
                    (px + pw - bot_inset, py + ph),
                    (px + bot_inset, py + ph),
                ]

            draw.polygon(pts, fill=fill_color)
            _draw_dashed_polygon(draw, pts, stroke_color, width=3)

        else:
            # Rectangle
            pts = [
                (px, py),
                (px + pw, py),
                (px + pw, py + ph),
                (px, py + ph),
            ]
            draw.polygon(pts, fill=fill_color)
            _draw_dashed_polygon(draw, pts, stroke_color, width=3)

        # 2. Render Panel Badge (A1, A2, B1...)
        cx = px + pw // 2
        cy = py + ph // 2
        badge_radius = max(24, int(w * 0.032))

        # Badge shadow & circle
        draw.ellipse(
            [
                (cx - badge_radius - 2, cy - badge_radius - 2),
                (cx + badge_radius + 2, cy + badge_radius + 2),
            ],
            fill=(0, 0, 0, 60),
        )
        draw.ellipse(
            [
                (cx - badge_radius, cy - badge_radius),
                (cx + badge_radius, cy + badge_radius),
            ],
            fill=green_deep,
            outline=gold_thread,
            width=2,
        )

        # Badge text
        try:
            bbox = badge_font.getbbox(panel_id)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        except Exception:
            tw, th = 20, 16

        draw.text(
            (cx - tw // 2, cy - th // 2 - 2),
            panel_id,
            fill=cream,
            font=badge_font,
        )

        # 3. Render Panel Name tag
        if panel_name and ph > 100:
            try:
                name_bbox = label_font.getbbox(panel_name)
                nw = name_bbox[2] - name_bbox[0]
                nh = name_bbox[3] - name_bbox[1]
            except Exception:
                nw, nh = 60, 12

            ny = cy + badge_radius + 6
            tag_box = [
                (cx - nw // 2 - 8, ny - 2),
                (cx + nw // 2 + 8, ny + nh + 4),
            ]
            draw.rounded_rectangle(tag_box, radius=6, fill=(35, 68, 48, 220), outline=gold_thread, width=1)
            draw.text(
                (cx - nw // 2, ny),
                panel_name,
                fill=cream,
                font=label_font,
            )

    output = io.BytesIO()
    overlay.save(output, format="PNG")
    return output.getvalue()
