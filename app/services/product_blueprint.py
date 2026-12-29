"""Selected-product blueprint and true-size tiled cutting pattern export."""
import io
import math
import textwrap
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import cm
from app.services.recommendations import recommend, fingerprint, PLANNING_IDS
from app.services.project_pdf import draw_logo, draw_project_report


def blueprint(garment):
    selected = garment.get('selected_product')
    if selected and (selected.get('preview_only') or selected.get('id') in PLANNING_IDS):
        raise ValueError('Prototype plans require pattern and fit review before cutting')
    if not selected:
        raise ValueError('Choose a product before opening its blueprint')
    if selected.get('source_fingerprint') != fingerprint(garment.get('computed_panels', [])):
        raise ValueError('Source panels changed. Choose a product again')
    result = recommend(garment, selected['loss_percent'], include_saved_pocket_tote=selected['id']=='pocket_tote')
    current = next((p for p in result['candidates'] if p['id'] == selected['id']), None)
    if current is None:
        raise ValueError('This product no longer passes the current fit checks. Choose another product')
    panels = [{**p, 'id':f'P{i+1}', 'cut_line':[[u*p['width_cm'],v*p['height_cm']] for u,v in p.get('cut_outline',[[0,0],[1,0],[1,1],[0,1]])],
               'grain_note':'Long edge parallel to the source grain; verify on your fabric.'}
              for i,p in enumerate(current['pieces'])]
    return {**current, 'panels':panels, 'garment_id':garment['id'],
            'garment_type':garment['garment_type'], 'size_label':garment['size_label'],
            'source_area_cm2':result['source_area_cm2'], 'available_area_cm2':result['available_area_cm2'],
            'loss_percent':result['loss_percent'], 'source_fingerprint':result['source_fingerprint'],
            'measurement_basis':result['measurement_basis'],
            'confirmed_fabric':result.get('confirmed_fabric'),
            'print_note':'Print actual size / 100%, disable fit-to-page. Verify the 5 cm square before cutting.',
            'assembly_instructions_included':False}


def pattern_pdf(data, paper='A4'):
    """Overview, source placements, and full-size rectangular masters tiled with 1 cm overlap."""
    if paper not in ('A4','Letter'):
        raise ValueError('Paper must be A4 or Letter')
    if any(p.get('shape','rectangle')!='rectangle' for p in data['panels']):
        raise ValueError('Clothing prototypes support preview only; printable garment patterns require fit validation')
    out=io.BytesIO()
    page_w,page_h=A4 if paper=='A4' else letter
    c=canvas.Canvas(out,pagesize=(page_w,page_h))
    project=data.get('project_report')
    c.setTitle('EcoStitch - '+(project['name'] if project else data['name']+' cutting panels'))
    c.setAuthor('EcoStitch')
    green=(.07,.24,.16)
    def header(subtitle):
        draw_logo(c,36,page_h)
        c.setFillColorRGB(*green);c.setFont('Helvetica-Bold',20)
        c.drawString(36,page_h-49,data['name'])
        c.setFont('Helvetica',10);c.drawString(36,page_h-62,subtitle)
    def footer():
        c.setFillColorRGB(.3,.36,.32);c.setFont('Helvetica',8)
        c.drawString(36,23,'Source geometry estimate | Verify actual fabric before cutting | Page '+str(c.getPageNumber()))
        c.showPage()
    full_size=data.get('full_size_patterns',True)
    if project:
        draw_project_report(c,data,page_w,page_h,footer)
    else:
        draw_cutting_overview(c,data,page_w,page_h,header,footer,green,full_size)
    if full_size:
        draw_pattern_masters(c,data,paper,page_w,page_h,header,footer,green)
    c.save()
    return out.getvalue()


def draw_cutting_overview(c,data,page_w,page_h,header,footer,green,full_size):
    header('Selected product cutting specifications')
    y=page_h-95
    lines=[f"Source: {data['garment_type'].replace('_',' ').title()} / {data['size_label']}",
           'Measurement basis: '+data.get('measurement_basis','unknown').replace('_',' '),
           data.get('measurement_note','Estimated source geometry; verify actual cutting dimensions.'),
           f"Estimated source area: {data['source_area_cm2']:g} cm2 | Reserve: {data['loss_percent']:g}%",
           f"Usable budget: {data['available_area_cm2']:g} cm2 | Required cut area: {data['required_area_cm2']:g} cm2",
           'All cut dimensions include 1 cm edge allowance on EACH edge (seam or specified hem).',
           'Solid line = cut. Dashed line = finished edge / seam reference.',
           'Use one master per panel type; cut the stated quantity.' if full_size else 'ESTIMATED OVERVIEW ONLY: no physically scaled pattern masters are included.',
           'Sewing instructions are optional and are not included in this phase.']
    c.setFont('Helvetica',10)
    for line in lines:
        for part in textwrap.wrap(line,92):c.drawString(36,y,part);y-=17
    y-=12
    for p in data['panels']:
        c.setFont('Helvetica-Bold',11);c.drawString(36,y,f"{p['id']} - {p['name']} | Cut {p['quantity']}");y-=19
        c.setFont('Helvetica',10)
        c.drawString(36,y,f"Cut: {p['width_cm']:g} x {p['height_cm']:g} cm | Finished: {p['finished_width_cm']:g} x {p['finished_height_cm']:g} cm");y-=27
        if p.get('edge_finish')=='double_fold_0.5_plus_0.5_cm':
            c.setFont('Helvetica',9);c.drawString(36,y,'Edge finish: fold 0.5 cm, then 0.5 cm on each edge.');y-=18
    for reference in data.get('assembly_references',[]):
        c.setFont('Helvetica',9)
        for line in textwrap.wrap(reference,98):c.drawString(36,y,line);y-=14
    c.drawString(36,y,'Also needed: '+', '.join(['Matching thread, needle or sewing machine, scissors, ruler']));y-=18
    c.drawString(36,y,', '.join(data['extras']) if data['extras'] else 'No additional fasteners required by this template.');y-=32
    c.setFont('Helvetica-Bold',10);c.drawString(36,y,'PRINT CHECK: 100% / actual size. Disable fit-to-page.');y-=18
    c.setFont('Helvetica',9);c.drawString(36,y,'This square must measure exactly 5 x 5 cm after printing.')
    c.rect(36,y-12-5*cm,5*cm,5*cm)
    footer()
    if data.get('cutting_overlay'):
        header('Reviewed placements on saved source panels')
        c.drawImage(ImageReader(io.BytesIO(data['cutting_overlay'])),40,90,width=page_w-80,height=page_h-200,preserveAspectRatio=True,anchor='c')
        c.setFont('Helvetica',9);c.drawString(36,55,'Labels match the target panel IDs. Visible confirmed material only; damage/clearance excluded.')
        footer()
    for stock in data['layout']:
        header('Source layout '+stock['id']+' | Placement overview (scaled)')
        w,h=stock['width_cm'],stock['height_cm']
        scale=min((page_w-100)/w,(page_h-180)/h)
        x0=50+(page_w-100-w*scale)/2;y0=page_h-110
        path=c.beginPath()
        for i,(u,v) in enumerate(stock['outline']):
            (path.moveTo if i==0 else path.lineTo)(x0+u*w*scale,y0-v*h*scale)
        path.close();c.setFillColorRGB(.91,.94,.9);c.setStrokeColorRGB(*green);c.drawPath(path,fill=1)
        for p in stock['placements']:
            x=x0+p['x_cm']*scale;y=y0-(p['y_cm']+p['height_cm'])*scale
            c.setFillColorRGB(.8,1,.1);c.rect(x,y,p['width_cm']*scale,p['height_cm']*scale,fill=1)
            c.setFillColorRGB(*green);c.setFont('Helvetica',7)
            c.drawString(x+3,y+5,'P'+p['piece_id']+' '+p['name'][:16])
        c.setFont('Helvetica',9);c.drawString(36,45,'Use the following full-size masters, not this scaled layout.' if full_size else 'Estimated overview only. Verify measurements before generating physical cutting masters.')
        footer()


def draw_pattern_masters(c,data,paper,page_w,page_h,header,footer,green):
    left,bottom=36,64
    tile_w=(page_w-72)/cm;tile_h=(page_h-160)/cm
    overlap=1.0
    for p in data['panels']:
        w,h=p['width_cm'],p['height_cm'];sa=p['seam_allowance_cm']
        cols=max(1,math.ceil((w-overlap)/(tile_w-overlap)))
        rows=max(1,math.ceil((h-overlap)/(tile_h-overlap)))
        for row in range(rows):
            for col in range(cols):
                header(f"{p['id']} {p['name']} | Cut {p['quantity']} | {w:g} x {h:g} cm | 1 cm allowance")
                if data.get('measurement_mode')=='quick':
                    c.setFont('Helvetica-Bold',8);c.drawString(36,page_h-91,'QUICK MODE ESTIMATE - verify actual garment dimensions before cutting.')
                c.setFont('Helvetica',9)
                c.drawString(36,page_h-79,f'Tile row {row+1}/{rows}, column {col+1}/{cols} | {paper} | 100% scale | 1 cm tile overlap')
                ox=col*(tile_w-overlap);oy=row*(tile_h-overlap)
                c.saveState()
                clip=c.beginPath();clip.rect(left,bottom,tile_w*cm,tile_h*cm);c.clipPath(clip,stroke=0)
                x=left-ox*cm;y=bottom+tile_h*cm-(h-oy)*cm
                c.setStrokeColorRGB(0,0,0);c.setLineWidth(1);c.rect(x,y,w*cm,h*cm)
                c.setDash(4,3);c.rect(x+sa*cm,y+sa*cm,(w-2*sa)*cm,(h-2*sa)*cm);c.setDash()
                c.setFillColorRGB(*green);c.setFont('Helvetica-Bold',12)
                c.drawCentredString(x+w*cm/2,y+h*cm/2,p['id']+' '+p['name'])
                c.setFont('Helvetica',9);c.drawCentredString(x+w*cm/2,y+h*cm/2-15,f"Cut {p['quantity']} | {w:g} x {h:g} cm")
                # Registration grid uses global panel coordinates, identical on overlapping tiles.
                for gx in range(0,math.ceil(w)+1,5):
                    for gy in range(0,math.ceil(h)+1,5):
                        px=x+gx*cm;py=y+(h-gy)*cm
                        c.setStrokeColorRGB(.65,.7,.65);c.setLineWidth(.4)
                        c.line(px-3,py,px+3,py);c.line(px,py-3,px,py+3)
                c.restoreState()
                c.setStrokeColorRGB(.5,.6,.5);c.setLineWidth(.4);c.rect(left,bottom,tile_w*cm,tile_h*cm)
                c.setFont('Helvetica',8);c.setFillColorRGB(*green)
                c.drawString(36,47,'Trim page margins; align matching 5 cm grid crosses. Overlap tiles by 1 cm, then tape.')
                footer()
