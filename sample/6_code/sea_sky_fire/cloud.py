"""Single cumulus clouds as density grids, for places where camera and jets fly right through one.   python 6_code/sea_sky_fire/cloud.py <file.vdb> [seed]  ->  one cloud, checked"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os, math, numpy as np

def fbm(n, dx, scales, seed):
    """band noise with bumps of the given sizes in metres, each a little weaker than the one before"""
    r = np.random.default_rng(seed); K = np.sqrt(sum(q*q for q in np.meshgrid(np.fft.fftfreq(n[0], dx), np.fft.fftfreq(n[1], dx), np.fft.rfftfreq(n[2], dx), indexing='ij'))).astype(np.float32); F = np.fft.rfftn(r.standard_normal(n).astype(np.float32)); out = 0
    for k, c in enumerate(scales): a = np.fft.irfftn(F*np.exp(-.5*((K-1/c)/(.45/c))**2), s=n).astype(np.float32); out = out+a/a.std()*.62**k
    return out
def balls(R, rng):
    """cauliflower: big bubbles, smaller ones on their backs, smallest on top; flat below"""
    B = [(np.array([rng.uniform(-.62, .62)*R[0], rng.uniform(-.62, .62)*R[1], rng.uniform(-.30, .30)*R[2]]), rng.uniform(.34, .52)*R[2]*1.15) for _ in range(9)]; out = list(B)
    for n, k in ((9, .50), (7, .46)):
        N = []
        for c, r in B:
            for _ in range(n): d = rng.standard_normal(3); d[2] = abs(d[2])*.9-.15; d /= np.linalg.norm(d); N.append((c+d*r*.86, r*k*rng.uniform(.75, 1.2)))
        out += N; B = N
    return out
def cumulus(path, R=(150., 130., 85.), dx=1.6, seed=1, soft=7.):
    """writes the cloud, centred on the origin -> grid size"""
    rng = np.random.default_rng(seed); lo = -np.array(R)*1.25; n = tuple(int(q) for q in np.ceil(-2*lo/dx/8)*8); D = np.full(n, -30., np.float32); ax = [lo[i]+(np.arange(n[i])+.5)*dx for i in range(3)]
    for c, r in balls(R, rng):
        a = [max(0, int((c[i]-r*1.5-lo[i])/dx)) for i in range(3)]; b = [min(n[i], int((c[i]+r*1.5-lo[i])/dx)+1) for i in range(3)]
        if any(p >= q for p, q in zip(a, b)): continue
        g = r-np.sqrt(sum(np.square(ax[i][a[i]:b[i]]-c[i]).reshape([-1 if j == i else 1 for j in range(3)]) for i in range(3))); s = D[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; np.maximum(s, g, out=s)
    N = fbm(n, dx, (34., 17., 8.5, 4.6), seed+1); z = ax[2].reshape(1, 1, -1); D = D+4.2*N-3.*np.abs(fbm(n, dx, (11., 6.), seed+2)); H = np.clip((D+1.)/soft, 0, 1); H = H*H*(3-2*H)*(.72+.28*np.clip(N*.5+.5, 0, 1)); H *= np.clip((z+R[2]*.52+3*N)/14., 0, 1); H = H.astype(np.float32); H[H < .012] = 0
    edge = max(H[[0, -1]].max(), H[:, [0, -1]].max(), H[:, :, [0, -1]].max()); assert edge < .5, 'the cloud is cut off by its box'
    import openvdb as vdb
    g = vdb.FloatGrid(); g.copyFromArray(H); g.name = 'density'; g.gridClass = vdb.GridClass.FOG_VOLUME; g.transform = vdb.createLinearTransform([[dx, 0, 0, 0], [0, dx, 0, 0], [0, 0, dx, 0], [lo[0]+dx/2, lo[1]+dx/2, lo[2]+dx/2, 1]]); g.saveFloatAsHalf = True; g.prune(); vdb.write(path, grids=[g]); print('cloud %s, %.0f%% of the box filled' % (n, 100*(H > .02).mean())); return n
def show(name, at, R, seed, dens=.026, turn=0., dx=1.6):
    """puts a cloud into the scene; the grid is made once"""
    import bpy
    p = HERE+'/8_work/simulations/sky/cumulus'; os.makedirs(p, exist_ok=True); p = '%s/%d_%d_%d_%d.vdb' % (p, *R, seed)
    if not os.path.exists(p): cumulus(p, R, dx, seed)
    v = bpy.data.volumes.new(name); v.filepath = p; m = bpy.data.materials.get('cumulus')
    if not m:
        m = bpy.data.materials.new('cumulus'); t = m.node_tree; t.nodes.clear(); at_ = t.nodes.new('ShaderNodeAttribute'); at_.attribute_name = 'density'; k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.name = 'thick'; k.inputs[1].default_value = dens; s = t.nodes.new('ShaderNodeVolumeScatter'); s.inputs['Color'].default_value = (.995, .996, 1., 1); s.inputs['Anisotropy'].default_value = .55; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(at_.outputs['Fac'], k.inputs[0]); t.links.new(k.outputs[0], s.inputs['Density']); t.links.new(s.outputs[0], o.inputs['Volume'])
    v.materials.append(m); o = bpy.data.objects.new(name, v); o.location = at; o.rotation_euler = (0, 0, turn); bpy.context.scene.collection.objects.link(o); return o
def climb():
    """the cloud into which the jets climb at the end of scene 12: it hangs right over their way"""
    import mission as X, bpy
    E, D, _, _ = X.camera(np.array([2.60])); show('Climb', tuple(E[0]+D[0]*45), (150, 130, 85), 4); bpy.context.scene.cycles.volume_bounces = 8
if __name__ == '__main__': cumulus(sys.argv[1], seed=int(sys.argv[2]) if len(sys.argv) > 2 else 1)
