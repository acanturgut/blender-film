// The sky: carved cumulus clouds through which sunlight is marched, thin high clouds, haze. With STORM 1 also the storm front over the island: rain curtains, sunbeams between mountains and clouds, rainbow, lightning, fire light under the clouds, and the hole that the blast wave opens. Fed by clouds_card.py
//@ types
struct P { float4 sun, E, amb, misc, lay, ex, fl, gs, gE, tg; };          // misc: drift.xy, seed, coverage; lay: base, top, 1 = carved billows (seen from the sea) or 0 = soft (flown through in shot 1); ex: hole, gorge sun, fire, rain; fl: flash place and power; gs, gE: the gorge sun; tg: x0, y0, 1/size x, 1/size y of the shadow table (island metres)
struct Cam { float4 p0, f0, r0, u0, p1, f1, r1, u1, k; };          // place, forward, right, up when the shutter opens and when it closes; k: tan of half the view, height/width, picture, samples
//@ shared
#define sat(x) clamp(x, 0.f, 1.f)
#define BR(x) textureLod(B, x, 0.f)
#define DR(x) textureLod(D, x, 0.f)
uint3 pcg(uint3 v) { v = v*1664525u+1013904223u; v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y; v ^= v>>16u; v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y; return v; }
float rnd(int2 q, int k) { return float(pcg(uint3(uint2(q), uint(k))).x&0xffffffu)/16777215.f; }
float ramp(float a, float b, float x) { float t = clamp((x-a)/(b-a), 0.f, 1.f); return t*t*(3-2*t); }          // smoothstep that may also run downwards
float rm(float x, float a, float b, float c_, float d) { return c_+(x-a)/(b-a)*(d-c_); }
float3 h33(int3 p, int f, uint s) { return float3(pcg(uint3((p+f)%f)+uint3(s, s*7u, s*13u))&0xffffffu)/16777215.f; }
float worley(float3 x, int f, uint s) { x *= float(f); int3 i = int3(floor(x)); float3 u = fract(x); float d = 1e9f; for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int e = -1; e < 2; e++) { float3 r = float3(a, b, e)+h33(i+int3(a, b, e), f, s)-u; d = min(d, dot(r, r)); } return 1-sat(sqrt(d)); }
float perlin(float3 x, int f, uint s) { x *= float(f); int3 i = int3(floor(x)); float3 u = fract(x), w = u*u*u*(u*(u*6-15)+10); float v[8]; for (int k = 0; k < 8; k++) { int3 o = int3(k&1, (k>>1)&1, (k>>2)&1); v[k] = dot(normalize(h33(i+o, f, s)*2-1), u-float3(o)); }
  float4 a = mix(float4(v[0], v[2], v[4], v[6]), float4(v[1], v[3], v[5], v[7]), w.x); float2 b = mix(a.xz, a.yw, w.y); return mix(b.x, b.y, w.z); }
float wf(float3 p, int f, uint s) { return worley(p, f, s)*.625f+worley(p, f*2, s+1u)*.25f+worley(p, f*4, s+2u)*.125f; }
float hg(float m, float g) { return (1-g*g)/(12.566371f*pow(max(1+g*g-2*g*m, 1e-4f), 1.5f)); }
float2 roots(float a, float b, float q0) { if (a < 1e-14f) return float2(-q0/b, 1e9f); float q = b*b-4*a*q0; if (q < 0) return float2(-1); q = sqrt(q); float x = b > 0 ? -2*q0/(b+q) : (-b+q)/(2*a), y = b > 0 ? (-b-q)/(2*a) : -2*q0/(b-q); return float2(min(x, y), max(x, y)); }
float2 slab(float3 o, float3 d, float R0, float R1) {          // where a ray enters and leaves the curved layer
  float R = 6371000.f, oz = o.z+dot(o.xy, o.xy)/(2*R), a = dot(d.xy, d.xy)/(2*R), b = d.z+dot(o.xy, d.xy)/R, lo = oz-R0, hi = oz-R1, z0 = 0, z1; float2 A = roots(a, b, lo), F = roots(a, b, hi);
  if (lo < 0) { z0 = A.y; if (A.y < 0) return float2(0, -1); z1 = F.y; } else if (hi > 0) { if (F.x < 0 && F.y < 0) return float2(0, -1); z0 = max(F.x, 0.f); z1 = A.x > 0 ? A.x : F.y; } else z1 = min(A.x > 0 ? A.x : 1e9f, F.y > 0 ? F.y : 1e9f); return float2(z0, z1); }
#ifdef HAS_B
float cover(float2 q) {          // weather map: big fields, gaps, clear sky over the ship's own patch of sea
  float a = BR(float3(q/21000.f, .31f)).r, b = BR(float3(q.yx/7300.f+.4f, .77f)).r, e1 = BR(float3(q/3100.f+.13f, .52f)).r, v = sat((a*.42f+b*.34f+e1*.24f-.68f)*5.2f+c.misc.w+.04f*c.lay.z);
  float2 e = q-float2(-300, 1200), su = normalize(c.sun.xy); float hole = smoothstep(1500.f, 3300.f, length(e*float2(.8f, .5f))), al = dot(q, su), ac = abs(dot(q, float2(-su.y, su.x))), lane = 1-smoothstep(2500.f, 6000.f, al)*(1-smoothstep(.10f, .34f, ac/max(al, 1.f)))*.72f; return sat(v*mix(.12f, 1.f, hole)*lane); }
#if STORM
float storm(float2 q) {          // share of storm over a place: a front across the valley, open towards the sun
  float2 su = normalize(c.sun.xy); float al = dot(q, su), ac = abs(dot(q, float2(-su.y, su.x))); if (al < -4100 || al > 3300 || ac > 7600) return 0.f; float n1 = BR(float3(q/6100.f+.21f, .13f)).g, n2 = BR(float3(q/1700.f+.6f, .47f)).g, bay = exp(-ac*ac/360000.f); al += (n1-.55f)*1500+(n2-.55f)*900; ac += (n1-.55f)*1500;
  float s = smoothstep(-3350.f, -2700.f, al)*(1-smoothstep(mix(2150.f, 1350.f, bay), mix(2600.f, 1800.f, bay), al))*(1-smoothstep(4300.f, 6500.f, ac)); if (c.ex.x > 1) s *= smoothstep(c.ex.x-120, c.ex.x+150, length(q)+(n2-.55f)*420); return s; }
#endif
float density(float3 p, float t, bool fine) {
  float alt = p.z+dot(p.xy, p.xy)/12742000.f, h = (alt-c.lay.x)/(c.lay.y-c.lay.x); if (h <= 0 || h >= 1) return 0.f; float2 q = p.xy+c.misc.xy; float cov = cover(q);
#if STORM
  float st = storm(p.xy), lump = 0; cov *= 1-smoothstep(.02f, .3f, st); if (st > .01f) { lump = BR(float3(q/900.f, .71f)).g; cov = max(cov, st*.99f); h -= (1-lump)*.075f*st; if (h <= 0) return 0.f; }
#endif
  if (cov < .02f) return 0.f; float3 r = float3(q, alt); bool bil = c.lay.z > .5f; float3 wq = bil ? (DR(r/2300.f+.37f).rgb-.5f)*float3(620, 620, 300) : float3(0); float4 n = BR((r+wq)/float3(3900, 3900, 3300)); float w = n.g*.625f+n.b*.25f+n.a*.125f, b = sat(rm(n.r, -(1-w)*.9f, 1.f, 0.f, 1.f)), top = mix(.35f, 1.f, sat(cov*1.25f));
#if STORM
  if (st > .01f) { b = mix(b, .62f+.38f*b, sat(st*1.6f)); top = mix(top, .34f+.34f*BR(float3(q/2700.f+.3f, .2f)).g+.10f*lump, sat(st*2)); }
#endif
  float d = sat(rm(b*smoothstep(0.f, .07f, h)*ramp(top, top*.45f, h), 1-cov, 1.f, 0.f, 1.f))*(.45f+.55f*h);
#if STORM
  if (c.ex.x > 759.9f) d *= smoothstep(155.f, 225.f, length(p.xy-float2(-1750, 2395)));          // a few torn scraps at the rim of the open hole looked like paper
#endif
  if (d <= 0) return 0.f; float4 k = DR(r/610.f); float e;
  if (bil) { e = k.r*.5f+k.g*.3f+k.b*.2f; e = mix(mix(1-e, e, .45f), e, sat(h*7)); float4 kk = DR((r+n.gba*120)/1430.f); e = e*.62f+(kk.r*.55f+kk.g*.30f+kk.b*.15f)*.38f; d = rm(d, e*.70f*(1-d*.45f), 1.f, 0.f, 1.f); } else { e = k.r*.6f+k.g*.27f+k.b*.13f; e = mix(1-e, e, sat(h*5)); d = rm(d, e*.42f*(1-d*.6f), 1.f, 0.f, 1.f); } if (d <= 0) return 0.f;
  if (fine && t < 24000) { float4 m = DR((r+k.rgb*40)/118.f); float z = m.r*.5f+m.g*.3f+m.b*.2f, g = 1-smoothstep(8000.f, 24000.f, t); d = rm(d, bil ? z*.44f*g*(1-d*.4f) : z*.26f*g*(1-d*.5f), 1.f, 0.f, 1.f); if (d > 0 && t < 900) { float4 o = DR((r+m.gbr*9)/23.f); d = rm(d, (o.r*.5f+o.g*.3f+o.b*.2f)*.24f*(1-smoothstep(300.f, 900.f, t)), 1.f, 0.f, 1.f); } }
  return sat(d); }
struct Lit { float3 L; float T, dist; };          // light on the way, what still gets through, how far away
Lit march(float3 o, float3 d, float j, int steps, float maxd) {
  float2 s = slab(o, d, c.lay.x, c.lay.y); Lit r; r.L = float3(0); r.T = 1; r.dist = 0; float t = max(s.x, 0.f), e = min(min(s.y, maxd), 160000.f), mu = dot(d, c.sun.xyz), all_ = 0, skip = 0; if (e <= t) return r;
  float ph[4]; for (int i = 0; i < 4; i++) { float g = pow(.62f, float(i)); ph[i] = mix(hg(mu, .82f*g), hg(mu, -.22f*g), .42f); }
  for (int n = 0; n < steps && t < e && r.T > .004f; n++) { j = fract(j+.6180340f); bool wide = skip > 3; float dt = max(2.5f, t*.0046f)*(wide ? 2.4f : 1.f); float3 p = o+d*(t+dt*j); float x = density(p, t, true); if (x > .0008f && wide) { skip = 0; continue; }          // every step looks at a random depth; a cloud met in a long stride is walked again in short ones
    if (x > .0008f) { skip = 0; float tau = 0, l = 18, h = sat((p.z+dot(p.xy, p.xy)/12742000.f-c.lay.x)/(c.lay.y-c.lay.x)); for (int i = 0; i < 7; i++) { tau += density(p+c.sun.xyz*l*.75f, t+400*i, i < 3)*l*(i == 0 ? 1.f : .5f); l *= 2.05f; } tau *= .052f;
      float3 G = float3(0); float a = 1, b = 1; for (int i = 0; i < 4; i++) { G += c.E.rgb*(b*ph[i]*exp(-tau*a)); a *= .38f; b *= .62f; } float3 A = c.amb.rgb*(.30f+.70f*h)*(1-.35f*x)+c.E.rgb*c.sun.z*.018f*(1-h);
#if STORM
      A *= mix(1.f, .26f+1.35f*h, storm(p.xy)); if (c.ex.z > 0) { float3 v = p-float3(0, 0, 190); A += float3(1, .40f, .095f)*(c.ex.z/(12.566f*dot(v, v))*.42f*exp(-max(p.z-c.lay.x, 0.f)/95)); } if (c.fl.w > 0) { float3 v = p-c.fl.xyz; float r2 = dot(v, v); A += float3(.80f, .88f, 1.12f)*(c.fl.w/(12.566f*(r2+90000))*exp(-sqrt(r2)/1300)); }
#endif
      float Tr = exp(-sat(x*1.9f)*.080f*dt), w = r.T*(1-Tr); r.L += (G*1.75f+A*.95f)*w; all_ += w; r.dist += w*t; r.T *= Tr; } else skip++; t += dt; }
  r.dist = all_ > 0 ? r.dist/all_ : 0; return r; }
#endif
#ifdef HAS_S
float3 skyat(float3 d) { return textureLod(S, float2(.5f-atan(d.y, d.x)/6.2831853f, acos(clamp(d.z, -1.f, 1.f))/3.14159265f), 0.f).rgb; }
float3 haze(float3 d) { return skyat(normalize(float3(d.xy, max(d.z, .02f)))); }
float3 cirrus(float3 o, float3 d, float3 bg) { if (d.z < .012f) return bg; float a = dot(d.xy, d.xy)/12742000.f, t = 2*7600/(d.z+sqrt(d.z*d.z+4*a*7600)), mu = dot(d, c.sun.xyz); float2 q = (o+d*t).xy+c.misc.xy, w = float2(q.x*.8f+q.y*.6f, -q.x*.6f+q.y*.8f);
  float f = BR(float3(w/float2(76000, 21000), .2f)).r*.55f+DR(float3(w/float2(30000, 5200), .6f)).r*.30f+DR(float3(w/float2(9000, 1300), .1f)).g*.2f, m = BR(float3(q/93000.f, .62f)).r, k = smoothstep(.46f, .95f, f)*smoothstep(.44f, .72f, m)*.34f*smoothstep(.012f, .10f, d.z); return mix(bg, c.E.rgb*(hg(mu, .7f)*.55f+.10f)+c.amb.rgb*.5f, k); }
float3 full(float3 o, float3 d, float j, int steps) { Lit r = march(o, d, j, steps, 1e9f); float f = exp(-r.dist/38000); return r.L*f+haze(d)*(1-f)*(1-r.T)+cirrus(o, d, skyat(d))*r.T; }
#if STORM
struct Air { float3 L; float T; };
float under(float3 p, int k) {          // 1 in the sun, 0 in the shadow of the mountains. The sky was baked for a sun at 120 degrees, so sky metres are turned into island metres
  float2 i = float2(-.142629f*p.x+.989776f*p.y+4450, -.989776f*p.x-.142629f*p.y), u = (i-c.tg.xy)*c.tg.zw; if (any(lessThan(u, float2(0))) || any(greaterThan(u, float2(1)))) return 1.f; float2 h = textureLod(Q, u, 0.f).xy; return smoothstep(-14.f, 26.f, p.z-(k == 0 ? h.x : h.y)); }
float rainy(float3 p) {          // drops in the air: slanted curtains under the storm
  if (p.z > c.lay.x+120) return 0.f; float2 q = p.xy+float2(.35f, -.12f)*(c.lay.x-p.z), w = q+c.misc.xy*3; float s = storm(q); if (s < .02f) return 0.f; return s*(.16f+1.5f*smoothstep(.50f, .76f, BR(float3(w/2600.f+.17f, .35f)).g*.55f+DR(float3(w/950.f, .8f)).r*.45f)); }
Air air(float3 o, float3 d, float j, float len, int N) {
  Air r; r.L = float3(0); r.T = 1; float e = min(len, 15000.f), roof = c.lay.x+100; if (o.z > roof && d.z >= 0) return r; float t0 = o.z > roof ? (roof-o.z)/d.z : 0.f; if (d.z > 1e-4f && o.z < roof) e = min(e, (roof-o.z)/d.z); if (d.z < -1e-4f) e = min(e, min(-o.z, -1.f)/d.z); if (e <= t0) N = 0;
  float2 su = normalize(c.sun.xy), slope = c.sun.xy/c.sun.z; float mu = dot(d, c.sun.xyz), co = clamp(mu/length(c.sun.xy), -1.f, 1.f), si = sqrt(1-co*co)*(d.x*su.y-d.y*su.x > 0 ? -1.f : 1.f), mg = dot(d, c.gs.xyz), ph = .20f*hg(mu, .90f)+.09f*hg(mu, .45f)+.05f*hg(mu, 0.f), pg = .5f*hg(mg, .72f)+.5f*hg(mg, .05f), an = acos(clamp(mu, -1.f, 1.f))*57.29578f;
  float3 hz = skyat(normalize(float3(su.x*co-su.y*si, su.x*si+su.y*co, .02f))), b1 = (an-float3(137.7f, 138.9f, 140.1f))/float3(.62f, .55f, .60f), b2 = (an-float3(129.4f, 127.6f, 125.6f))/float3(.9f, .85f, .9f), bow = exp(-b1*b1)*.110f+exp(-b2*b2)*.030f+smoothstep(138.f, 146.f, an)*.012f; float a = t0;
  for (int i = 0; i < N; i++) { float b = t0+(e-t0)*pow((i+1.f)/N, 1.7f), dt = b-a, t = a+dt*j; a = b; j = fract(j+.618034f); float3 p = o+d*t; p.z += dot(p.xy-o.xy, p.xy-o.xy)/12742000.f; if (p.z > roof) continue;
    float sr = rainy(p)*c.ex.w*.00036f, up = storm(p.xy), gm = 0, sh = .00012f*exp(-max(p.z, 0.f)/1500), vis = under(p, 0); if (c.ex.y > .01f) gm = c.ex.y*.00075f*exp(-max(p.z-15, 0.f)/170)*ramp(-2700.f, -3100.f, dot(p.xy, su))*(.45f+1.1f*DR((p+float3(c.misc.x*4, 0, 0))/420.f).r); float sg = sr+sh+gm;
    if (vis > 0) vis *= 1-smoothstep(.15f, .75f, storm(p.xy+slope*max(c.lay.x+150-p.z, 0.f))); float vg = c.ex.y > .01f ? under(p, 1)*c.ex.y : 0.f;
    float3 L = (hz*(.32f+.68f*max(vis, vg))*(1-.45f*up)*sh+(c.E.rgb*vis*(ph+bow)+c.gE.rgb*vg*pg+c.amb.rgb*(.62f-.34f*up))*(sr+gm))/sg; if (c.ex.z > 0) { float3 v = p-float3(0, 0, 170); L += float3(1, .40f, .095f)*(c.ex.z/(12.566f*(dot(v, v)+2500))*.08f); } if (c.fl.w > 0) { float3 v = p-c.fl.xyz; L += float3(.8f, .88f, 1.12f)*(c.fl.w/(12.566f*(dot(v, v)+90000))*.08f); }
    float z = exp(-sg*dt); r.L += r.T*(1-z)*L; r.T *= z; } if (len > 15000 && len < 9e7f) { float z = exp(-.00011f*(len-15000)); r.L += r.T*(1-z)*hz; r.T *= z; } return r; }
#endif
#endif
//@ gen 4 4 4 | block P c | write RGBA16F t d
void main() { CELL; uint s = uint(c.misc.z); float3 p = (float3(g)+.5f)/128.f; float a = 1, sum = 0, n = 0; int f = 4; for (int o = 0; o < 6; o++) { sum += a*perlin(p, f, s+uint(40+o)); n += a; a *= .55f; f *= 2; }
  float w1 = wf(p, 4, s+1u); imageStore(t, g, float4(sat(rm(sat(sum/n*1.7f+.5f), 0.f, 1.f, w1*.72f, 1.f)), w1, wf(p, 8, s+5u), wf(p, 14, s+9u))); imageStore(d, g, float4(wf(p, 5, s+21u), wf(p, 10, s+25u), wf(p, 20, s+29u), worley(p, 40, s+33u))); }
//@ pano 16 8 1 | block P c | tex3 B D | tex2 S Q | io float O | ivec4 sz
void main() { CELL; int2 q = int2(g.x, g.y+sz.w); float3 L = float3(0); for (int k = 0; k < 4; k++) { float2 u = (float2(q)+float2(rnd(q, k), rnd(q, k+9)))/float2(sz.xy); float az = 6.2831853f*(.5f-u.x), el = 1.5707963f-3.14159265f*u.y; float3 d = float3(cos(el)*cos(az), cos(el)*sin(az), sin(el)), dd = normalize(float3(d.xy, max(d.z, .0015f)));
#if STORM
    float3 o = c.fl.xyz; if (o.z > c.lay.x+200 && d.z < -.002f) { Lit w = march(o, d, rnd(q, k+20), 300, -o.z/d.z); L += w.L+w.T*(float3(.030f, .036f, .030f)*c.amb.rgb*3.14159f+float3(.012f, .013f, .010f)*c.E.rgb*c.sun.z); continue; } Air x = air(o, dd, rnd(q, k+31), 1e9f, 30); L += x.L+x.T*full(o, dd, rnd(q, k+20), 420); }
#else
    L += full(float3(0, 0, 30), dd, rnd(q, k+20), 420); }
#endif
  int i = (q.y*sz.x+q.x)*3; O[i] = L.x/4; O[i+1] = L.y/4; O[i+2] = L.z/4; }
//@ shadow 16 8 1 | block P c | tex3 B D | io float O | ivec4 sz
void main() { CELL; int2 q = int2(g.x, g.y+sz.w); float2 u = ((float2(q)+.5f)/float(sz.x)-.5f)*float(sz.z); float3 o = float3(u.x, -u.y, 0); float2 s = slab(o, c.sun.xyz, c.lay.x, c.lay.y); float t = 0; for (int i = 0; i < 90; i++) t += density(o+c.sun.xyz*mix(s.x, s.y, (i+.5f)/90.f), 9000.f, false); O[q.y*sz.x+q.x] = exp(-t*(s.y-s.x)/90*.052f*.55f); }          // how much sun reaches places at sea level
//@ frame 16 8 1 | block P c | block Cam m | tex3 B D | tex2 S | in vec2 Z | io vec4 O | ivec4 sz
void main() { CELL; int2 q = int2(g.x, g.y+sz.w); float4 A = float4(0); int N = int(m.k.w), fr = int(m.k.z); float2 za = sz.z == 1 ? Z[q.y*sz.x+q.x] : float2(0);          // Z: depth and coverage of the scene; sz.z = 2: only the sky, as a backdrop
  for (int k = 0; k < N; k++) { float s = (k+rnd(q, k+fr*31))/N; float3 o = mix(m.p0.xyz, m.p1.xyz, s), f = mix(m.f0.xyz, m.f1.xyz, s), r = mix(m.r0.xyz, m.r1.xyz, s), v = mix(m.u0.xyz, m.u1.xyz, s); float2 u = (float2(q)+float2(rnd(q, k+7+fr*17), rnd(q, k+13+fr*5)))/float2(sz.xy)*2-1; float3 d = normalize(f+r*u.x*m.k.x-v*u.y*m.k.x*m.k.y);
    float j = rnd(q, k+23+fr*3), dip = -sqrt(2*max(o.z, 1.f)/6371000.f); float3 dd = normalize(float3(d.xy, max(d.z, dip+.0004f))); if (sz.z > 0) { float4 X = float4(0); if (za.y > .002f) { Lit w = march(o, d, j, 850, za.x/max(dot(d, f), .05f)); X = float4(w.L*za.y, w.T); } if (za.y < .998f) X += float4((1-za.y)*full(o, dd, j, 850), 0); A += X; } else if (d.z > dip) A += float4(full(o, dd, j, 850), 0); else { Lit w = march(o, d, j, 850, o.z/max(-d.z, 1e-4f)); A += float4(w.L, w.T); } } O[q.y*sz.x+q.x] = A/N; }
//@ plate 16 8 1 | block P c | block Cam m | tex3 B D | tex2 S Q | in vec2 Z | io vec4 O O2 | ivec4 sz
void main() { CELL; int2 q = int2(g.x, g.y+sz.w); int at = q.y*sz.x+q.x, N = int(m.k.w), fr = int(m.k.z), NA = min(N, m.p0.z > c.lay.x+100 ? 16 : 4); float4 A = float4(0), X = float4(0); float zf = sz.z == 1 ? Z[at].y : 0.f; bool cov = sz.z == 1 && Z[at].x < -.5f;          // Z: near and far of what stands in this place, in metres along the view
  for (int k = 0; k < (cov ? NA : N); k++) { float s = (k+rnd(q, k+fr*31))/N; float3 o = mix(m.p0.xyz, m.p1.xyz, s), f = mix(m.f0.xyz, m.f1.xyz, s), r = mix(m.r0.xyz, m.r1.xyz, s), v = mix(m.u0.xyz, m.u1.xyz, s); float2 u = (float2(q)+float2(rnd(q, k+7+fr*17), rnd(q, k+13+fr*5)))/float2(sz.xy)*2-1; float3 d = normalize(f+r*u.x*m.k.x-v*u.y*m.k.x*m.k.y);
    float j = rnd(q, k+23+fr*3), dip = -sqrt(2*max(o.z, 1.f)/6371000.f); float3 dd = normalize(float3(d.xy, max(d.z, dip+.0004f)));
    if (!cov && o.z > c.lay.x+100 && d.z < dip) { float ts = 2*o.z/(-d.z+sqrt(max(d.z*d.z-4*o.z*dot(d.xy, d.xy)/12742000.f, 0.f))); Air b = air(o, d, j, ts, 24); Lit w = march(o, d, j, 850, ts); float3 hz = haze(d); float fd = exp(-w.dist/38000); A += float4(w.L*fd+hz*(1-fd)*(1-w.T)+w.T*(b.L+b.T*hz*.7f), 0); }          // from above the clouds, past the end of the modelled sea: more clouds over hazy water (the last row pulled down looked like blocks)
    else if (!cov) { Air a = air(o, dd, j, 1e9f, 30); float3 L = a.L; if (a.T > .004f) L += a.T*full(o, dd, j, 850); A += float4(L, 0); }
    if (k < NA && zf > 0) { float len = zf/max(dot(d, f), .05f); Air b = air(o, d, rnd(q, k+51+fr*7), len, 24); if (o.z > c.lay.x-200 || zf > 1500) { bool hi = o.z > c.lay.x+100; Lit w = march(o, d, j, hi ? 850 : 300, len); if (hi) { float fd = exp(-w.dist/38000); b.L = w.L*fd+haze(d)*(1-fd)*(1-w.T)+w.T*b.L; } else b.L += b.T*w.L; b.T *= w.T; } X += float4(b.L, b.T); } }
  O[at] = A/N; O2[at] = zf > 0 ? X/NA : float4(0, 0, 0, 1); }
