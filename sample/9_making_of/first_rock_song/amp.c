/* amp <model.txt> <in.f32> <out.f32> [input gain]   plays a dry guitar (48 kHz mono float) through a captured amp (NAM WaveNet). model.txt is written by amp.py */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <Accelerate/Accelerate.h>
#define B 4096
typedef struct { int ch, k, dil; float *w, *b, *mix, *w1, *b1, *buf; } Layer;
typedef struct { int in, ch, head, n, hb; float *re, *hw, *hbias; Layer l[32]; } Arr;
static float *W; static long P;
static float *take(long n) { float *p = W+P; P += n; return p; }
int main(int c, char **v) {
    FILE *f = fopen(v[1], "r"); int na; long nw; if (!f || fscanf(f, "%d %ld", &na, &nw) != 2) return 2; Arr A[4]; W = malloc(nw*4);
    int dl[4][32]; for (int a = 0; a < na; a++) { if (fscanf(f, "%d %d %d %d %d %d", &A[a].in, &A[a].ch, &A[a].head, &A[a].l[0].k, &A[a].hb, &A[a].n) != 6) return 2; for (int i = 0; i < A[a].n; i++) if (fscanf(f, "%d", &dl[a][i]) != 1) return 2; }
    for (long i = 0; i < nw; i++) if (fscanf(f, "%f", W+i) != 1) return 2; fclose(f);
    for (int a = 0; a < na; a++) { int ch = A[a].ch, k = A[a].l[0].k; A[a].re = take(A[a].in*ch); for (int i = 0; i < A[a].n; i++) { Layer *l = &A[a].l[i]; l->ch = ch; l->k = k; l->dil = dl[a][i]; l->w = take((long)ch*ch*k); l->b = take(ch); l->mix = take(ch); l->w1 = take(ch*ch); l->b1 = take(ch); { float *n = malloc((size_t)ch*ch*k*4), *m = malloc((size_t)ch*ch*4); for (int o = 0; o < ch; o++) for (int j = 0; j < ch; j++) { m[j*ch+o] = l->w1[o*ch+j]; for (int q = 0; q < k; q++) n[(q*ch+j)*ch+o] = l->w[((long)o*ch+j)*k+q]; } l->w = n; l->w1 = m; } l->buf = calloc((size_t)(B+(k-1)*l->dil)*ch, 4); } A[a].hw = take(A[a].ch*A[a].head); A[a].hbias = A[a].hb ? take(A[a].head) : 0; }
    float scale = *take(1); if (P != nw) { fprintf(stderr, "weights %ld used %ld\n", nw, P); return 3; }
    float g = c > 4 ? atof(v[4]) : 1; FILE *in = fopen(v[2], "rb"), *out = fopen(v[3], "wb"); if (!in || !out) return 4; static float x[B], y[B]; float *cur = malloc(B*64*4), *nxt = malloc(B*64*4), *head = malloc(B*64*4), *h2 = malloc(B*64*4), *z = malloc(B*64*4); size_t n;
    while ((n = fread(x, 4, B, in)) > 0) {
        for (size_t t = 0; t < n; t++) x[t] *= g; memset(head, 0, n*A[0].ch*4);
        for (int a = 0; a < na; a++) { Arr *q = &A[a]; int ch = q->ch; const float *src = a ? cur : x;
            for (size_t t = 0; t < n; t++) for (int o = 0; o < ch; o++) { float s = 0; for (int i = 0; i < q->in; i++) s += q->re[o*q->in+i]*src[t*q->in+i]; nxt[t*ch+o] = s; }
            float *tmp = cur; cur = nxt; nxt = tmp;
            for (int i = 0; i < q->n; i++) { Layer *l = &q->l[i]; int pad = (l->k-1)*l->dil; memcpy(l->buf+pad*ch, cur, n*ch*4);
                for (size_t t = 0; t < n; t++) { float s[32]; for (int o = 0; o < ch; o++) s[o] = l->b[o]+l->mix[o]*x[t];
                    for (int k = 0; k < l->k; k++) { const float *p = l->buf+(t+(size_t)k*l->dil)*ch, *w = l->w+(long)k*ch*ch; for (int j = 0; j < ch; j++) { float q0 = p[j]; for (int o = 0; o < ch; o++) s[o] += w[j*ch+o]*q0; } }
                    memcpy(z+t*ch, s, ch*4); }
                int m = (int)(n*ch); vvtanhf(z, z, &m); for (int t = 0; t < m; t++) head[t] += z[t];
                for (size_t t = 0; t < n; t++) { float s[32]; const float *zz = z+t*ch; for (int o = 0; o < ch; o++) s[o] = l->b1[o]; for (int j = 0; j < ch; j++) { float q0 = zz[j]; for (int o = 0; o < ch; o++) s[o] += l->w1[j*ch+o]*q0; } for (int o = 0; o < ch; o++) cur[t*ch+o] += s[o]; }
                memmove(l->buf, l->buf+n*ch, (size_t)pad*ch*4); }
            for (size_t t = 0; t < n; t++) for (int o = 0; o < q->head; o++) { float s = q->hb ? q->hbias[o] : 0; for (int j = 0; j < ch; j++) s += q->hw[o*ch+j]*head[t*ch+j]; h2[t*q->head+o] = s; }
            tmp = head; head = h2; h2 = tmp; }
        for (size_t t = 0; t < n; t++) y[t] = head[t]*scale; fwrite(y, 4, n, out); }
    fclose(out); return 0; }
