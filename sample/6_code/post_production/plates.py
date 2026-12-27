"""Clean frames for the postproduction: Blender's light values plus heat shimmer and water on the lens, no glow, no colour, no grain
python 6_code/post_production/plates.py <8_work/1_raw_ship_pictures> <8_work/4_plates> [jobs=8] [shots=1,2,..]  ->  <plates>/s<shot>_%04d.exr  (R G B half, Z = distance in metres)"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os; [os.environ.setdefault(k, '1') for k in ('OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'OPENBLAS_NUM_THREADS')]          # one thread per process, or eight of them choke the machine
import json, subprocess, numpy as np, OpenImageIO as oiio; oiio.attribute('threads', 1)
import math, grade as G, layout, sea, seaway, veil
F32, ss = np.float32, sea.ss
RIM = {8: 62.55}                                                       # sea clock at the start of the shot in which the camera looks along the foam line
def rim(a, z, q, t):
    """the foam of the bow wave stopped at a hard line; here it breaks up into lace towards that line. The open sea just outside is mirrored in underneath"""
    h,w=a.shape[:2]; px=max(1,round(w/1920)); cam,fw,ri,up=(np.asarray(q[k],float) for k in ('cam','fwd','right','up')); T=q['tan']; v,u=np.mgrid[0:h,0:w]; X=(u+.5-w/2)/(w/2)*T; Y=(h/2-v-.5)/(w/2)*T
    D=fw+X[...,None]*ri+Y[...,None]*up; m=np.isfinite(z)&(z<900)&(D[...,2]<0); i=np.nonzero(m); P=cam+D[i]*z[i][:,None]; x,y=P[:,0],P[:,1]
    up_=P[:,2]-seaway.swell(x,y,t); hard=np.zeros((h,w),bool); hard[i]=(up_>3.5)&((x<60)|(np.abs(y)<21)); k=(x>-230)&(x<115)&(np.abs(up_)<3.2); i=tuple(j[k] for j in i); P=P[k]; X0,Y0=P[:,0].copy(),P[:,1].copy()
    for _ in range(3): ex,ey=seaway.drift(X0,Y0,t); X0,Y0=P[:,0]-ex,P[:,1]-ey
    sea.now(t); aa=np.abs(Y0); sg=np.sign(Y0); wx=X0+sea.V*t; c_=np.where(Y0>0,0,40); jit=sea.fbm(wx/8.,Y0/6.+c_,3); fine=sea.fbm(wx/2.6,Y0/2.2+c_,5); aa=aa+(jit-.5)*4.6*ss(sea.BOW-6,sea.BOW-64.5,X0)+(fine-.5)*1.2
    e=np.interp(X0,sea.CX[::-1],sea.CY[::-1])+.6-aa; d=sea.BOW-X0; k=(e>-8)&(e<26)&(aa>sea.hull_y(X0)+3)
    i=tuple(j[k] for j in i); P,e,d,X0,Y0,wx,sg,c_=(q_[k] for q_ in (P,e,d,X0,Y0,wx,sg,c_))
    if not len(e): return a
    g=P[:,:2]-cam[:2]; g=np.degrees(np.arccos((-g[:,0]+sg*.22*g[:,1])/np.linalg.norm(g,axis=1)/math.hypot(1,.22)))          # angle between the view and the foam line: seen from the side the edge is a breaking crest and stays
    W=.4+(1.1+.075*np.maximum(d-40,0).clip(0,110))*ss(24,8,g); y_=Y0+c_*3; n=.42*sea.fbm(wx/15.,y_/4.6,81,3)+.33*sea.fbm(wx/6.,y_/2.6,82,3)+.25*sea.fbm(wx/2.,y_/1.1,83,3); n=((n-.5)*2.5+.5).clip(0,1); keep=ss(-.02,.46,(e-.3)/W-.55*n); keep=np.where(e<-2.6,ss(-2.6,-6.5,e),keep); keep=1-(1-keep)*ss(62,95,d)*ss(30,24,g)
    def look(p_):          # colour of the picture at world positions
        r=p_-cam; dz=r@fw; U=((r@ri/dz/T+1)*w/2-.5).clip(0,w-1.01); V_=(h/2-.5-(r@up/dz/T)*w/2).clip(0,h-1.01); p,o=U.astype(int),V_.astype(int); fx,fy=(U-p)[:,None],(V_-o)[:,None]; return a[o,p]*(1-fx)*(1-fy)+a[o,p+1]*fx*(1-fy)+a[o+1,p]*(1-fx)*fy+a[o+1,p+1]*fx*fy
    m=np.maximum(e+5.,0); C=np.stack([look(P+np.stack([0*m,sg*(m*1.7+s_*np.minimum(m,3)),0*m],1)) for s_ in (0,1.5,3.5)]); j=np.argsort(C.mean(2),0)[1]; under=C[j,np.arange(len(j))]; own=a[i]; q_=under.mean(1)/np.maximum(own.mean(1),1e-5); under=np.where((q_>1)[:,None],own,under)          # the middle one of three places, so no whitecap is copied; the fix only ever darkens
    r,B=np.zeros((h,w),F32),a.copy(); r[i]=1-keep; B[i]=under; r0=r[...,None]
    for _ in range(3*px): q_=np.pad(r,1); r=np.maximum.reduce([np.roll(q_,k,(0,1))[1:-1,1:-1] for k in ((0,0),(1,0),(-1,0),(0,1),(0,-1))])          # drops and seams a pixel or two wide go with the foam behind them
    c=G.smooth(r0,4*px); B=B*r0+G.smooth(B*r0,4*px)/np.maximum(c,1e-3)*(1-r0); r=np.maximum(r0,G.smooth(r)[...,None])*ss(.002,.02,c)*(1-G.smooth(-G.nearest(-hard.astype(F32),4*px),2*px))[...,None]; return (a+(B-a)*r).astype(F32)
MISSION = {12: 0., 14: 1119/24}                                        # second of the mission at which these shots begin
old = lambda p, q: os.path.exists(q) and (not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(q))          # drawn, and not cleaned since then
def one(src, out, k, f, J):
    q = {i: np.array(v) if isinstance(v, list) else v for i, v in J['frames'][f].items()}; a, al, z = G.load('%s/s%d_%04d.exr' % (src, k, f)); x = f/J['fps']; L = G.LOOK[k]
    if k in RIM: a = rim(a, z, q, RIM[k]+x)
    if 'haze' in L: a = G.haze(a, z, q, J['t0']+x, L['haze'], f)
    if 'drops' in L and x > L['drops']-.125: a = G.water(a, x, L['drops'], a.shape[1]/1920, off=J['n']/J['fps']-.29)
    if 'wisps' in L: a = G.wisps(a, z, q, x, L['wisps'])
    if k in MISSION: a = veil.over(a, MISSION[k]+x, float(np.interp(x, *zip(*L['ev']))), L['wb'])
    a = np.clip(a, 0, 12. if k == 2 else 60.); h, w = a.shape[:2]; p = '%s/s%d_%04d.exr' % (out, k, f); s = oiio.ImageSpec(w, h, 4, 'half'); s.channelnames = ('R', 'G', 'B', 'Z'); s.channelformats = (oiio.HALF,)*3+(oiio.FLOAT,); s['compression'] = 'zip'
    o = oiio.ImageOutput.create(p+'.part.exr'); o.open(p+'.part.exr', s); o.write_image(np.dstack([a, np.nan_to_num(z, posinf=1e5).clip(0, 1e5)]).astype(np.float32)); o.close(); os.replace(p+'.part.exr', p)
if __name__ == '__main__':
    opt = dict(q.split('=') for q in sys.argv[1:] if '=' in q); src, out = [q for q in sys.argv[1:] if '=' not in q]; os.makedirs(out, exist_ok=True); J = {k: json.load(open('%s/shot_%d.json' % (src, k))) for k in (map(int, opt['shots'].split(',')) if 'shots' in opt else (*layout.CUT, 12, 14))}; T = [(k, f) for k in J for f in range(J[k]['n'])]; n = int(opt.get('jobs', 8))
    if 'part' not in opt: ps = [subprocess.Popen([sys.executable, __file__]+sys.argv[1:]+['part=%d' % i]) for i in range(n)]; sys.exit(max(p.wait() for p in ps))
    for k, f in [t for t in T if 'force' in opt or old('%s/s%d_%04d.exr' % (out, *t), '%s/s%d_%04d.exr' % (src, *t))][int(opt['part'])::n]: one(src, out, k, f, J[k])          # goes on where it stopped, and redoes what was drawn again
