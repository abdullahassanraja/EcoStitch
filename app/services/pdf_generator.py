"""PDF Export Service for EcoStitch Garment CAD Panels and AI Mockups.

Generates a publication-grade 2-page apparel manufacturing tech-pack:
- Page 1: Apparel CAD Specification, Non-Overlapping Pattern Marker, and Bill of Materials (BOM) Table.
- Page 2: Fabric Deconstruction & 3-Pane Tailoring Mockup with Quality Assessment.
Uses ReportLab with dynamic two-pass canvas page numbering ('Page X of Y').
"""

import io
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
)
from reportlab.pdfgen import canvas

logger = logging.getLogger("ecostitch.pdf_generator")


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to dynamically compute and print 'Page X of Y' footers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages: int):
        self.saveState()
        # Top brand accent line
        self.setStrokeColor(colors.HexColor("#234430"))
        self.setLineWidth(1.5)
        self.line(36, A4[1] - 28, A4[0] - 36, A4[1] - 28)

        # Footer divider line
        self.setStrokeColor(colors.HexColor("#D8DCDA"))
        self.setLineWidth(1)
        self.line(36, 42, A4[0] - 36, 42)

        # Footer typography
        self.setFont("Helvetica", 8.5)
        self.setFillColor(colors.HexColor("#5D6B62"))
        self.drawString(36, 28, "EcoStitch Apparel Intelligence • Template panel estimate - schematic overview")
        self.drawRightString(A4[0] - 36, 28, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def render_cad_marker_diagram(
    garment_type: str = "t_shirt",
    size_label: str = "M",
    panels_list: Optional[List[Dict[str, Any]]] = None,
) -> bytes:
    """Renders high-res 2D CAD cutting marker diagram on an industrial grid mat."""
    from PIL import Image as PILImage, ImageDraw, ImageFont
    w, h = 960, 500
    img = PILImage.new("RGBA", (w, h), (247, 244, 237, 255))
    draw = ImageDraw.Draw(img)

    # Grid
    for x in range(20, w - 10, 32):
        draw.line([(x, 15), (x, h - 15)], fill=(225, 218, 202, 120), width=1)
    for y in range(20, h - 10, 32):
        draw.line([(15, y), (w - 15, y)], fill=(225, 218, 202, 120), width=1)
    draw.rectangle([(15, 15), (w - 15, h - 15)], outline=(180, 165, 140, 200), width=2)

    font = ImageFont.load_default()

    if not panels_list:
        from app.services.panel_generator import generate_panels_for_garment
        panels_list = generate_panels_for_garment(garment_type, size_label)

    for p in panels_list:
        r = p.get("normalized_rect", {"x": 0.1, "y": 0.1, "w": 0.3, "h": 0.3})
        px = int(r["x"] * w)
        py = int(r["y"] * h)
        pw = max(int(r["w"] * w), 40)
        ph = max(int(r["h"] * h), 30)
        shape = p.get("shape", "rectangle")
        pid = p.get("id", "P")

        # Fill piece
        if p.get('outline'):
            outline = [(int(px+x*pw), int(py+y*ph)) for x,y in p['outline']]
            draw.polygon(outline, fill=(240,244,241,230), outline=(35,68,48,220), width=2)
        else:
            draw.rectangle([(px, py), (px + pw, py + ph)], fill=(240, 244, 241, 230), outline=(35, 68, 48, 220), width=2)

        # Grainline
        cx, cy = px + pw // 2, py + ph // 2
        draw.line([(cx, cy - 14), (cx, cy + 14)], fill=(185, 138, 62, 220), width=2)

        # Badge
        draw.ellipse([(cx - 12, cy - 12), (cx + 12, cy + 12)], fill=(35, 68, 48, 255))
        draw.text((cx - 5, cy - 5), pid, fill=(255, 255, 255, 255), font=font)

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def generate_tailoring_pattern_pdf(
    garment_id: str = "GMT-CUSTOM",
    garment_type: str = "t_shirt",
    size_label: str = "M",
    panels_list: Optional[List[Dict[str, Any]]] = None,
    cad_diagram_bytes: Optional[bytes] = None,
    mockup_bytes: Optional[bytes] = None,
) -> bytes:
    """Builds and returns a 2-page tailoring CAD pattern and mockup PDF as raw bytes."""
    output_buffer = io.BytesIO()

    if not panels_list:
        from app.services.panel_generator import generate_panels_for_garment
        panels_list = generate_panels_for_garment(garment_type, size_label)

    doc = SimpleDocTemplate(
        output_buffer,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=38,
        bottomMargin=54,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=17,
        leading=21,
        textColor=colors.HexColor('#234430')
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#5D6B62')
    )
    section_head = ParagraphStyle(
        'SectionHead',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#234430')
    )
    meta_label = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#234430')
    )
    meta_val = ParagraphStyle(
        'MetaVal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1E2822')
    )
    tbl_hdr = ParagraphStyle(
        'TableHdr',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
        alignment=1
    )
    tbl_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#1E2822'),
        alignment=1
    )
    note_style = ParagraphStyle(
        'NoteText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.8,
        leading=10.5,
        textColor=colors.HexColor('#4A5550')
    )

    story = []
    avail_w = A4[0] - 72

    # ==========================================
    # PAGE 1: APPAREL CAD PANELS & BOM SPEC
    # ==========================================
    story.append(Paragraph("ECOSTITCH APPAREL CAD SPECIFICATION", title_style))
    story.append(Paragraph("Standard-size template panels - schematic overview", subtitle_style))
    story.append(Spacer(1, 8))

    # Metadata Header Strip
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    meta_data = [
        [
            Paragraph("<b>GARMENT ID:</b>", meta_label), Paragraph(f"#{garment_id}", meta_val),
            Paragraph("<b>CATEGORY:</b>", meta_label), Paragraph(garment_type.replace('_', ' ').title(), meta_val),
            Paragraph("<b>SIZE:</b>", meta_label), Paragraph(size_label.upper(), meta_val),
        ],
        [
            Paragraph("<b>PATTERN STANDARD:</b>", meta_label), Paragraph("Standard-size template estimate", meta_val),
            Paragraph("<b>DATE GENERATED:</b>", meta_label), Paragraph(now_str, meta_val),
            Paragraph("<b>UNITS:</b>", meta_label), Paragraph("Metric (cm)", meta_val),
        ]
    ]
    t_meta = Table(meta_data, colWidths=[105, 95, 75, 95, 80, 72])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F4F7F4')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#D3DFD5')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2ECE4')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))

    # Section 1: CAD Marker Diagram
    story.append(Paragraph("1. Flat Pattern CAD Marker Layout (Non-Overlapping)", section_head))
    story.append(Spacer(1, 4))

    if not cad_diagram_bytes:
        cad_diagram_bytes = render_cad_marker_diagram(garment_type, size_label, panels_list)

    if cad_diagram_bytes:
        img_buf = io.BytesIO(cad_diagram_bytes)
        rl_cad = RLImage(img_buf, width=avail_w, height=avail_w * 0.52)
        story.append(rl_cad)

    story.append(Spacer(1, 8))

    # Section 2: Bill of Materials & Panel Dimension Table
    story.append(Paragraph("2. Tailoring Panel Dimensions & Bill of Materials (BOM)", section_head))
    story.append(Spacer(1, 4))

    bom_rows = [[
        Paragraph("Panel", tbl_hdr),
        Paragraph("Pattern Piece Name", tbl_hdr),
        Paragraph("Shape Type", tbl_hdr),
        Paragraph("Width", tbl_hdr),
        Paragraph("Height", tbl_hdr),
        Paragraph("Seam Allowance", tbl_hdr),
        Paragraph("Grainline", tbl_hdr),
    ]]

    for p in panels_list:
        w_val = p.get("width") or p.get("dimensions_cm", {}).get("width", 0.0)
        h_val = p.get("height") or p.get("dimensions_cm", {}).get("height", 0.0)
        bom_rows.append([
            Paragraph(f"<b>{p.get('id', '')}</b>", tbl_cell),
            Paragraph(p.get("name", ""), tbl_cell),
            Paragraph(str(p.get("shape", "Standard")).replace('_', ' ').title(), tbl_cell),
            Paragraph(f"{w_val:.1f} cm", tbl_cell),
            Paragraph(f"{h_val:.1f} cm", tbl_cell),
            Paragraph(p.get("sa", "Not included"), tbl_cell),
            Paragraph(p.get("grain", "Check garment"), tbl_cell),
        ])

    t_bom = Table(bom_rows, colWidths=[42, 135, 85, 62, 62, 68, 68])
    t_bom.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#234430')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#234430')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#D3DFD5')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAF8')]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_bom)
    story.append(Spacer(1, 6))

    from app.services.panel_geometry import summarize_area
    area = summarize_area(panels_list)
    notes_p = Paragraph(
        f"<b>ESTIMATED PANEL AREA:</b> {area['total_panel_area_cm2']:.2f} cm2. "
        "Based on standard-size template outlines. This overview is not a full-scale cutting pattern. "
        "Verify measurements against the garment. Seam loss, damage, grain direction and target-piece fit require checking.",
        note_style
    )
    story.append(notes_p)

    # ==========================================
    # PAGE 2: FABRIC DECONSTRUCTION & AI MOCKUP
    # ==========================================
    story.append(PageBreak())

    story.append(Paragraph("ECOSTITCH FABRIC DECONSTRUCTION & PATTERN MOCKUP", title_style))
    story.append(Paragraph("3-Pane Tailoring Deconstruction: Original Garment & Cut Pattern Pieces", subtitle_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Direct Product Deconstruction (Clean Cutting Workbench)", section_head))
    story.append(Spacer(1, 5))

    if mockup_bytes:
        m_buf = io.BytesIO(mockup_bytes)
        m_w = avail_w
        m_h = avail_w * (675.0 / 1200.0)
        rl_mockup = RLImage(m_buf, width=m_w, height=m_h)
        story.append(rl_mockup)

    story.append(Spacer(1, 10))

    story.append(Paragraph("2. Measurement and fit checks", section_head))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The preview is illustrative. Fabric integrity, print scale and geometric fit have not been verified. "
        "Panel area can support preliminary product filtering; it does not prove that a product fits inside the source pieces.", note_style))

    doc.build(story, canvasmaker=NumberedCanvas)
    return output_buffer.getvalue()
