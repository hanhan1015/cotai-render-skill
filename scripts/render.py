"""Local deterministic rendering from a prepared .3dm mesh scene."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import rhino3dm as r


def draw(data, view):
    w,h=1500,1200
    points=np.concatenate([v for v,_,_ in data])
    center=(points.max(0)+points.min(0))/2
    eye=np.array({'plan':[0.,0.,1.],'axo':[.42,-.55,.76],'perspective':[.46,-.79,.63]}[view]); eye/=np.linalg.norm(eye)
    right=np.array([1.,0.,0.]) if view=='plan' else np.cross([0.,0.,1.],eye)
    right/=np.linalg.norm(right); up=np.cross(eye,right)
    mat=np.array([right,-up,eye]).T
    projected=[(v-center)@mat for v,_,_ in data]
    if view=='perspective':
        distance=np.linalg.norm(np.ptp(points,axis=0))*1.27
        for p in projected:
            p[:,:2] *= (distance/(distance-p[:,2]))[:,None]
            p[:,2] = 1/(distance-p[:,2])
    xy=np.concatenate(projected)[:,:2]; low=xy.min(0); high=xy.max(0)
    factor=min((w-140)/(high[0]-low[0]),(h-205)/(high[1]-low[1]))
    offset=np.array([w/2,(h+45)/2])-(low+high)*factor/2
    pixels=np.empty((h,w,3),np.uint8); pixels[:]=(246,244,239)
    depth=np.full((h,w),-np.inf)
    for (v,faces,c),coords in zip(data,projected):
        coords[:,:2]=coords[:,:2]*factor+offset
        for a,b,d,e in faces:
            for f in ((a,b,d),(a,d,e)) if d!=e else ((a,b,d),):
                idx=list(f); p,q,s=coords[idx]; u=q-p; k=s-p
                div=u[0]*k[1]-u[1]*k[0]
                if abs(div)<1e-9: continue
                bot=np.floor(np.minimum(np.minimum(p,q),s)).astype(int)
                top=np.ceil(np.maximum(np.maximum(p,q),s)).astype(int)
                x0,y0=max(0,bot[0]),max(0,bot[1]); x1,y1=min(w-1,top[0]),min(h-1,top[1])
                if x0>x1 or y0>y1: continue
                yy,xx=np.ogrid[y0:y1+1,x0:x1+1]; x=xx+.5-p[0]; y=yy+.5-p[1]
                t=(x*k[1]-y*k[0])/div; j=(u[0]*y-u[1]*x)/div
                z=p[2]+t*u[2]+j*k[2]; d0=depth[y0:y1+1,x0:x1+1]
                hit=(t>=-1e-8)&(j>=-1e-8)&(t+j<=1+1e-8)&(z>=d0)
                if not hit.any(): continue
                A,B,C=v[idx]; n=np.cross(B-A,C-A); nl=np.linalg.norm(n)
                if nl<1e-9: continue
                n/=nl
                if n@eye<0: n=-n
                shade=1.0 if view=='plan' else .66+.34*max(0,n@np.array([-.4,-.4,.824]))
                d0[hit]=z[hit]; pixels[y0:y1+1,x0:x1+1][hit]=(c*shade).astype(np.uint8)
    mask=np.isfinite(depth)
    if mask.sum()<1000: raise ValueError('blank scene')
    image=Image.fromarray(pixels); d=ImageDraw.Draw(image)
    labels={'plan':'01 / ORTHOGRAPHIC PLAN','axo':'02 / PARALLEL AXONOMETRIC','perspective':'03 / HIGH-VIEW PERSPECTIVE'}
    d.text((69,44),'COTAI   /   BUILDING GROUP',font=ImageFont.load_default(size=31),fill='#263838')
    d.text((71,88),labels[view],font=ImageFont.load_default(size=19),fill='#596565')
    d.line((71,1140,1429,1140),fill='#b5b3a8',width=1)
    d.text((71,1153),'VENETIAN MACAO  |  V03 SCENE STUDY  |  NOT A MEASURED SURVEY',font=ImageFont.load_default(size=16),fill='#596565')
    return image


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--view',choices=('plan','axo','perspective'),required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if not a.model.is_file(): p.error(f'missing input model: {a.model}')
    if a.output.suffix.lower()!='.png' or a.output.exists(): p.error('output must be a new PNG path')
    m=r.File3dm.Read(str(a.model))
    if m is None: p.error('could not read model')
    data=[]
    for o in m.Objects:
        if not isinstance(o.Geometry,r.Mesh): continue
        g=o.Geometry
        data.append((np.array([(p.X,p.Y,p.Z) for p in g.Vertices]),list(g.Faces),np.array(o.Attributes.ObjectColor[:3])))
    if not data: p.error('no supported meshes; prepare a mesh scene first')
    image=draw(data,a.view)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb') as fd: image.save(fd,'PNG')
    with Image.open(a.output) as check: check.verify()
    print(f'{a.view}: {len(data)} mesh objects, {image.width}x{image.height}, {a.output}')


if __name__=='__main__': main()
