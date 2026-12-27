import os, wave, ctypes, math, subprocess
from pathlib import Path
import numpy as np
SR=48000
B=18000
F=np.float32
def init(tmp):
    global lib
    path=str(Path(tmp)/'processing.dylib')
    subprocess.run(['clang','-dynamiclib','-O3','-ffast-math',str(Path(__file__).with_name('processing.c')),'-o',path],check=True)
    lib=ctypes.CDLL(path)
    lib.filter.argtypes=[ctypes.c_void_p,ctypes.c_long,ctypes.c_void_p]
    lib.filter.restype=None
    lib.limit.argtypes=[ctypes.c_void_p,ctypes.c_long,ctypes.c_double]
    lib.limit.restype=None

def eq(x,kind,hz,q=.707,db=0):
    s=2*math.pi*hz/SR
    a=math.sin(s)/(2*q)
    c=math.cos(s)
    A=10**(db/40)
    if kind=='hp':
        h=(1+c)*.5
        coeff=[h,-2*h,h,1+a,-2*c,1-a]
    elif kind=='lp':
        h=(1-c)*.5
        coeff=[h,2*h,h,1+a,-2*c,1-a]
    elif kind=='peak':
        coeff=[1+a*A,-2*c,1-a*A,1+a/A,-2*c,1-a/A]
    else: raise ValueError(kind)
    table=np.asarray(coeff[:3]+coeff[4:],float)/coeff[3]
    y=np.array(x,dtype=F,order='C',copy=True)
    assert y.ndim==1
    lib.filter(y.ctypes.data,len(y),table.ctypes.data)
    return y

def speed(x,rate,n=None):
    if n is None: n=math.ceil(len(x)/rate)
    return np.interp(np.arange(n)*rate,np.arange(len(x)),x,right=0).astype(F)

def read(path,start=0,duration=None):
    with wave.open(str(path),'rb') as w:
        hz=w.getframerate()
        w.setpos(round(start*hz))
        data=w.readframes(w.getnframes() if duration is None else round(duration*hz))
        width=w.getsampwidth()
        if width==3:
            u=np.frombuffer(data,'u1').reshape(-1,w.getnchannels(),3)[:,0,:].astype(np.int32)
            x=(((u[:,2]<<24)|(u[:,1]<<16)|(u[:,0]<<8))>>8).astype(F)/F(8388608)
        else:
            x=np.frombuffer(data,'<i'+str(width))[::w.getnchannels()].astype(F)/F(2**(width*8-1))
        if hz!=SR: x=speed(x,hz/SR)
    return x

def write(path,a):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        for i in range(0,len(a),SR*5):
            s=a[i:i+SR*5]
            assert s.ndim==2 and s.shape[1]==2 and np.max(np.abs(s))<1., (path,np.max(np.abs(s)))
            u=np.rint(s.astype(float)*8388608).clip(-8388608,8388607).astype('<i4')
            w.writeframesraw(u.view(np.uint8).reshape(-1,4)[:,:3].tobytes())

def rms(x):
    return np.sqrt(np.mean(x*x,dtype=float))
def db(x):
    return 20*np.log10(max(1.e-10,float(x)))
def fade(x,i=100,o=600):
    if i: x[:i]*=np.sin(np.linspace(0,np.pi/2,min(len(x),i)))**2
    if o: x[-o:]*=np.cos(np.linspace(0,np.pi/2,min(len(x),o)))**2
    return x

def tune(x,midi):
    """Estimate offset in cents from the lower partials, prioritising the fundamental.
    Caller selects the steady part of the take."""
    y=x[:SR]
    f=440*2**((midi-69)/12)
    n=2**int(np.ceil(np.log2(max(65536,len(y)*3))))
    p=np.abs(np.fft.rfft((y-np.mean(y))*np.hanning(len(y)),n))
    det=[]; weights=[]
    for h in range(1,6):
        base=f*h*n/SR
        left=round(base*.951)
        right=round(base*1.05)+1
        k=left+int(np.argmax(p[left:right]))
        if k<=left or k>=right-1: continue
        a,b,c=np.log(p[k-1:k+2]+1e-12)
        top=k+.5*(a-c)/(a-2*b+c-1e-15)
        det.append(1200*np.log2(top/base))
        weights.append(p[k]**1.25/h)
    if not det or sum(weights)<1e-8: return 0.
    order=np.argsort(det)
    return float(np.array(det)[order[np.searchsorted(np.cumsum(np.array(weights)[order]),sum(weights)*.5)]])
