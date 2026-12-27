// Bow wave as real moving water: up to 18 million particles (MLS-MPM, weakly compressible) stream past the hull in the ship's frame. The hull plunges and rises as seaway.py says. Fed by bow_card.py
// X place and share of air, W speed and density, A B E the three rows of the velocity gradient, G the grid (mass and momentum), H half the width of the ship
//@ types
struct U { float4 lo; int4 n; float dx, inv, dt, r0, c2, V, t, wind, hx, hz, hd; int hnx, hnz; float yb, xi, xo, sa, sb, va, vb, lv, dl; };
//@ shared
#define ROW CELL; int i = g.y*65536+g.x; if (i >= count) return
#define WHOLE(x) int(floor((x)*262144.f+.5f))          // cards add up whole numbers from many places at once; not every card can do that with broken ones
#define F(i) intBitsToFloat(G[i])
#define DEAD float4(-1e6f)
#define CELLS float3 q = (x-u.lo.xyz)*u.inv; int3 o = int3(q-.5f); float3 f = q-float3(o), w[3]; w[0] = .5f*(1.5f-f)*(1.5f-f); w[1] = .75f-(f-1)*(f-1); w[2] = .5f*(f-.5f)*(f-.5f)
#ifdef HAS_H
float hb(float x, float z) { float a = clamp((x-u.hx)/u.hd, 0.f, u.hnx-1.001f), b = clamp((z-u.sa-u.sb*(x-150)-u.hz)/u.hd, 0.f, u.hnz-1.001f); int i = int(a), j = int(b), k = i*u.hnz+j; float f = a-i, g = b-j; return mix(mix(H[k], H[k+1], g), mix(H[k+u.hnz], H[k+u.hnz+1], g), f); }
float4 hull(float3 p) { float e = u.hd, h = hb(p.x, p.z); float3 n = float3(-(hb(p.x+e, p.z)-hb(p.x-e, p.z))/(2*e), 1, -(hb(p.x, p.z+e)-hb(p.x, p.z-e))/(2*e)); float l = length(n); return float4(n/l, (p.y-h)/l); }
float3 deckv(float x) { return float3(0, 0, u.va+u.vb*(x-150)); }
#endif
float ramp(float a, float b, float x) { float t = clamp((x-a)/(b-a), 0.f, 1.f); return t*t*(3-2*t); }          // smoothstep that may also run downwards
float hs(int3 p) { uint h = uint(p.x)*374761393u+uint(p.y)*668265263u+uint(p.z)*2147483647u; h = (h^(h>>13u))*1274126177u; return float((h^(h>>16u))&0xffffu)/32767.5f-1; }
float ns(float3 p) { int3 i = int3(floor(p)); float3 f = p-float3(i); f = f*f*(3-2*f); float r = 0; for (int k = 0; k < 8; k++) { int3 o = int3(k&1, (k>>1)&1, (k>>2)&1); r += (o.x > 0 ? f.x : 1-f.x)*(o.y > 0 ? f.y : 1-f.y)*(o.z > 0 ? f.z : 1-f.z)*hs(i+o); } return r; }
//@ pour 256 1 1 | in vec4 P | in int slot | io vec4 X W A B E | int count
void main() { ROW; int k = slot[i]; X[k] = P[i]; W[k] = float4(-15, 0, 0, 8); A[k] = float4(0); B[k] = float4(0); E[k] = float4(0); }
//@ empty 8 8 4 | block U u | io int G
void main() { CELL; int i = 4*((g.z*u.n.y+g.y)*u.n.z+g.x); G[i] = 0; G[i+1] = 0; G[i+2] = 0; G[i+3] = 0; }
//@ give 256 1 1 | block U u | in vec4 X W A B E | io int G | int count
void main() { ROW; float3 x = X[i].xyz; if (x.x < -1e5f) return; float3 v = W[i].xyz, a = A[i].xyz, b = B[i].xyz, c = E[i].xyz; float r = max(W[i].w/u.r0*(1-clamp(2*u.dt*(a.x+b.y+c.z), -.25f, .25f)), .05f), p = min(u.c2*max(0.f, pow(r, 7.f)-1)/7/r, u.c2*1.5f)*u.dt*4*u.inv*u.inv; a.x += p; b.y += p; c.z += p; CELLS;
  for (int l = 0; l < 3; l++) for (int m = 0; m < 3; m++) for (int k = 0; k < 3; k++) { float s = w[l].x*w[m].y*w[k].z; float3 d = (float3(l, m, k)-f)*u.dx, mv = s*(v+float3(dot(a, d), dot(b, d), dot(c, d))); int j = 4*(((o.x+l)*u.n.y+o.y+m)*u.n.z+o.z+k);
    atomicAdd(G[j], WHOLE(s)); atomicAdd(G[j+1], WHOLE(mv.x)); atomicAdd(G[j+2], WHOLE(mv.y)); atomicAdd(G[j+3], WHOLE(mv.z)); } }
//@ grid 8 8 4 | block U u | in float H | io int G
void main() { CELL; int i = 4*((g.z*u.n.y+g.y)*u.n.z+g.x); if (G[i] <= 0) { for (int k = 0; k < 4; k++) G[i+k] = 0; return; }          // the bits of a small negative number would be read as "not a number" later
  float4 q = float4(G[i], G[i+1], G[i+2], G[i+3])/262144.f; float3 p = u.lo.xyz+float3(g.z, g.y, g.x)*u.dx, v = q.yzw/q.x; v.z -= 9.81f*u.dt;
  float4 h = hull(p); if (h.w < .35f*u.dx) { float s = dot(v-deckv(p.x), h.xyz); if (s < 0) v -= s*h.xyz; }
  if (p.y <= u.dx*.5f) v.y = max(v.y, 0.f); if (g.x <= 2) v.z = max(v.z, 0.f);
  float s = smoothstep(u.yb-7, u.yb-1, p.y);          // open side: as much water leaves there as the hull pushes away, or the box would choke
  if (s > 0) { float e = 2, b = max(hb(p.x-e, u.lv), 0.f)-max(hb(p.x+e, u.lv), 0.f), w = max(hb(p.x, u.lv+.5f), 0.f)-max(hb(p.x, u.lv-.5f), 0.f), o = clamp(u.V*b/(2*e)+w*(u.dl-u.va-u.vb*(p.x-150)), 0.f, 14.f); v = mix(v, float3(-u.V, max(o, v.y*.5f), v.z*(p.z < u.lv ? .97f : 1.f)), s*.10f); }
  if (g.y >= u.n.y-3) v.y = max(v.y, 0.f); if (p.x > u.xi) { v.x = -u.V; v.y = 0; if (p.z < u.lv+.5f) v.z = 0; }
  G[i] = floatBitsToInt(q.x); G[i+1] = floatBitsToInt(v.x); G[i+2] = floatBitsToInt(v.y); G[i+3] = floatBitsToInt(v.z); }
//@ take 256 1 1 | block U u | io vec4 X W A B E | in int G | in float H | int count
void main() { ROW; float3 x = X[i].xyz; if (x.x < -1e5f) return; float air = X[i].w, r = 0; CELLS; float3 v = float3(0), a = v, b = v, c = v;
  for (int l = 0; l < 3; l++) for (int m = 0; m < 3; m++) for (int k = 0; k < 3; k++) { float s = w[l].x*w[m].y*w[k].z; float3 d = (float3(l, m, k)-f)*u.dx; int j = 4*(((o.x+l)*u.n.y+o.y+m)*u.n.z+o.z+k); float3 e = s*float3(F(j+1), F(j+2), F(j+3)); v += e; a += e.x*d; b += e.y*d; c += e.z*d; r += s*F(j); }
  float k4 = 4*u.inv*u.inv, R = r/u.r0; a *= k4; b *= k4; c *= k4; float sh = length(float3(c.y-b.z, a.z-c.x, b.x-a.y));
  if (R < .45f) { v += u.dt*.35f*(float3(-u.V-u.wind, 0, 0)-v)*(1-R*2.2f); air = min(1.f, air+u.dt*5); }          // torn off: dragged by the wind, white
  else if (R < 1.02f && sh > 3.5f) air = min(1.f, air+u.dt*.55f*(sh-3.5f)*(1.3f-R));          // a breaking surface swallows air
  if (R > .85f) air *= exp(-u.dt/5.f);
  float k = clamp(air*1.6f, 0.f, 1.f)*ramp(1.05f, .6f, R); if (k > .02f) { float3 p = float3(x.x+u.V*u.t*.75f, x.y, x.z); v += u.dt*k*(32*float3(ns(p*1.3f), ns(p*1.3f+37), ns(p*1.3f+71))+24*float3(ns(p*3.7f+5), ns(p*3.7f+53), ns(p*3.7f+91))); }          // turbulence tears the sheet into threads
  x += u.dt*v; float4 h = hull(x); if (h.w < 0) { x -= h.w*h.xyz; float s = dot(v-deckv(x.x), h.xyz); if (s < 0) v -= s*h.xyz; } x.y = max(x.y, .02f); x.z = max(x.z, u.lo.z+2.05f*u.dx);
  if (x.x < u.xo || x.y > u.lo.y+(u.n.y-3)*u.dx || x.z > u.lo.z+(u.n.z-3)*u.dx || !(abs(x.x) < 1e4f)) { X[i] = DEAD; return; }
  X[i] = float4(x, air); W[i] = float4(v, r); A[i] = float4(a, 0); B[i] = float4(b, 0); E[i] = float4(c, 0); }
//@ top 8 8 1 | block U u | in int G | io float S | io int Q
void main() { CELL; int c = g.x*u.n.y+g.y, o = c*u.n.z, k = 2; while (k < u.n.z-2 && F(4*(o+k)) > 4) k++; float a = F(4*(o+k-1)), b = F(4*(o+k)); int v = 4*(o+max(2, k-1));          // surface of the solid water in every column, and how fast it moves
  S[4*c] = k == 2 ? -99.f : u.lo.z+u.dx*(k-1+(a > b ? clamp((a-4)/(a-b), 0.f, 1.f) : 0.f)); S[4*c+1] = 0; S[4*c+2] = F(v+1); S[4*c+3] = F(v+3); Q[2*c] = 0; Q[2*c+1] = 0; }
//@ look 256 1 1 | block U u | in vec4 X W A B E | in float S | io int Q O | int count most
void main() { ROW; float4 p = X[i], w = W[i]; if (p.x < -1e5f) return; int c = int((p.x-u.lo.x)/u.dx+.5f)*u.n.y+int((p.y-u.lo.y)/u.dx+.5f); float h = S[4*c]; if (p.z > h-.8f) { atomicAdd(Q[2*c], int(p.w*4096+.5f)); atomicAdd(Q[2*c+1], 1); }          // air near the surface; white water and drops above it go on the list O
  if (p.w > .12f && p.z > h-.30f) { int n = atomicAdd(O[0], 1); if (n < most) { float L[17]; L[0] = p.x; L[1] = p.y; L[2] = p.z; L[3] = w.x; L[4] = w.y; L[5] = w.z; L[6] = p.w; L[7] = w.w/8; for (int k = 0; k < 3; k++) { L[8+k] = A[i][k]; L[11+k] = B[i][k]; L[14+k] = E[i][k]; } n = n*18+1; O[n] = i; for (int k = 0; k < 17; k++) O[n+1+k] = floatBitsToInt(L[k]); } } }
//@ dead 256 1 1 | in vec4 X | io int D | int count most
void main() { ROW; if (X[i].x < -1e5f) { int n = atomicAdd(D[0], 1); if (n < most) D[n+1] = i; } }          // places that new water may use
