// Steam and smoke over the flight deck: incompressible flow with buoyancy, wind shear, swirl restoration and solid plates. Fed by fluid_card.py
//@ types
struct U { float4 lo; int4 n; float dt, wind, t, eps; int ne, nb; float cool, fade; };          // lo.w = cell size; ne, nb: number of leaks and plates
//@ shared
#define P(g) (u.lo.xyz+(float3(g)+.5f)*u.lo.w)
#define AT(q, x) textureLod(q, (x)/float3(u.n.xyz), 0.f)          // between the cells, x counted in cells
#define GET(q, i) texelFetch(q, i, 0)
float ramp(float a, float b, float x) { float t = clamp((x-a)/(b-a), 0.f, 1.f); return t*t*(3-2*t); }          // smoothstep that may also run downwards
uint pc(uint3 v) { v = v*1664525u+1013904223u; v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y; v ^= v>>16u; v.x += v.y*v.z; return v.x; }
float ns(float3 p) { int3 i = int3(floor(p)); float3 f = p-float3(i); f = f*f*(3-2*f); float r = 0; for (int k = 0; k < 8; k++) { int3 o = int3(k&1, (k>>1)&1, (k>>2)&1); r += (o.x > 0 ? f.x : 1-f.x)*(o.y > 0 ? f.y : 1-f.y)*(o.z > 0 ? f.z : 1-f.z)*(float(pc(uint3(i+o+4096))&0xffffu)/32767.5f-1); } return r; }
float3 breeze(float3 p) { float z = max(p.z-u.lo.z, 0.f), q = u.wind*(.42f+.58f*(1-exp(-z/2.2f))); float3 w = float3(p.x+u.wind*u.t, p.y, p.z); return float3(-q, 0, 0)+q*.17f*float3(ns(w*.23f), ns(w*.23f+31), .6f*ns(w*.23f+67)*min(1.f, z))+q*.08f*float3(ns(w*.7f+11), ns(w*.7f+43), ns(w*.7f+97)*min(1.f, z)); }
#ifdef HAS_B
bool solid(float3 p) { for (int k = 0; k < u.nb; k++) { float3 d = p-B[k*3].xyz; float4 r = B[k*3+2]; d = float3(d.x*r.z+d.y*r.w, -d.x*r.w+d.y*r.z, d.z); d = float3(d.x*r.x-d.z*r.y, d.y, d.x*r.y+d.z*r.x); if (all(lessThan(abs(d), B[k*3+1].xyz))) return true; } return false; }          // B: centre, half size, (cos, sin) of pitch and heading
#endif
//@ start 8 4 4 | block U u | write RGBA16F o
void main() { CELL; imageStore(o, g, float4(breeze(P(g)), 0)); }
//@ back 8 4 4 | block U u | tex3 v q | write RGBA16F o | float s
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*s*u.dt*.5f/u.lo.w).xyz; imageStore(o, g, AT(q, x-m*s*u.dt/u.lo.w)); }
//@ back1 8 4 4 | block U u | tex3 v q | write R16F o | float s
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*s*u.dt*.5f/u.lo.w).xyz; imageStore(o, g, AT(q, x-m*s*u.dt/u.lo.w)); }
//@ correct 8 4 4 | block U u | tex3 v q f r | write RGBA16F o
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*u.dt*.5f/u.lo.w).xyz, c = x-m*u.dt/u.lo.w; float4 lo = float4(1e9f), hi = float4(-1e9f); int3 i = int3(floor(c-.5f)); for (int k = 0; k < 8; k++) { float4 w = GET(q, clamp(i+int3(k&1, (k>>1)&1, (k>>2)&1), int3(0), u.n.xyz-1)); lo = min(lo, w); hi = max(hi, w); }
  imageStore(o, g, clamp(GET(f, g)+.5f*(GET(q, g)-GET(r, g)), lo, hi)); }
//@ correct1 8 4 4 | block U u | tex3 v q f r | write R16F o
void main() { CELL; float3 x = float3(g)+.5f, a = GET(v, g).xyz, m = AT(v, x-a*u.dt*.5f/u.lo.w).xyz, c = x-m*u.dt/u.lo.w; float4 lo = float4(1e9f), hi = float4(-1e9f); int3 i = int3(floor(c-.5f)); for (int k = 0; k < 8; k++) { float4 w = GET(q, clamp(i+int3(k&1, (k>>1)&1, (k>>2)&1), int3(0), u.n.xyz-1)); lo = min(lo, w); hi = max(hi, w); }
  imageStore(o, g, clamp(GET(f, g)+.5f*(GET(q, g)-GET(r, g)), lo, hi)); }
//@ force 8 4 4 | block U u | tex3 v d vt | in vec4 E B | write RGBA16F vo | write R16F dn
float3 V(int3 j) { return GET(v, clamp(j, int3(0), u.n.xyz-1)).xyz; }
float3 curl(int3 i) { float3 X = V(i+int3(1, 0, 0))-V(i-int3(1, 0, 0)), Y = V(i+int3(0, 1, 0))-V(i-int3(0, 1, 0)), Z = V(i+int3(0, 0, 1))-V(i-int3(0, 0, 1)); return float3(Y.z-Z.y, Z.x-X.z, X.y-Y.x)/(2*u.lo.w); }
float3 W(int3 j) { float3 r = GET(vt, clamp(j, int3(0), u.n.xyz-1)).xyz; if (j.z < 0) r.z = -r.z; return r; }
void main() { CELL; float3 p = P(g), dx = float3(u.lo.w, 0, 0), dz = float3(0, 0, u.lo.w); int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1);
  float4 w = GET(v, g); float q = GET(d, g).x, T = w.w; float3 a = w.xyz;
  float3 c = curl(g), G = float3(length(curl(g+X))-length(curl(g-X)), length(curl(g+Y))-length(curl(g-Y)), length(curl(g+Z))-length(curl(g-Z))); float L = length(G); if (L > 1e-4f) a += u.dt*u.eps*u.lo.w*cross(G/L, c);
  a.z += u.dt*(min(T, 3.f)*2.2f-q*.05f); float k = exp(-u.dt*clamp((W(g+X).x-W(g-X).x+W(g+Y).y-W(g-Y).y+W(g+Z).z-W(g-Z).z)*.5f/u.lo.w, -4.f, 12.f)); if (solid(p-dx) || solid(p+dx) || solid(p-dz) || solid(p+dz)) k = min(k, 1.f); q *= k; T *= k;          // where the air is not perfectly balanced, thin or thicken instead of making steam
  q *= exp(-u.dt*9*max(T-1.1f, 0.f));                                        // hot exhaust dries the steam it meets
  T *= exp(-u.dt/u.cool); q *= exp(-u.dt*u.fade*(1+1.6f*exp(-q*2.5f)));                                       // thin steam evaporates first
  for (int j = 0; j < u.ne; j++) { float4 A = E[j*4], F = E[j*4+1], v3 = E[j*4+2]; float3 s = F.xyz-A.xyz; float h = clamp(dot(p-A.xyz, s)/max(dot(s, s), 1e-6f), 0.f, 1.f), r = length(p-A.xyz-s*h)/A.w; if (r < 1.6f) { float f = ramp(1.6f, .5f, r); q += u.dt*f*F.w*max(0.f, .55f+.75f*ns(float3(p.xy*2.7f, u.t*3.1f))); T += u.dt*f*E[j*4+3].x; a = mix(a, v3.xyz*(1+.35f*ns(p*1.9f+u.t*5)), clamp(f*v3.w*u.dt, 0.f, 1.f)); } }          // E: start and radius; end and steam a second; velocity and pull; heat
  float3 air = breeze(p), r = float3(g)/float3(u.n.xyz-1); float edge = ramp(.93f, 1.f, r.x), rim = max(ramp(.86f, 1.f, abs(r.y-.5f)*2), ramp(.84f, 1.f, r.z)); if (g.x == 0) rim = 1; a = mix(a, air, max(edge, .4f*rim)); T *= 1-max(edge, rim); q *= 1-max(edge, rim*rim); a = mix(a, air, u.dt*.10f);
  if (solid(p)) { a = float3(0); q = 0; T = 0; } if (g.z == 0) a.z = max(a.z, 0.f); imageStore(vo, g, float4(a, T)); imageStore(dn, g, float4(min(q, 14.f))); }
//@ dive 8 4 4 | block U u | tex3 v | in vec4 B | write R32F o
float3 V(int3 j) { float3 r = GET(v, clamp(j, int3(0), u.n.xyz-1)).xyz; if (j.z < 0) r.z = -r.z; return r; }
void main() { CELL; int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1); imageStore(o, g, float4(solid(P(g)) ? 1e9f : (V(g+X).x-V(g-X).x+V(g+Y).y-V(g-Y).y+V(g+Z).z-V(g-Z).z)*.5f*u.lo.w)); }
//@ jacobi 8 4 4 | block U u | tex3 p d | write R32F o
void main() { CELL; float s = 0; for (int k = 0; k < 6; k++) { int3 j = g; j[k/2] += k%2 == 1 ? 1 : -1; if (j.z < 0) j.z = 0; s += any(lessThan(j, int3(0))) || any(greaterThanEqual(j, u.n.xyz)) ? 0.f : GET(d, j).x > 1e8f ? GET(p, g).x : GET(p, j).x; } float q = GET(d, g).x; imageStore(o, g, float4(q > 1e8f ? 0.f : (s-q)/6)); }
//@ project 8 4 4 | block U u | tex3 v p d | in vec4 B | write RGBA16F o
float Q(int3 g, int3 e) { int3 j = g+e; j.z = max(j.z, 0); return any(lessThan(j, int3(0))) || any(greaterThanEqual(j, u.n.xyz)) ? 0.f : GET(d, j).x > 1e8f ? GET(p, g).x : GET(p, j).x; }
void main() { CELL; int3 X = int3(1, 0, 0), Y = int3(0, 1, 0), Z = int3(0, 0, 1); float4 w = GET(v, g); w.xyz -= float3(Q(g, X)-Q(g, -X), Q(g, Y)-Q(g, -Y), Q(g, Z)-Q(g, -Z))*.5f/u.lo.w; if (g.z == 0) w.z = max(w.z, 0.f); if (solid(P(g))) w.xyz = float3(0); imageStore(o, g, w); }
//@ dump 8 4 4 | block U u | tex3 d | io float O
void main() { CELL; O[(g.x*u.n.y+g.y)*u.n.z+g.z] = clamp(sqrt(GET(d, g).x/12.f), 0.f, 1.f)*255.f+.5f; }
