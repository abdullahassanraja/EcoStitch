"""Canonical template outlines and areas; independent of screen layout coordinates."""
import math


def outline_for_panel(panel):
    dims = panel['dimensions_cm']
    width, height = dims['width'], dims['height']
    if not all(math.isfinite(v) and v > 0 for v in (width, height)):
        raise ValueError('Panel dimensions must be finite and positive')
    if 'Leg' in panel['name']:
        points = [[.14, 0], [.8, 0]]
        for i in range(1, 17):
            t = i / 16
            points.append([(1-t)**2*.8 + 2*(1-t)*t*.78 + t*t,
                           2*(1-t)*t*.18 + t*t*.24])
        points += [[.87, 1], [0, 1]]
    elif panel['shape'] == 'curved_neckline':
        points = [[0, .16], [.32, .16]]
        for i in range(1, 17):
            t = i / 16
            points.append([(1-t)**2*.32 + 2*(1-t)*t*.5 + t*t*.68,
                           (1-t)**2*.16 + 2*(1-t)*t*.32 + t*t*.16])
        points += [[1, .16], [1, 1], [0, 1]]
    elif panel['shape'] == 'trapezoid':
        top, bottom = dims['top_width'], dims['bottom_width']
        span = max(top, bottom)
        points = [[(1-top/span)/2, 0], [(1+top/span)/2, 0],
                  [(1+bottom/span)/2, 1], [(1-bottom/span)/2, 1]]
    else:
        points = [[0, 0], [1, 0], [1, 1], [0, 1]]
    return points


def enrich_panels(panels):
    for panel in panels:
        points = outline_for_panel(panel)
        cross_sum = sum(x*y2 - x2*y for (x,y),(x2,y2) in zip(points, points[1:]+points[:1]))
        dims = panel['dimensions_cm']
        panel['outline'] = points
        panel['area_cm2'] = round(abs(cross_sum) / 2 * dims['width'] * dims['height'], 2)
        panel['quantity'] = 2 if panel['name'] == 'Main Skirt Tier' else 1
        panel['measurement_basis'] = 'standard_size_template_estimate'
    return panels


def summarize_area(panels):
    total = round(sum(p['area_cm2'] * p.get('quantity', 1) for p in panels), 2)
    observed = bool(panels) and all(p.get('measurement_confirmation_id') for p in panels)
    return {'total_panel_area_cm2': total, 'total_panel_area_m2': round(total / 10000, 6),
            'measurement_basis': panels[0]['measurement_basis'] if observed else 'standard_size_template_estimate',
            'fit_verified': False,
            'note': ('Visible regions only; no hidden layers counted. Check seams, holes and target-piece fit.' if observed
                else 'Estimated template area. Seam loss, damage and target-piece fit are not yet deducted.')}
