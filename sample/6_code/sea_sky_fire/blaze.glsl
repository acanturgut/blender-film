// Fire, black smoke and dust as real flowing gas, and the renderer that draws them without any noise. Fed by blaze_card.py
//@ types
struct U { float4 lo; int4 n; float dt, wind, t, eps; int ground; float fade, seed, x; };          // the gas. lo.w = cell size; n.w: with a shock wave over the ground
struct Q { float4 lo; int4 n; float4 e0, f0, r0, u0, e1, f1, r1, u1, sun, sune, sky, gnd, haze, k, k2; };          // the picture. lo.w cell; n.w lamps; e0.w how much of the smoke stops the light on its way in (1 close by; from far away less, or a dense cloud has no lit and no dark side); e1.w metres by which slow winds push the smoke out of shape; r0.w, r1.w = tangent of half the width; k: soot, dust, glow, shutter in seconds; k2: weight of set A, aspect, seed, samples
//@ shared
#define P(g) (u.lo.xyz+(float3(g)+.5f)*u.lo.w)
#define GET(q, i) texelFetch(q, i, 0)
#define AT(q, x, n) textureLod(q, (x)/float3(n), 0.f)          // between the cells, x counted in cells
#define HOLD(j, n) clamp(j, int3(0), (n)-1)
#define CORNER(k) int3((k)&1, ((k)>>1)&1, ((k)>>2)&1)
#define SIDE(k) int3((k) == 0 ? 1 : 0, (k) == 1 ? 1 : 0, (k) == 2 ? 1 : 0)
#define OFF(j, n) (any(lessThan(j, int3(0))) || any(greaterThanEqual(j, n)))
float ramp(float a, float b, float x) { float t = clamp((x-a)/(b-a), 0.f, 1.f); return t*t*(3-2*t); }          // smoothstep that may also run downwards
#ifdef HAS_N
float4 ns(float3 p) { return textureLod(N, p/64, 0.f); }
float3 breeze(float3 p) { float z = u.ground > 0 ? max(p.z-u.lo.z, 0.f) : 30.f, q = u.wind*(.42f+.58f*(1-exp(-z/2.2f))); float3 w = float3(p.x+u.wind*u.t, p.y, p.z), k = float3(1.f, 1.f, .6f*min(1.f, z)); return float3(-q, 0, 0)+q*.17f*k*ns(w*.23f).xyz+q*.08f*k*ns(w*.7f).yzx; }
#endif
float3 heat(float T) { T = T < 1 ? T : 1+(T-1)*.55f; float K = 820+T*830, i = 1.7f*exp(-15500*(1/K-1/1700.f)); return i*float3(1.f, 1.678f*exp(-2573/K), 3.88f*exp(-7355/K)); }          // glowing soot: dull red, orange, yellow, nearly white
//@ start 8 4 4 | block U u | tex3 N | write RGBA16F v d
void main() { CELL; imageStore(v, g, float4(breeze(P(g)), 0)); imageStore(d, g, float4(0)); }
//@ back 8 4 4 | block U u | tex3 v q | write RGBA16F o | float s
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*s*u.dt*.5f/u.lo.w, u.n.xyz).xyz; imageStore(o, g, AT(q, x-m*s*u.dt/u.lo.w, u.n.xyz)); }
//@ correct 8 4 4 | block U u | tex3 v q f r | write RGBA16F o
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*u.dt*.5f/u.lo.w, u.n.xyz).xyz, c = x-m*u.dt/u.lo.w; float4 lo = float4(1e9f), hi = float4(-1e9f); int3 i = int3(floor(c-.5f)); for (int k = 0; k < 8; k++) { float4 w = GET(q, HOLD(i+CORNER(k), u.n.xyz)); lo = min(lo, w); hi = max(hi, w); }
  imageStore(o, g, clamp(GET(f, g)+.5f*(GET(q, g)-GET(r, g)), lo, hi)); }
//@ force 8 4 4 | block U u | tex3 v d vt N m | write RGBA16F vo dn | write R16F sw
float3 V(int3 j) { return GET(v, HOLD(j, u.n.xyz)).xyz; }
float3 W(int3 j) { float3 r = GET(vt, HOLD(j, u.n.xyz)).xyz; if (j.z < 0 && u.ground > 0) r.z = -r.z; return r; }
float3 curl(int3 i) { float3 X = V(i+int3(1, 0, 0))-V(i-int3(1, 0, 0)), Y = V(i+int3(0, 1, 0))-V(i-int3(0, 1, 0)), Z = V(i+int3(0, 0, 1))-V(i-int3(0, 0, 1)); return float3(Y.z-Z.y, Z.x-X.z, X.y-Y.x)/(2*u.lo.w); }
void main() { CELL; if (GET(m, g).x > .5f) { imageStore(vo, g, float4(0)); imageStore(dn, g, float4(0)); imageStore(sw, g, float4(0)); return; }
  float3 p = P(g); float h = u.lo.w, up = p.z-u.lo.z, age = u.t+u.x; int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1);
  float4 w = GET(v, g), qq = GET(d, g); float q = qq.x, fu = qq.y, dust = qq.z, T = w.w; float3 a = w.xyz-.22f/16*(V(g+2*X)+V(g-2*X)+V(g+2*Y)+V(g-2*Y)+V(g+2*Z)+V(g-2*Z)-4*(V(g+X)+V(g-X)+V(g+Y)+V(g-Y)+V(g+Z)+V(g-Z))+18*w.xyz);          // waves two cells long are invisible to the pressure: take them out here, or fire shows flat threads
  if (q+fu+dust+T > .003f) { float3 c = curl(g), G = float3(length(curl(g+X))-length(curl(g-X)), length(curl(g+Y))-length(curl(g-Y)), length(curl(g+Z))-length(curl(g-Z))); float L = length(G); if (L > 1e-4f) a += u.dt*u.eps*h*cross(G/L, c); }
  a.z += u.dt*(min(T, 2.5f)*26.f-q*.2f-dust*.9f);
  { float k = exp(-u.dt*clamp((W(g+X).x-W(g-X).x+W(g+Y).y-W(g-Y).y+W(g+Z).z-W(g-Z).z)*.5f/h, -4.f, 12.f)); q *= k; T *= k; dust *= k; }          // where the air is not perfectly balanced, thin or thicken instead of making smoke
  { float z = clamp(T*1.3f, 0.f, 1.6f)*ramp(-.02f, .10f, age)*(1-.55f*ramp(.25f, .9f, age)); if (z > .02f) { float3 e = float3(0, 0, -u.t); a += u.dt*z*(130*ns(p*.16f+e*2.2f+u.seed).xyz+170*ns(p*.42f+e*4.5f+7).yzx+150*ns(p*1.05f+e*8+19).zxy+110*ns(p*2.3f+e*14+31).xzy); } }          // fire is never smooth: it wrinkles on every scale
  float rate = .7f+6.5f*ramp(1.15f, .22f, fu)+11*exp(-age/.06f)+3*ramp(1.5f, 2.6f, T), burn = fu*(1-exp(-u.dt*rate*ramp(.10f, .40f, T))); fu -= burn; T += burn*1.7f; q += burn*3.6f; imageStore(sw, g, float4(min(burn*2.5f/u.dt, 60.f)));          // rich gas hardly burns; where air gets to it, at the skin and in the folds, it flames for seconds. It swells and leaves soot
  T -= u.dt*(.26f*T+.27f*T*T*T)*mix(1.35f, .40f, ramp(.6f, 4.5f, q)); T = max(T, 0.f); q *= exp(-u.dt*u.fade*(1+1.2f*exp(-q*2.5f))); dust *= exp(-u.dt*.10f*(1+2*exp(-dust*3)));          // it glows itself cool, brightest first
  if (u.ground > 0 && up < 1.4f) { float s = length(a.xy)-9; if (s > 0) { s = min(s, 60.f); dust += u.dt*s*.42f*max(0.f, .6f+.9f*ns(p*.35f).w+.7f*ns(p*1.3f).x)*ramp(1.4f, .3f, up); a.z += u.dt*s*3.2f*max(0.f, ns(p*.21f+u.t*1.7f).y+.25f); } }          // the wind of the blast tears dust from the ground
  if (u.n.w > 0 && up < 9) { float l = length(p.xy), s = age-.02f-max(l-26.f, 0.f)/210.f; if (s > 0 && s < .17f && l > 25 && l < 150) { float2 y = p.xy; float k = .55f*ns(float3(y*.15f, 5)).x+.45f*ns(float3(y*.36f, 21)).y+.35f*ns(float3(y*.9f, 40)).z, j = ramp(.02f, .62f, k), f = exp(-l/80)*(1-.75f*ramp(28.f, 10.f, length(y-float2(-50, 78)))); a.z += u.dt*(j*640-110)*f*exp(-up/2.2f); a.xy += u.dt*normalize(y)*j*260*f*exp(-up/3); dust += u.dt*(j*75+4)*exp(-up/1.7f)*(.35f+.65f*f*2); } }          // the shock runs over the ground and beats the dust out of it in ragged jets
  float3 air = breeze(p), r = (float3(g)+.5f)/float3(u.n.xyz), e = min(r, 1-r); float rim = max(ramp(.07f, .0f, min(e.x, e.y)), ramp(.91f, 1.f, r.z)); if (u.ground == 0) rim = max(rim, ramp(.07f, .0f, r.z)); a = mix(a, air, .4f*rim); T *= 1-rim*.5f; float k = 1-rim*rim*.35f; q *= k; dust *= k; a = mix(a, air, u.dt*.10f);
  if (g.z == 0 && u.ground > 0) a.z = max(a.z, 0.f); imageStore(vo, g, float4(a, T)); imageStore(dn, g, float4(min(q, 14.f), fu, min(dust, 8.f), 0)); }
//@ ignite 8 4 4 | block U u | tex3 N m | in vec4 B | rw RGBA16F v d | ivec4 o | float z
void main() { CELL; g += o.xyz; if (GET(m, g).x > .5f) return; float4 c = B[o.w*4], b = B[o.w*4+1], w = B[o.w*4+2], s = B[o.w*4+3]; float3 p = P(g), x = (p-c.xyz)/b.xyz; float l = length(x); float3 n = x/max(l, 1e-3f); float4 a = imageLoad(v, g), q = imageLoad(d, g);          // the charge goes off: lumps and fingers, no ball. B: centre; half size, speed; its own velocity; heat, fuel, soot, dust
  float f = 1+.55f*ns(n*2.1f+z).x+.40f*ns(n*5.3f+z*3).y+.25f*ns(p*.35f+z).z, core = ramp(f, f*.62f, l), y = max(l-.6f, 0.f)*1.1f, away = exp(-y*y); q.y = max(q.y, core*s.y*(.85f+.35f*ns(p*.5f+z).w)); a.w = max(a.w, core*s.x); q.x = max(q.x, core*s.z); q.z = max(q.z, core*s.w); a.xyz += n*b.w*away*min(l*1.4f, 1.f)*(1+.9f*ns(n*3.1f+z*7).x)+w.xyz*away; imageStore(v, g, a); imageStore(d, g, q); }
//@ splat 8 4 4 | block U u | tex3 N | in vec4 E | rw RGBA16F v d | ivec4 o
void main() { CELL; g += o.xyz; float4 A = E[o.w*4], B = E[o.w*4+1], w = E[o.w*4+2], c = E[o.w*4+3]; float3 p = P(g), s = B.xyz-A.xyz; float h = clamp(dot(p-A.xyz, s)/max(dot(s, s), 1e-6f), 0.f, 1.f), r = length(p-A.xyz-s*h)/A.w; if (r >= 1.6f) return; float f = ramp(1.6f, .5f, r), k = max(0.f, .55f+.75f*ns(float3(p.xy*2.7f, p.z*2.7f+u.t*3.1f)).x); float4 a = imageLoad(v, g), q = imageLoad(d, g);          // a piece in flight. E: start, radius; end, soot a second; velocity, pull; heat, fuel, dust, swirl
  q.x += u.dt*f*B.w*k; q.z += u.dt*f*c.z*k; float j = ramp(.25f, .85f, k); a.w = max(a.w, f*c.x*j); q.y = max(q.y, f*c.y*j); a.xyz = mix(a.xyz, w.xyz+length(w.xyz)*c.w*ns(p*1.9f+u.t*5).xyz, clamp(f*w.w*u.dt, 0.f, 1.f)); imageStore(v, g, a); imageStore(d, g, min(q, float4(14, 4, 8, 1))); }
//@ fill 8 4 4 | write R8 m | ivec4 o
void main() { CELL; imageStore(m, g+o.xyz, float4(1)); }
//@ shrink 8 4 4 | tex3 m | write R8 o
void main() { CELL; float s = 0; for (int k = 0; k < 8; k++) s += GET(m, g*2+CORNER(k)).x; imageStore(o, g, float4(s > 4.5f ? 1.f : 0.f)); }
//@ dive 8 4 4 | block U u | tex3 v sw | write R32F o
float3 V(int3 j) { float3 r = GET(v, HOLD(j, u.n.xyz)).xyz; if (j.z < 0 && u.ground > 0) r.z = -r.z; return r; }
void main() { CELL; int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1); imageStore(o, g, float4((V(g+X).x-V(g-X).x+V(g+Y).y-V(g-Y).y+V(g+Z).z-V(g-Z).z)*.5f*u.lo.w-GET(sw, g).x*u.lo.w*u.lo.w)); }
//@ relax 8 4 4 | rw R32F p | tex3 b m | ivec3 n | int odd ground
void main() { CELL; g.x = g.x*2+((g.y+g.z+odd)&1); if (g.x >= n.x || GET(m, g).x > .5f) return; float s = 0, k = 0;          // red and black cells in turn
  for (int q = 0; q < 6; q++) { int3 j = g; j[q/2] += q%2 == 1 ? 1 : -1; if (j.z < 0 && ground > 0) continue; if (OFF(j, n)) { k += 2; continue; } if (GET(m, j).x > .5f) continue; k += 1; s += imageLoad(p, j).x; } imageStore(p, g, float4((s-GET(b, g).x)/max(k, 1.f))); }
//@ down 8 4 4 | tex3 p b m | write R32F bo po | ivec3 n | int ground
void main() { CELL; float r = 0; for (int z = 0; z < 8; z++) { int3 i = g*2+CORNER(z); if (GET(m, i).x > .5f) continue; float s = 0, k = 0; for (int q = 0; q < 6; q++) { int3 j = i; j[q/2] += q%2 == 1 ? 1 : -1; if (j.z < 0 && ground > 0) continue; if (OFF(j, n)) { k += 2; continue; } if (GET(m, j).x > .5f) continue; k += 1; s += GET(p, j).x; }
  r += GET(b, i).x-(s-k*GET(p, i).x); } imageStore(bo, g, float4(r*.5f)); imageStore(po, g, float4(0)); }
//@ up 8 4 4 | tex3 q m | rw R32F p | ivec3 n
void main() { CELL; if (GET(m, g).x > .5f) return; int3 b = g/2, d = (g&1)*2-1; float s = 0; for (int k = 0; k < 8; k++) { int3 o = CORNER(k), j = b+o*d; float w = (o.x > 0 ? .25f : .75f)*(o.y > 0 ? .25f : .75f)*(o.z > 0 ? .25f : .75f); for (int a = 0; a < 3; a++) if (j[a] < 0 || j[a] >= n[a]) { if (a != 2 || j[a] > 0) w = -w; j[a] = clamp(j[a], 0, n[a]-1); } s += w*GET(q, j).x; }
  imageStore(p, g, float4(imageLoad(p, g).x+s)); }          // the open air begins at the outer face of the last cell, on every grid at the same place; anything else makes the pressure run away
//@ project 8 4 4 | block U u | tex3 v p m | write RGBA16F o
float R(int3 j, float c) { if (j.z < 0 && u.ground > 0) return c; return OFF(j, u.n.xyz) ? -c : GET(m, j).x > .5f ? c : GET(p, j).x; }
void main() { CELL; if (GET(m, g).x > .5f) { imageStore(o, g, float4(0)); return; } float c = GET(p, g).x; int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1); float4 w = GET(v, g); w.xyz -= float3(R(g+X, c)-R(g-X, c), R(g+Y, c)-R(g-Y, c), R(g+Z, c)-R(g-Z, c))*.5f/u.lo.w; if (g.z == 0 && u.ground > 0) w.z = max(w.z, 0.f); imageStore(o, g, w); }
//@ carry 8 4 4 | block U u | tex3 c v | write RGBA16F o | int fresh
void main() { CELL; if (fresh > 0) { imageStore(o, g, float4(0)); return; } float3 x = float3(g)+.5f; float h = 2*u.lo.w; float3 w = AT(v, x*2, u.n.xyz).xyz, m = AT(v, (x-w*u.dt*.5f/h)*2, u.n.xyz).xyz; imageStore(o, g, float4(AT(c, x-m*u.dt/h, grid).xyz-m*u.dt, 0)); }          // where every bit of gas came from: fine detail sticks to the smoke and rolls with it
//@ dump 8 4 4 | block U u | tex3 d v | io uint O
void main() { CELL; float4 q = GET(d, g); uint4 b = uint4(clamp(sqrt(max(float4(q.x/12, GET(v, g).w/3, q.z/6, q.y/1.5f), 0.f)), 0.f, 1.f)*255.f+.5f); O[(g.z*u.n.y+g.y)*u.n.x+g.x] = b.x|(b.y<<8)|(b.z<<16)|(b.w<<24); }
//@ dump2 8 4 4 | block U u | tex3 d v A B | io uvec2 OA OB OV
#define GOOD(t, r) { float a = 9, b = 0; for (int k = 0; k < 3; k++) { int3 e = SIDE(k), i = HOLD(g+e, grid), j = HOLD(g-e, grid), s = i-j; float l = length((GET(t, i).xyz-GET(t, j).xyz)/(2*u.lo.w*max(1.f, float(s[k])))+float3(e)); a = min(a, l); b = max(b, l); } r = ramp(.30f, .66f, a)*ramp(3.0f, 1.55f, b); }
void main() { CELL; int i = (g.z*grid.y+g.y)*grid.x+g.x; float s = 0, wa = 0, wb = 0; for (int k = 0; k < 8; k++) { int3 j = HOLD(g*2+CORNER(k)*5-2, u.n.xyz); float4 q = GET(d, j); s += q.x+q.z+GET(v, j).w; } bool on = s > .004f; if (on) { GOOD(A, wa) GOOD(B, wb) }
  float3 a = GET(A, g).xyz, b = GET(B, g).xyz; OA[i] = on ? uint2(packHalf2x16(a.xy), packHalf2x16(float2(a.z, wa))) : uint2(0u); OB[i] = on ? uint2(packHalf2x16(b.xy), packHalf2x16(float2(b.z, wb))) : uint2(0u);
  int3 e = g/2, w = grid/2; if (all(equal(g&1, int3(0))) && all(lessThan(e, w))) { float4 y = AT(v, float3(g*2)+2, u.n.xyz); OV[(e.z*w.y+e.y)*w.x+e.x] = on ? uint2(packHalf2x16(y.xy), packHalf2x16(y.zw)) : uint2(0u); } }
//@ coarse 8 4 4 | block U u | tex3 d v | io vec4 O
void main() { CELL; float4 s = float4(0); for (int k = 0; k < 64; k++) { int3 j = g*4+int3(k&3, (k>>2)&3, (k>>4)&3); float4 q = GET(d, j); float T = GET(v, j).w, h = max(T-.35f, 0.f); s += float4(q.x, q.z, h*h*h*min(q.x*1.5f+q.y*2, 1.f), T); } O[(g.x*grid.y+g.y)*grid.z+g.z] = s/64; }
//@ load 8 4 4 | in uint I | write RGBA8 o
void main() { CELL; uint w = I[(g.z*grid.y+g.y)*grid.x+g.x]; imageStore(o, g, float4(uint4(w&255u, (w>>8)&255u, (w>>16)&255u, w>>24))/255.f); }
//@ load2 8 4 4 | in uvec2 I | write RGBA16F o
void main() { CELL; uint2 w = I[(g.z*grid.y+g.y)*grid.x+g.x]; imageStore(o, g, float4(unpackHalf2x16(w.x), unpackHalf2x16(w.y))); }
//@ knead 8 4 4 | write RGBA8 o
float hash(uint3 v) { v = v*1664525u+1013904223u; v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y; v ^= v>>16u; v.x += v.y*v.z; return float(v.x>>8)/16777216.f; }
float3 h3(int3 p, int m) { uint3 v = uint3((p+m)%m); return float3(hash(v), hash(v+17u), hash(v+41u)); }
float worley(float3 p, int m) { int3 i = int3(floor(p)); float3 f = p-float3(i); float d = 9; for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) { int3 o = int3(x, y, z); float3 q = float3(o)+h3(i+o, m)-f; d = min(d, dot(q, q)); } return 1-min(sqrt(d), 1.f); }
float value(float3 p, int m) { int3 i = int3(floor(p)); float3 f = p-float3(i); f = f*f*(3-2*f); float r = 0; for (int k = 0; k < 8; k++) { int3 o = CORNER(k); r += (o.x > 0 ? f.x : 1-f.x)*(o.y > 0 ? f.y : 1-f.y)*(o.z > 0 ? f.z : 1-f.z)*h3(i+o+97, m).x; } return r; }
void main() { CELL; float3 p = (float3(g)+.5f)/128; float a = worley(p*4, 4), b = worley(p*8, 8), c = worley(p*16, 16), d = worley(p*32, 32); imageStore(o, g, float4(a*.60f+b*.28f+c*.12f, b*.55f+c*.30f+d*.15f, value(p*5, 5)*.48f+value(p*10, 10)*.27f+value(p*20, 20)*.15f+value(p*40, 40)*.10f, c*.6f+d*.4f)); }
//@ thin 8 4 4 | tex3 F | write RG16F o
void main() { CELL; float2 s = float2(0); for (int k = 0; k < 8; k++) { float4 q = GET(F, g*2+CORNER(k)); s += float2(q.x*q.x*12, q.z*q.z*6); } imageStore(o, g, float4(s/8, 0, 0)); }
//@ thin2 8 4 4 | tex3 X | write RG16F o
void main() { CELL; float2 s = float2(0); for (int k = 0; k < 8; k++) s += GET(X, g*2+CORNER(k)).xy; imageStore(o, g, float4(s/8, 0, 0)); }
//@ sunlight 8 4 4 | block Q q | tex3 X | write R16F o
void main() { CELL; float h = 2*q.lo.w, t = 0, s = h*.8f, d = 0; float3 p = float3(g)+.5f, n = float3(grid); for (int i = 0; i < 56; i++) { float3 x = p+q.sun.xyz*(t+s*.5f)/h; if (any(lessThan(x, float3(0))) || any(greaterThan(x, n))) break; float2 r = AT(X, x, n).xy; d += (r.x*q.k.x+r.y*q.k.y*.6f)*s*q.e0.w; t += s; s *= 1.07f; if (d > 60) break; } imageStore(o, g, float4(d)); }
//@ skylight 8 4 4 | block Q q | tex3 X | write RGBA16F o
void main() { CELL; float h = 4*q.lo.w; float3 p = float3(g)+.5f, n = float3(grid), L = float3(0); for (int k = 0; k < 14; k++) { float z = 1-(k+.5f)*2/14, a = k*2.39996f, r = sqrt(1-z*z); float3 v = float3(r*cos(a), r*sin(a), z); float t = 0, s = h*.7f, d = 0;
  for (int i = 0; i < 16; i++) { float3 x = p+v*(t+s*.5f)/h; if (any(lessThan(x, float3(0))) || any(greaterThan(x, n))) break; float2 e = AT(X, x, n).xy; d += (e.x*q.k.x+e.y*q.k.y*.32f)*s*min(1.f, q.e0.w*2.f); t += s; s *= 1.25f; } L += mix(q.gnd.xyz, q.sky.xyz, ramp(-.35f, .25f, z))*(.65f*exp(-d)+.35f*exp(-d*.3f)); } imageStore(o, g, float4(L/14, 0)); }
//@ lamplight 8 4 4 | block Q q | tex3 X | in float B | write RGBA16F o
void main() { CELL; float h = 4*q.lo.w, F = 0; float3 p = float3(g)+.5f, n = float3(grid), w = p*h+q.lo.xyz, D = float3(0);          // five numbers a lamp: x y z size power
  for (int k = 0; k < q.n.w; k++) { float size = B[k*5+3]; float3 v = float3(B[k*5], B[k*5+1], B[k*5+2])-w; float r = max(length(v), .1f), s = max(r-size, 0.f)/16, d = 0; v /= r; if (s > 0) for (int i = 0; i < 16; i++) { float3 x = p+v*(i+.5f)*s/h; if (any(lessThan(x, float3(0))) || any(greaterThan(x, n))) continue; float2 e = AT(X, x, n).xy; d += (e.x*q.k.x*.10f+e.y*q.k.y*.45f)*s; } float I = B[k*5+4]/(158*(r*r+size*size))*(.6f*exp(-d)+.4f*exp(-d*.18f)); F += I; D -= v*I; }
  imageStore(o, g, float4(D, F)); }
//@ ember 8 4 4 | block Q q | tex3 F | write RGBA16F o
void main() { CELL; float3 e = float3(0); for (int k = 0; k < 64; k++) { float4 c = GET(F, g*4+int3(k&3, (k>>2)&3, (k>>4)&3)); float T = c.y*c.y*3; e += min(heat(T), float3(40.f))*(c.x*c.x*12*q.k.x*.75f+ramp(.5f, 1.3f, T)*.35f); } imageStore(o, g, float4(e/64*q.k.z, 0)); }
//@ spread 8 4 4 | block Q q | tex3 a X E | write RGBA16F o
float D(int3 j) { float2 r = GET(X, HOLD(j, grid)).xy; return 1/(3*max((r.x*q.k.x+r.y*q.k.y)*.7f, .05f)); }
void main() { CELL; float H = 4*q.lo.w, d = D(g), w = 0; float3 s = float3(0); for (int k = 0; k < 6; k++) { int3 j = g; j[k/2] += k%2 == 1 ? 1 : -1; if (j.z < 0) continue; float e = D(j), f = 2*d*e/(d+e)/(H*H); w += f; if (OFF(j, grid)) continue; s += f*GET(a, j).xyz; } float2 r = GET(X, g).xy; imageStore(o, g, float4((s+12.566f*GET(E, g).xyz)/(w+r.x*q.k.x*.72f+r.y*q.k.y*.22f+.002f), 0)); }          // light wanders through thick smoke like warmth
//@ blocks 8 4 4 | tex3 F | write R8 o | ivec3 n
void main() { CELL; float m = 0; for (int k = 0; k < 512; k++) { int3 j = g*8+int3(k&7, (k>>3)&7, k>>6); if (all(lessThan(j, n))) { float4 q = GET(F, j); m = max(m, max(q.x, max(q.z, q.y-.25f))); } } imageStore(o, g, float4(m > .03f ? 1.f : 0.f)); }
//@ grow 8 4 4 | tex3 a | write R8 o
void main() { CELL; float m = 0; for (int k = 0; k < 27; k++) { int3 j = g+int3(k%3, k/3%3, k/9)-1; if (!OFF(j, grid)) m = max(m, GET(a, j).x); } imageStore(o, g, float4(m)); }
//@ march 8 8 1 | block Q q | tex3 F A B V L1 L2 L3 L4 D M | in float Z | io vec4 O | io float OZ | ivec4 tile | ivec3 nb
float hash(uint3 v) { v = v*1664525u+1013904223u; v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y; v ^= v>>16u; v.x += v.y*v.z; return float(v.x>>8)/16777216.f; }
float hg(float c, float g) { return (1-g*g)/(12.566f*pow(1+g*g-2*g*c, 1.5f)); }
#define FOLD(x) textureLod(D, x, 0.f)
#define THIN(t, x) textureLod(t, x, 0.f)
void main() { CELL; int2 px = g.xy+tile.xy; int W = tile.z, H = tile.w, i = px.y*W+px.x, NS = int(q.k2.w); float h = q.lo.w, zs = 0, zw = 0; float3 n = float3(q.n.xyz); float4 sum[3]; for (int w = 0; w < 3; w++) sum[w] = float4(0);          // three answers in one go: all smoke, smoke in front of the standing things, smoke in front of the flying pieces
  for (int s = 0; s < NS; s++) { uint2 gu = uint2(px); float r1 = hash(uint3(gu, uint(s*4)+uint(q.k2.z))), r2 = hash(uint3(gu, uint(s*4+1))), r3 = hash(uint3(gu, uint(s*4+2))), a = (s+hash(uint3(gu, uint(s*4+3))))/NS; float2 at = float2((px.x+r1)/W*2-1, 1-(px.y+r2)/H*2);
    float3 E = mix(q.e0.xyz, q.e1.xyz, a), f = normalize(mix(q.f0.xyz, q.f1.xyz, a)), rt = normalize(mix(q.r0.xyz, q.r1.xyz, a)), up = normalize(mix(q.u0.xyz, q.u1.xyz, a)); float tn = mix(q.r0.w, q.r1.w, a); float3 d = normalize(f+rt*at.x*tn+up*at.y*tn*q.k2.y);
    float3 o = (E-q.lo.xyz)/h, iv = 1/float3(abs(d.x) < 1e-6f ? 1e-6f : d.x, abs(d.y) < 1e-6f ? 1e-6f : d.y, abs(d.z) < 1e-6f ? 1e-6f : d.z), ta = -o*iv, tb = (n-o)*iv, t0 = min(ta, tb), t1 = max(ta, tb); float t = max(max(t0.x, max(t0.y, t0.z)), 0.f), e = min(t1.x, min(t1.y, t1.z)), kz = 1/(max(dot(d, f), .05f)*h); if (e <= t) continue;          // t in cells
    float stop[2]; stop[0] = Z[i*2+1] > 0 ? Z[i*2+1]*kz : 1e9f; stop[1] = Z[i*2] > 0 ? Z[i*2]*kz : 1e9f; bool got[2]; got[0] = false; got[1] = false; float4 R3[3]; float RZ[3], RW[3]; for (int w = 0; w < 3; w++) { R3[w] = float4(0); RZ[w] = 0; RW[w] = 0; }
    float T = 1, c = dot(d, q.sun.xyz), dt = (a-.5f)*q.k.w, pz = 0, pw = 0, st = .62f, p1 = hg(c, .62f), p2 = hg(c, .31f), p3 = hg(c, .15f); float3 L = float3(0); t += r3*st;
    for (int it = 0; it < 2600 && t < e && T > .004f; it++) { for (int w = 0; w < 2; w++) if (!got[w] && t >= stop[w]) { got[w] = true; R3[w+1] = float4(L, T); RZ[w+1] = pz; RW[w+1] = pw; }
      float3 x = o+d*t; if (q.e1.w > 0) { float3 p0 = x*h; x.xy += (float2(FOLD(p0/520.f+.13f).z, FOLD(p0.yzx/520.f+.57f).z)-.5f)*2*q.e1.w*ramp(4.f, 70.f, p0.z)/h; }
      int3 b = int3(x/8); if (GET(M, HOLD(b, nb)).x < .5f) { if (q.e1.w > 0) { t += 2.5f; continue; } float3 nx = (float3(d.x > 0 ? b.x+1 : b.x, d.y > 0 ? b.y+1 : b.y, d.z > 0 ? b.z+1 : b.z)*8-x)*iv; t += max(min(nx.x, min(nx.y, nx.z)), 0.f)+.02f+st*r3; continue; }          // empty blocks are jumped over
      float3 v = THIN(V, x/n).xyz, y = x-v*dt/h, z3 = y/n; float4 k = THIN(F, z3); t += st; if (k.x+k.z < .012f && k.y < .3f) continue;
      float3 w0 = y*h; float4 oa = THIN(A, z3), ob = THIN(B, z3); float3 ca = w0+oa.xyz, cb = w0+ob.xyz+37; float wa = q.k2.x*oa.w, wb = (1-q.k2.x)*ob.w, rest = max(1-wa-wb, 0.f), lift = 1/sqrt(wa*wa+wb*wb+rest*rest*.6f); float4 na = FOLD(ca/15.f), nc = FOLD(cb/15.f), ma = FOLD(ca.yzx/4.7f), mb = FOLD(cb.yzx/4.7f), nr = FOLD((w0+11)/15.f), mr = FOLD((w0.yzx+5)/4.7f);
      float bil = .5f+(wa*(na.x*.62f+ma.y*.38f-.5f)+wb*(nc.x*.62f+mb.y*.38f-.5f)+rest*.5f*(nr.x*.62f+mr.y*.38f-.5f))*lift, wis = .5f+(wa*(na.z*.6f+ma.z*.4f-.5f)+wb*(nc.z*.6f+mb.z*.4f-.5f)+rest*.5f*(nr.z*.6f+mr.z*.4f-.5f))*lift; bil = clamp((bil-.22f)*1.7f, 0.f, 1.f); wis = clamp((wis-.25f)*2.f, 0.f, 1.f);
      float vs = max(k.x-.26f*(1-bil), 0.f)*1.12f, vd = max(k.z-.24f*(1-wis), 0.f)*1.15f, so = vs*vs*12, du = vd*vd*6, Th = k.y*k.y*3*(1+.62f*(.46f-.35f*bil-.65f*wis)), fl = ramp(.55f, 1.4f, Th)*.45f;
      float ss = so*q.k.x, sd = du*q.k.y, sg = ss+sd+fl; if (sg < 1e-4f) continue; float od = THIN(L1, z3).x; float3 am = THIN(L2, z3).xyz, gl = THIN(L3, z3).xyz; float crease = .45f+.55f*bil;
      float3 li = q.sune.xyz*(exp(-od)*p1+.45f*exp(-od*.42f)*p2+.20f*exp(-od*.16f)*p3)+am*crease+gl*.0796f; if (q.n.w > 0) { float4 lm = THIN(L4, z3); float l = length(lm.xyz)+1e-6f; li += (lm.w-l+l*12.566f*(.75f*hg(-dot(d, lm.xyz)/l, .58f)+.25f/12.566f))*float3(1.f, .42f, .12f); }
      float3 sc = ss*float3(.36f, .315f, .275f)+sd*float3(.80f, .61f, .40f)*(.8f+.2f*wis), j = (sc*li+(ss*.72f+fl)*heat(Th)*q.k.z)/sg; float z = exp(-sg*st*h), w = T*(1-z); L += w*j; pz += w*t; pw += w; T *= z; }
    if (T <= .004f) T = 0; R3[0] = float4(L, T); RZ[0] = pz; RW[0] = pw; zs += pz*h; zw += pw; for (int w = 0; w < 3; w++) { if (w > 0 && !got[max(w-1, 0)]) { R3[w] = R3[0]; RZ[w] = pz; RW[w] = pw; } if (RW[w] > 0) { float th = exp(-q.haze.w*RZ[w]/RW[w]*h); sum[w] += float4(R3[w].xyz*th+q.haze.xyz*(1-th)*(1-R3[w].w), 1-R3[w].w); } } }
  for (int w = 0; w < 3; w++) O[i+w*W*H] = sum[w]/NS; OZ[i] = zw > 0 ? zs/zw : 0.f; }
