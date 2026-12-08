"""Render a daylight or late-afternoon still without altering the v03 geometry."""
import argparse
import hashlib
from pathlib import Path
import numpy as np
from PIL import Image
import rhino3dm as r


def basis(direction):
    eye=np.array(direction,dtype=float); eye/=np.linalg.norm(eye)
    right=np.cross([0,0,1.],eye); right/=np.linalg.norm(right)
    return np.array([right,-np.cross(eye,right),eye]).T


def raster(parts, size, attrs=False):
    w,h=size
    depth=np.full((h,w),-np.inf,dtype=np.float32)
    if attrs:
        rgb=np.zeros((h,w,3),dtype=np.uint8); normals=np.zeros((h,w,3),dtype=np.int8)
    for points, faces, world, c in parts:
        for a,b,d,e in faces:
            for f in [(a,b,d)]+([(a,d,e)] if d!=e else []):
                idx=list(f); p,q,s=points[idx]; u=q-p; k=s-p; div=u[0]*k[1]-u[1]*k[0]
                if abs(div)<1e-9: continue
                x0,y0=np.maximum(0,np.floor(np.minimum(np.minimum(p,q),s)[:2]).astype(int)); x1,y1=np.minimum([w-1,h-1],np.ceil(np.maximum(np.maximum(p,q),s)[:2]).astype(int))
                if x0>x1 or y0>y1: continue
                yy,xx=np.ogrid[y0:y1+1,x0:x1+1]; x=xx+.5-p[0]; y=yy+.5-p[1]
                t=(x*k[1]-y*k[0])/div; j=(u[0]*y-u[1]*x)/div; z=p[2]+t*u[2]+j*k[2]
                depth_section=depth[y0:y1+1,x0:x1+1]; hit=(t>=-1e-7)&(j>=-1e-7)&(t+j<=1+1e-7)&(z>=depth_section)
                if not hit.any(): continue
                depth_section[hit]=z[hit]
                if attrs:
                    A,B,C=world[idx]; n=np.cross(B-A,C-A); nl=np.linalg.norm(n)
                    if nl<1e-10: continue
                    n/=nl
                    if n@cam[:,2]<0: n=-n
                    normals[y0:y1+1,x0:x1+1][hit]=np.round(n*126).astype(np.int8)
                    rgb[y0:y1+1,x0:x1+1][hit]=c
    return (depth,rgb,normals) if attrs else depth


parser=argparse.ArgumentParser(description='Render two comparable lighting variants from the Cotai v03 mesh.')
parser.add_argument('--model',type=Path,required=True)
parser.add_argument('--lighting',choices=('daylight','late-afternoon'),required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
model,out=args.model,args.output
if not model.is_file(): parser.error(f'missing input model: {model}')
if out.suffix.lower()!='.png' or out.exists(): parser.error('output must be a new PNG path')
m=r.File3dm.Read(str(model)); geos=[]
if m is None: parser.error(f'cannot read model: {model}')
for o in m.Objects:
    g=o.Geometry
    if isinstance(g,r.Mesh) and len(g.Faces):
        c=np.array(o.Attributes.ObjectColor[:3]); c=np.rint(.84*c+.16*np.array([244,235,217])).astype(np.uint8)
        geos.append((np.array([(v.X,v.Y,v.Z) for v in g.Vertices]),list(g.Faces),c))
if len(geos)!=146: parser.error('expected the supplied v03 sample with 146 mesh objects')
xyz=np.concatenate([v for v,_,_ in geos]); center=(xyz.max(0)+xyz.min(0))/2
cam=basis([.41,-.79,.75]); W,H=2640,1740
is_day=args.lighting=='daylight'
light=basis([-.65,-.49,1.07] if is_day else [.82,-.32,.56])
ambient=np.array([.973,.985,1.015] if is_day else [.89,.94,1.03]); sun=np.array([1.03,1.012,.965] if is_day else [1.18,.98,.76])
ls=116; L=3650; lc=np.array([L/2,L/2]); lightparts=[]; projected=[]
distance=np.linalg.norm(np.ptp(xyz,axis=0))*1.25
for v,f,c in geos:
    u=(v-center)@light; u[:,:2]=u[:,:2]*ls+lc; lightparts.append((u,f,v,c))
    p=(v-center)@cam; q=distance-p[:,2]; p[:,:2]*=(distance/q)[:,None]; p[:,2]=1/q; projected.append((p,f,v,c))
xy=np.concatenate([p for p,*_ in projected])[:,:2]; lo=xy.min(0); hi=xy.max(0)
scale=min((W-340)/(hi[0]-lo[0]),(H-260)/(hi[1]-lo[1])); off=np.array([W/2,H*.49])-(lo+hi)/2*scale
for p,*_ in projected: p[:,:2]=p[:,:2]*scale+off
shadow=raster(lightparts,(L,L)); depth,rgb,normal=raster(projected,(W,H),True)
canvas=np.empty_like(rgb); eye=center+distance*cam[:,2]; ground=xyz[:,2].min()-.11
for y0 in range(0,H,64):
    y1=min(y0+64,H); yy,xx=np.ogrid[y0:y1,0:W]
    ray=((xx+.5-off[0])/scale)[...,None]*cam[:,0]+((yy+.5-off[1])/scale)[...,None]*cam[:,1]-distance*cam[:,2]
    mesh=np.isfinite(depth[y0:y1]); inv=depth[y0:y1].copy(); inv[~mesh]=1
    t=np.where(mesh,1/(distance*inv),(ground-eye[2])/np.minimum(ray[:,:,2],-1e-3))
    pos=eye+t[...,None]*ray; proj=(pos-center)@light; sx=(proj[:,:,0]*ls+lc[0]).astype(int); sy=(proj[:,:,1]*ls+lc[1]).astype(int)
    n=normal[y0:y1].astype(np.float32)/126; n[~mesh]=[0,0,1]; cos=np.maximum(0,n@light[:,2]); vis=np.zeros_like(cos)
    for dx,dy in [(0,0),(-3,4),(3,-4),(6,2),(-6,-2),(2,7),(-2,-7),(7,-5),(-7,5)]:
        lx=np.clip(sx+dx,0,L-1); ly=np.clip(sy+dy,0,L-1)
        vis+=(proj[:,:,2]+.037+.035*(1-cos)>=shadow[ly,lx])
    vis/=9
    X,Y,Z=np.moveaxis(pos,-1,0)
    base=rgb[y0:y1].astype(np.float32)
    noise=lambda a,b: (np.sin(a*127.1+b*311.7)*43758.5453)%1.
    grain=3.5*np.sin(55*X+1.7*np.sin(39*Y))+5.*(noise(np.floor(420*X),np.floor(420*Y))-.5)
    base+=grain[...,None]*.65
    wall=mesh & (abs(n[:,:,2])<.2) & (base[:,:,0]>base[:,:,2]+20) & (base[:,:,0]>165) & (Z>.16)
    along=np.where(abs(n[:,:,0])>abs(n[:,:,1]),Y,X)
    row=np.floor((Z-.16)/.235); col=np.floor(along/.245)
    unit=((Z-.16)/.235)%1; bay=(along/.245)%1
    panes=wall & (unit>.25) & (unit<.80) & (bay>.17) & (bay<.80)
    rails=wall & (unit>.88)
    reflection=.92+.12*np.sin(Z*4)+.12*(noise(row,col)-.5)
    base[panes]=np.array([85,111,125])*reflection[panes,None]
    base[rails]=np.array([225,218,200])
    px=(X/.44)%1; py=(Y/.33)%1
    joint=(np.minimum(px,1-px)<.024)|(np.minimum(py,1-py)<.029)
    pavement=(np.abs(X-center[0])<11.3)&(np.abs(Y-center[1])<10.55)
    tile=(noise(np.floor(X/.44),np.floor(Y/.33))-.5)*14
    floor=np.array([237.,233.,220.])+((tile-grain*.5-15*joint)*pavement)[...,None]
    near=np.clip(1-((xx-W*.5)/(W*.72))**2-((yy-H*.49)/(H*.82))**2,.38,1.)
    backdrop=np.array([187,211,226] if is_day else [119,104,133]); floor=floor*near[...,None]+backdrop*(1-near[...,None]);
    light_amount=(.59 if is_day else .37)+(.43 if is_day else .69)*cos*vis
    light_amount[~mesh]=(.73 if is_day else .50)+(.27 if is_day else .44)*vis[~mesh]
    lighting=light_amount[...,None]*(ambient+(sun-ambient)*(cos*vis)[...,None])
    result=np.where(mesh[...,None],base,floor)*lighting
    if not is_day:
        warm=panes & (noise(row,col+np.floor(np.where(abs(n[:,:,0])>abs(n[:,:,1]),X,Y)*11))>.75)
        result[warm]+=np.array([152.,91.,35.])*(.63+.37*noise(row[warm],col[warm]))[:,None]
    canvas[y0:y1]=np.clip(result,0,255).astype(np.uint8)
mask=np.isfinite(depth)
if mask.sum()<150000: raise RuntimeError('rendered scene is empty or incomplete')
projection=hashlib.sha256(depth[mask].tobytes()+np.packbits(mask).tobytes()).hexdigest()
im=Image.fromarray(canvas).resize((2200,1450),Image.Resampling.LANCZOS)
out.parent.mkdir(parents=True,exist_ok=True)
with out.open('xb') as fd: im.save(fd,'PNG')
with Image.open(out) as check: assert check.size==(2200,1450); check.verify()
print(f'lighting={args.lighting}; meshes={len(geos)}; size={im.width}x{im.height}; geometry_projection_sha256={projection}; output={out.as_posix()}')
