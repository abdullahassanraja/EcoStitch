"""Illustrated print report for a confirmed upcycling project."""
import io
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph


_LOGO = Path(__file__).resolve().parents[2] / 'web' / 'assets' / 'ecostitch_logo_dark.png'


def draw_logo(canvas, x, page_height):
    canvas.drawImage(str(_LOGO), x, page_height-33, width=94, height=22,
                     preserveAspectRatio=True, anchor='w', mask='auto')


def draw_project_report(canvas,data,width,height,finish_page):
    report=data['project_report']
    margin=36
    content_width=width-2*margin
    ink=HexColor('#17372c')
    border=HexColor('#d8e3dd')
    body=ParagraphStyle('Report body',fontName='Helvetica',fontSize=10,leading=14,textColor=ink)
    title=ParagraphStyle('Report title',parent=body,fontName='Helvetica-Bold',fontSize=23,leading=27)
    label=ParagraphStyle('Report label',parent=body,fontName='Helvetica-Bold',fontSize=11,leading=15)

    def text(value,x,y,w=content_width,style=body):
        block=Paragraph(escape(str(value)),style)
        _,used=block.wrap(w,height)
        block.drawOn(canvas,x,y-used)
        return y-used

    def header(heading):
        draw_logo(canvas,margin,height)
        canvas.setStrokeColor(border)
        canvas.line(margin,height-43,width-margin,height-43)
        return text(heading,margin,height-57,style=title)-12

    def picture(raw,x,top,w,h):
        canvas.setStrokeColor(border)
        canvas.roundRect(x,top-h,w,h,7,stroke=1,fill=0)
        canvas.drawImage(ImageReader(io.BytesIO(raw)),x+8,top-h+8,width=w-16,height=h-16,
                         preserveAspectRatio=True,anchor='c',mask='auto')

    y=header(report['name'])
    y=text(f"{data['name']} · {data['size_label']}",margin,y,style=label)-5
    garment=data['garment_type'].replace('_',' ').title()
    fabric=(data.get('confirmed_fabric') or {}).get('fabric') or 'Unknown fabric'
    y=text(f"Source garment: {garment}  |  Fabric: {fabric.replace('_',' ').capitalize()}",margin,y)-4
    y=text(data['measurement_note'],margin,y)-8
    y=text(f"Usable source: {data['source_area_cm2']:g} cm²  |  Target pieces: {data['required_area_cm2']:g} cm²",margin,y)-20
    gap=14
    column=(content_width-gap)/2
    other=margin+column+gap
    text('Original garment',margin,y,column,label)
    text('Confirmed segmentation',other,y,column,label)
    y-=21
    photo_height=y-(245 if data['full_size_patterns'] else 70)
    picture(report['original'],margin,y,column,photo_height)
    picture(report['segmentation'],other,y,column,photo_height)
    if data['full_size_patterns']:
        text('Print at 100% or Actual Size. The square below must measure exactly 5 × 5 cm.',margin,226)
        canvas.setStrokeColor(ink)
        canvas.rect(margin,66,5*cm,5*cm)
    finish_page()

    y=header('Source garment panels')
    y=text('Reviewed visible fabric with damage and clearance excluded.',margin,y)-14
    panels=report['source_panels']
    rows=max(1,(len(panels)+1)//2)
    row_height=min(300,(y-58)/rows)
    for index,(panel,raw) in enumerate(panels):
        x=other if index%2 else margin
        top=y-index//2*row_height
        dims=panel['dimensions_cm']
        top=text(panel['name'],x,top,column,label)-2
        metrics=f"{dims['width']:g} × {dims['height']:g} cm · {panel['area_cm2']:g} cm² usable"
        top=text(metrics,x,top,column)-7
        picture(raw,x,top,column,row_height-61)
    finish_page()

    y=header('Target pieces')
    y=text('Cut dimensions include the listed edge allowance. Match each piece to the cutting map.',margin,y)-10
    for panel in data['panels']:
        y=text(f"{panel['id']} · {panel['name']} × {panel['quantity']}  |  "
               f"{panel['width_cm']:g} × {panel['height_cm']:g} cm  |  "
               f"{panel['seam_allowance_cm']:g} cm allowance",margin,y)-7
    pieces=report['target_pieces']
    columns=2 if len(pieces)<=4 else 3
    cell=(content_width-(columns-1)*gap)/columns
    for index,(patch,raw) in enumerate(pieces):
        row=index//columns
        if row and row%3==0 and index%columns==0:
            finish_page()
            y=header('Target pieces · continued')
        top=y-12-row%3*174
        x=margin+(index%columns)*(cell+gap)
        caption=f"P{patch['piece_id']} · {patch['name']}"
        top=text(caption,x,top,cell,label)-5
        picture(raw,x,top,cell,139)
    finish_page()

    y=header('Cutting map and finished preview')
    y=text('The numbered shapes show where each target piece comes from. Check fabric grain and dimensions before cutting.',margin,y)-14
    text('Cutting map',margin,y,column,label)
    text('Illustrative preview',other,y,column,label)
    picture(report['mapping'],margin,y-22,column,y-83)
    picture(report['mockup'],other,y-22,column,y-83)
    finish_page()

    guide=report['guide']
    y=header('Stitching guide')
    y=text('After cutting the pieces from your garment, lay them flat and match each one to its panel ID. Follow the edge allowances on the pattern.',margin,y)-12
    y=text('Materials: '+', '.join(guide['materials']),margin,y)-5
    y=text('Tools: '+', '.join(guide['tools']),margin,y)-15
    for step in guide['steps']:
        block=Paragraph(escape(step['instruction']),body)
        _,needed=block.wrap(content_width,height)
        if y-needed<85:
            finish_page()
            y=header('Stitching guide · continued')
        y=text(f"{step['number']}. {step['title']} ({', '.join(step['panels'])})",margin,y,style=label)-4
        y=text(step['instruction'],margin,y)-12
    finish_page()
