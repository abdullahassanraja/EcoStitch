"""Panel Decomposition and Pattern Computation Service for EcoStitch.

Generates deterministic panel geometry (curved neckline, trapezoid, rectangle)
with metric (cm) and imperial (in) dimensions based on garment_type and size_label.
"""

from typing import Any, Dict, List, Optional

SIZE_SCALE_FACTORS = {
    "XS": 0.88,
    "S": 0.94,
    "M": 1.00,
    "L": 1.08,
    "XL": 1.16,
    "XXL": 1.24,
}

CM_TO_INCH = 1.0 / 2.54


def cm_to_in(val: float) -> float:
    """Converts centimeters to inches rounded to 1 decimal place."""
    return round(val * CM_TO_INCH, 1)


def _generate_template_panels(
    garment_type: Optional[str] = None,
    size_label: Optional[str] = None,
    pixel_diameter: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Generates structured non-overlapping panel decomposition specs for a garment.

    Follows apparel manufacturing marker standards where all pattern pieces are laid out flat
    on a cutting marker with dedicated cutting space, zero collision/overlap, and clear grainline alignment.

    Each panel includes:
    - id: Unique code (A1, A2, B1, B2, C1, etc.)
    - name: Human-readable pattern piece name
    - shape: 'curved_neckline' | 'trapezoid' | 'rectangle'
    - dimensions_cm: Width/height/top/bottom measurements in cm
    - dimensions_in: Measurements converted to inches
    - normalized_rect: Non-overlapping relative coordinates (0..1) on cutting mat
    - color: Hex color for UI / rendering
    - notes: Tailoring cutting instructions
    """
    g_type = (garment_type or "t_shirt").lower().strip()
    s_label = (size_label or "M").upper().strip()
    scale = SIZE_SCALE_FACTORS.get(s_label, 1.0)

    # Base templates according to garment category
    if g_type in ("pants", "jeans"):
        # Presentation coordinates are a schematic, not a cutting/nesting solution.
        specs = [
            ("A1", "Front Left Leg", "trapezoid", 30, 78, .06, .10, .21, .57),
            ("A2", "Front Right Leg", "trapezoid", 30, 78, .30, .10, .21, .57),
            ("B1", "Back Left Leg", "trapezoid", 30, 78, .56, .10, .18, .57),
            ("B2", "Back Right Leg", "trapezoid", 30, 78, .78, .10, .18, .57),
            ("C1", "Waistband", "rectangle", 84, 5, .06, .79, .48, .09),
            ("D1", "Left Pocket", "trapezoid", 16, 17, .62, .76, .14, .15),
            ("D2", "Right Pocket", "trapezoid", 16, 17, .82, .76, .14, .15),
        ]
        panels = []
        for code, name, shape, width, height, x, y, w, h in specs:
            dims = {"width": round(width * scale, 1), "height": round(height * scale, 1)}
            if shape == "trapezoid":
                dims.update(top_width=dims["width"], bottom_width=round(width * .72 * scale, 1))
            panels.append({
                "id": code, "name": name, "shape": shape,
                "dimensions_cm": dims,
                "dimensions_in": {key: cm_to_in(value) for key, value in dims.items()},
                "normalized_rect": {"x": x, "y": y, "w": w, "h": h},
                "color": "#34536E", "notes": "Cut 1; paired pieces are mirrored" if code != "C1" else "Cut 1 waistband",
            })
        return panels

    elif g_type == "maxi_dress":
        # Maxi Dress layout (Non-overlapping cutting marker)
        w_bodice = round(48.0 * scale, 1)
        h_bodice = round(40.0 * scale, 1)
        w_skirt_top = round(52.0 * scale, 1)
        w_skirt_bot = round(85.0 * scale, 1)
        h_skirt = round(88.0 * scale, 1)

        return [
            {
                "id": "A1",
                "name": "Front Bodice",
                "shape": "curved_neckline",
                "dimensions_cm": {
                    "width": w_bodice,
                    "height": h_bodice,
                    "top_width": round(w_bodice * 0.85, 1),
                    "bottom_width": w_bodice,
                },
                "dimensions_in": {
                    "width": cm_to_in(w_bodice),
                    "height": cm_to_in(h_bodice),
                    "top_width": cm_to_in(round(w_bodice * 0.85, 1)),
                    "bottom_width": cm_to_in(w_bodice),
                },
                "normalized_rect": {"x": 0.06, "y": 0.06, "w": 0.42, "h": 0.27},
                "color": "#234430",
                "notes": "Cut 1 with curved scoop neckline",
            },
            {
                "id": "A2",
                "name": "Back Bodice",
                "shape": "rectangle",
                "dimensions_cm": {
                    "width": w_bodice,
                    "height": h_bodice,
                },
                "dimensions_in": {
                    "width": cm_to_in(w_bodice),
                    "height": cm_to_in(h_bodice),
                },
                "normalized_rect": {"x": 0.52, "y": 0.06, "w": 0.42, "h": 0.27},
                "color": "#B98A3E",
                "notes": "Cut 1 straight neckline",
            },
            {
                "id": "C1",
                "name": "Tie Belt / Straps",
                "shape": "rectangle",
                "dimensions_cm": {
                    "width": 140.0,
                    "height": 6.0,
                },
                "dimensions_in": {
                    "width": cm_to_in(140.0),
                    "height": cm_to_in(6.0),
                },
                "normalized_rect": {"x": 0.08, "y": 0.36, "w": 0.84, "h": 0.06},
                "color": "#B98A3E",
                "notes": "Cut 2 straps or 1 continuous sash",
            },
            {
                "id": "B1",
                "name": "Main Skirt Tier",
                "shape": "trapezoid",
                "dimensions_cm": {
                    "width": w_skirt_bot,
                    "height": h_skirt,
                    "top_width": w_skirt_top,
                    "bottom_width": w_skirt_bot,
                },
                "dimensions_in": {
                    "width": cm_to_in(w_skirt_bot),
                    "height": cm_to_in(h_skirt),
                    "top_width": cm_to_in(w_skirt_top),
                    "bottom_width": cm_to_in(w_skirt_bot),
                },
                "normalized_rect": {"x": 0.10, "y": 0.45, "w": 0.80, "h": 0.50},
                "color": "#3B7A57",
                "notes": "Cut 2 (Front & Back tiers)",
            },
        ]

    else:
        # Default: T-Shirt / Sweater layout (Industry Standard Non-Overlapping Cutting Marker)
        chest_w = round(52.0 * scale, 1)
        body_h = round(70.0 * scale, 1)
        sleeve_top = round(24.0 * scale, 1)
        sleeve_bot = round(18.0 * scale, 1)
        sleeve_h = round(22.0 * scale, 1)
        collar_w = round(42.0 * scale, 1)

        return [
            {
                "id": "C1",
                "name": "Ribbed Neckband",
                "shape": "rectangle",
                "dimensions_cm": {
                    "width": collar_w,
                    "height": 3.5,
                },
                "dimensions_in": {
                    "width": cm_to_in(collar_w),
                    "height": cm_to_in(3.5),
                },
                "normalized_rect": {"x": 0.16, "y": 0.05, "w": 0.68, "h": 0.07},
                "color": "#B98A3E",
                "notes": "Cut 1 cross-grain ribbing",
            },
            {
                "id": "A1",
                "name": "Front Bodice",
                "shape": "curved_neckline",
                "dimensions_cm": {
                    "width": chest_w,
                    "height": body_h,
                    "top_width": round(chest_w * 0.85, 1),
                    "bottom_width": chest_w,
                },
                "dimensions_in": {
                    "width": cm_to_in(chest_w),
                    "height": cm_to_in(body_h),
                    "top_width": cm_to_in(round(chest_w * 0.85, 1)),
                    "bottom_width": cm_to_in(chest_w),
                },
                "normalized_rect": {"x": 0.06, "y": 0.16, "w": 0.42, "h": 0.52},
                "color": "#234430",
                "notes": "Cut 1 with curved scoop neckline",
            },
            {
                "id": "A2",
                "name": "Back Bodice",
                "shape": "rectangle",
                "dimensions_cm": {
                    "width": chest_w,
                    "height": round(body_h + 2.0, 1),
                },
                "dimensions_in": {
                    "width": cm_to_in(chest_w),
                    "height": cm_to_in(round(body_h + 2.0, 1)),
                },
                "normalized_rect": {"x": 0.52, "y": 0.16, "w": 0.42, "h": 0.52},
                "color": "#B98A3E",
                "notes": "Cut 1 straight neckline",
            },
            {
                "id": "B1",
                "name": "Left Sleeve",
                "shape": "trapezoid",
                "dimensions_cm": {
                    "width": sleeve_top,
                    "height": sleeve_h,
                    "top_width": sleeve_top,
                    "bottom_width": sleeve_bot,
                },
                "dimensions_in": {
                    "width": cm_to_in(sleeve_top),
                    "height": cm_to_in(sleeve_h),
                    "top_width": cm_to_in(sleeve_top),
                    "bottom_width": cm_to_in(sleeve_bot),
                },
                "normalized_rect": {"x": 0.08, "y": 0.72, "w": 0.40, "h": 0.23},
                "color": "#3B7A57",
                "notes": "Cut 1 left sleeve",
            },
            {
                "id": "B2",
                "name": "Right Sleeve",
                "shape": "trapezoid",
                "dimensions_cm": {
                    "width": sleeve_top,
                    "height": sleeve_h,
                    "top_width": sleeve_top,
                    "bottom_width": sleeve_bot,
                },
                "dimensions_in": {
                    "width": cm_to_in(sleeve_top),
                    "height": cm_to_in(sleeve_h),
                    "top_width": cm_to_in(sleeve_top),
                    "bottom_width": cm_to_in(sleeve_bot),
                },
                "normalized_rect": {"x": 0.52, "y": 0.72, "w": 0.40, "h": 0.23},
                "color": "#3B7A57",
                "notes": "Cut 1 mirrored right sleeve",
            },
        ]


SUPPORTED_GARMENTS = frozenset(('t_shirt', 'sweater', 'pants', 'jeans', 'maxi_dress'))


def generate_panels_for_garment(garment_type=None, size_label=None, pixel_diameter=None):
    from app.services.panel_geometry import enrich_panels
    garment_type = (garment_type or 't_shirt').lower().strip()
    size_label = (size_label or 'M').upper().strip()
    if garment_type not in SUPPORTED_GARMENTS:
        raise ValueError('Unsupported garment type')
    if size_label not in SIZE_SCALE_FACTORS:
        raise ValueError('Unsupported size label')
    from app.services.local_store import size_panels
    panels = size_panels(garment_type, size_label, _generate_template_panels(garment_type, size_label, pixel_diameter))
    for panel in panels:
        panel['dimensions_in'] = {key:cm_to_in(value) for key,value in panel['dimensions_cm'].items()}
    return enrich_panels(panels)
