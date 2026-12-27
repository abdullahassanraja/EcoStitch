"""One OpenCV patch-to-component renderer for all enabled product scenes."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw

SCENES=json.loads((Path(__file__).resolve().parents[2]/'config/product_mockups.json').read_text(encoding='utf-8'))['products']


def render(product_id,patches,blank=False):
    scene=SCENES.get(product_id)
    if not scene:raise ValueError('This product has no verified mockup template')
    width,height=scene['canvas'];canvas=np.full((height,width,3),255,'uint8')
    masks={};mapping=[]
    for index,component in enumerate(scene['components']):
        key=component['patch']
        if key not in patches:raise ValueError('A required mockup patch is missing: '+key)
        image=np.asarray(patches[key].convert('RGB'))
        u0,v0,u1,v1=component['uv'];h,w=image.shape[:2]
        source=np.array([[u0*(w-1),v0*(h-1)],[u1*(w-1),v0*(h-1)],
                         [u1*(w-1),v1*(h-1)],[u0*(w-1),v1*(h-1)]],'float32')
        quad=np.array(component['quad'],'float32')
        matrix=cv2.getPerspectiveTransform(source,quad)
        warped=cv2.warpPerspective(image,matrix,(width,height),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        mask=np.zeros((height,width),'uint8');cv2.fillConvexPoly(mask,np.round(quad).astype('int32'),255)
        alpha=mask.astype('float32')/255
        shadow=cv2.GaussianBlur(np.roll(mask,(8,6),(0,1)),(0,0),8).astype('float32')/255*.16
        canvas=np.clip(canvas*(1-shadow[:,:,None]),0,255).astype('uint8')
        yy,xx=np.indices((height,width));lighting=1-component['shading']*(.5+.5*np.sin(xx/63+yy/190))
        color=np.full_like(warped,235) if blank else warped
        color=np.clip(color.astype('float32')*lighting[:,:,None],0,255)
        canvas=np.round(canvas*(1-alpha[:,:,None])+color*alpha[:,:,None]).astype('uint8')
        if component['stitching']:
            seam=cv2.erode(mask,np.ones((11,11),'uint8'))
            contours,_=cv2.findContours(seam,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
            for contour in contours:
                points=contour[:,0]
                for start in range(0,len(points)-4,16):
                    cv2.line(canvas,tuple(points[start]),tuple(points[min(start+6,len(points)-1)]),(115,115,108),1,cv2.LINE_AA)
        masks['component_'+str(index+1)]=Image.fromarray(mask)
        mapping.append(dict(component=component['name'],patch_id=key,texture_uv=component['uv'],quad=component['quad']))
    result=Image.fromarray(canvas);draw=ImageDraw.Draw(result)
    draw.text((22,height-30),'ILLUSTRATIVE PREVIEW | actual cut fabric | construction and fit not guaranteed',fill='#344138')
    return result,masks,mapping
