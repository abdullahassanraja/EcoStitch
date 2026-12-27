"""Single-plane ArUco calibration; physical accuracy requires a flat shared plane."""
import cv2
import numpy as np

MARKER_ID = 23
MARKER_CM = 5.


def dictionary():
    return cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)


def printable_svg():
    grid = cv2.aruco.generateImageMarker(dictionary(), MARKER_ID, 6)
    cells = ''.join(f'<rect x="{80+x*50/6:.6f}" y="{65+y*50/6:.6f}" width="8.333334" height="8.333334"/>'
        for y in range(6) for x in range(6) if grid[y,x] == 0)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
      <rect width="210" height="297" fill="white"/><g fill="black">{cells}</g>
      <g font-family="sans-serif" font-size="4" fill="black" text-anchor="middle">
      <text x="105" y="140">EcoStitch - 5 cm ArUco marker (ID 23)</text>
      <text x="105" y="150">Print A4 at 100% / actual size. Disable fit-to-page.</text>
      <text x="105" y="160">Measure the black square: exactly 5 cm per side.</text>
      <text x="105" y="170">Lay flat beside the garment on the same plane.</text>
      <text x="105" y="180">Keep the entire square and white border visible.</text>
      <text x="105" y="190">Flatten the garment; photograph from above in good light.</text>
      <text x="105" y="200">No folds, curved surfaces or hidden-fabric assumptions.</text></g></svg>'''


def detect(image, mask, plane_confirmed):
    if not plane_confirmed:
        raise ValueError('Confirm the printed square is 5 cm and flat on the garment plane, or use quick/manual mode')
    gray = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    parameters=cv2.aruco.DetectorParameters()
    parameters.cornerRefinementMethod=cv2.aruco.CORNER_REFINE_SUBPIX
    corners, ids, _ = cv2.aruco.ArucoDetector(dictionary(),parameters).detectMarkers(gray)
    matches = [] if ids is None else [c[0] for c,i in zip(corners,ids.ravel()) if i==MARKER_ID]
    if len(matches) != 1:
        raise ValueError('One complete ID 23 marker is required; use quick/manual mode or retake the photo')
    c = np.asarray(matches[0],dtype='float32')
    edges = np.linalg.norm(c-np.roll(c,-1,axis=0),axis=1)
    h,w = gray.shape
    if edges.min() < 40 or edges.min()/edges.max() < .25 or not cv2.isContourConvex(c):
        raise ValueError('Marker is too small or distorted; retake from above or use quick/manual mode')
    if (c < 4).any() or (c[:,0] >= w-4).any() or (c[:,1] >= h-4).any():
        raise ValueError('Marker is clipped or too close to an image edge')
    marker_mask=np.zeros_like(gray);cv2.fillConvexPoly(marker_mask,c.astype('int32'),1)
    if np.any(mask & (marker_mask>0)):
        raise ValueError('Marker overlaps the garment mask; correct the mask or move the marker')
    x,y,bw,bh=cv2.boundingRect(c)
    if cv2.Laplacian(gray[y:y+bh,x:x+bw],cv2.CV_64F).var()<50:
        raise ValueError('Marker is blurred; retake or use quick/manual mode')
    target=np.array([[0,0],[MARKER_CM,0],[MARKER_CM,MARKER_CM],[0,MARKER_CM]],'float32')
    matrix=cv2.getPerspectiveTransform(c,target)
    # Four corners determine a homography exactly; zero corner error is not an accuracy score.
    y,x=np.where(mask)
    if not len(x):raise ValueError('Empty garment mask')
    bbox=np.array([[x.min(),y.min()],[x.max(),y.min()],[x.max(),y.max()],[x.min(),y.max()]],float)
    denominator=bbox@matrix[2,:2]+matrix[2,2]
    if denominator.min()*denominator.max()<=0 or abs(denominator).max()/abs(denominator).min()>4:
        raise ValueError('Unreliable perspective across garment; retake from above')
    return dict(dictionary='DICT_4X4_50',marker_id=MARKER_ID,marker_size_cm=MARKER_CM,
        corners_px=c.tolist(),homography=matrix.tolist(),plane_confirmed=True,
        marker_min_edge_px=float(edges.min()),lens_distortion_corrected=False,
        limitations='Planar estimate only; printing, lens distortion, folds and different planes introduce error.')


def transform(points, matrix):
    points=np.asarray(points,float)
    if not len(points):return points.reshape(0,2)
    homogeneous=np.column_stack([points,np.ones(len(points))])@np.asarray(matrix).T
    if (np.abs(homogeneous[:,2])<1e-9).any():raise ValueError('Unstable perspective transform')
    result=homogeneous[:,:2]/homogeneous[:,2:]
    if not np.isfinite(result).all() or np.abs(result).max()>10000:raise ValueError('Implausible calibrated coordinates')
    return result


def area_cm2(mask, matrix):
    # Integrate local homography area scale over visible foreground pixel centres.
    y,x=np.where(mask);matrix=np.asarray(matrix,float);total=0.
    determinant=abs(np.linalg.det(matrix))
    for start in range(0,len(x),50000):
        denominator=matrix[2,0]*x[start:start+50000]+matrix[2,1]*y[start:start+50000]+matrix[2,2]
        if (np.abs(denominator)<1e-9).any():raise ValueError('Unstable area calibration')
        total+=float((determinant/np.abs(denominator)**3).sum())
    if not np.isfinite(total) or total>1e7:raise ValueError('Implausible visible fabric area')
    return total
