/* Rays through the whole machine, for pack.py: which faces lie against another part, which pieces nobody can see from outside, how far a thinned solid is from the drawn one.
   gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC. Millimetres. One tree for each solid, one tree over all places. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#ifdef _OPENMP
#include <omp.h>
#endif
typedef struct { float lo[3], hi[3]; int a, n; } Node;            /* n > 0: leaf with n items from a; n = 0: children a and a + 1 */
typedef struct { Node *nd; int *it; int nn; } Tree;
static void grow(Tree *t, int me, float (*bx)[6], float (*ce)[3], int a, int b) {
  Node *q = &t->nd[me]; float cl[3] = {1e30f, 1e30f, 1e30f}, ch[3] = {-1e30f, -1e30f, -1e30f}; for (int j = 0; j < 3; j++) q->lo[j] = 1e30f, q->hi[j] = -1e30f;
  for (int i = a; i < b; i++) { float *x = bx[t->it[i]], *c = ce[t->it[i]]; for (int j = 0; j < 3; j++) { if (x[j] < q->lo[j]) q->lo[j] = x[j]; if (x[j + 3] > q->hi[j]) q->hi[j] = x[j + 3]; if (c[j] < cl[j]) cl[j] = c[j]; if (c[j] > ch[j]) ch[j] = c[j]; } }
  int n = b - a, ax = 0; for (int j = 1; j < 3; j++) if (ch[j] - cl[j] > ch[ax] - cl[ax]) ax = j; float w = ch[ax] - cl[ax]; if (n <= 4 || w <= 0) { q->a = a; q->n = n; if (n > 4 && w <= 0) q->n = n; return; }
  enum { B = 12 }; int cn[B] = {0}; float bl[B][3], bh[B][3]; for (int k = 0; k < B; k++) for (int j = 0; j < 3; j++) bl[k][j] = 1e30f, bh[k][j] = -1e30f; float s = B * .9999f / w;
  for (int i = a; i < b; i++) { int k = (int)((ce[t->it[i]][ax] - cl[ax]) * s); float *x = bx[t->it[i]]; cn[k]++; for (int j = 0; j < 3; j++) { if (x[j] < bl[k][j]) bl[k][j] = x[j]; if (x[j + 3] > bh[k][j]) bh[k][j] = x[j + 3]; } }
  float ra[B]; int rn[B]; { float l[3] = {1e30f, 1e30f, 1e30f}, h[3] = {-1e30f, -1e30f, -1e30f}; int c = 0; for (int k = B - 1; k > 0; k--) { c += cn[k]; for (int j = 0; j < 3; j++) { if (bl[k][j] < l[j]) l[j] = bl[k][j]; if (bh[k][j] > h[j]) h[j] = bh[k][j]; } float x = h[0] - l[0], y = h[1] - l[1], z = h[2] - l[2]; ra[k] = c ? x * y + y * z + z * x : 0; rn[k] = c; } }
  float best = 1e38f, l[3] = {1e30f, 1e30f, 1e30f}, h[3] = {-1e30f, -1e30f, -1e30f}; int cut = -1, c = 0; for (int k = 0; k < B - 1; k++) { c += cn[k]; for (int j = 0; j < 3; j++) { if (bl[k][j] < l[j]) l[j] = bl[k][j]; if (bh[k][j] > h[j]) h[j] = bh[k][j]; } if (!c || !rn[k + 1]) continue; float x = h[0] - l[0], y = h[1] - l[1], z = h[2] - l[2], v = (x * y + y * z + z * x) * c + ra[k + 1] * rn[k + 1]; if (v < best) best = v, cut = k; }
  int m = a; if (cut >= 0) { for (int i = a; i < b; i++) { int k = (int)((ce[t->it[i]][ax] - cl[ax]) * s); if (k <= cut) { int u = t->it[i]; t->it[i] = t->it[m]; t->it[m++] = u; } } } if (m == a || m == b) m = (a + b) / 2;
  int L = t->nn; t->nn += 2; q->a = L; q->n = 0; grow(t, L, bx, ce, a, m); grow(t, L + 1, bx, ce, m, b);
}
static Tree tree(float (*bx)[6], int n) { Tree t; float (*ce)[3] = malloc(sizeof(float) * 3 * (n + 1)); t.nd = malloc(sizeof(Node) * (2 * n + 2)); t.it = malloc(sizeof(int) * (n + 1)); for (int i = 0; i < n; i++) { t.it[i] = i; for (int j = 0; j < 3; j++) ce[i][j] = (bx[i][j] + bx[i][j + 3]) / 2; } t.nn = 1; grow(&t, 0, bx, ce, 0, n); t.nd = realloc(t.nd, sizeof(Node) * t.nn); free(ce); return t; }
typedef struct { int nm, ni; const float *V; const int *F; const int64_t *vo, *fo; Tree *mt, top; const int *mesh; double (*A)[12], (*I)[12]; float (*ib)[6]; } Scene;
static void inv(const double *a, double *o) { double b[3][3] = {{a[0], a[1], a[2]}, {a[4], a[5], a[6]}, {a[8], a[9], a[10]}}, d = b[0][0] * (b[1][1] * b[2][2] - b[1][2] * b[2][1]) - b[0][1] * (b[1][0] * b[2][2] - b[1][2] * b[2][0]) + b[0][2] * (b[1][0] * b[2][1] - b[1][1] * b[2][0]);
  double r[3][3] = {{b[1][1] * b[2][2] - b[1][2] * b[2][1], b[0][2] * b[2][1] - b[0][1] * b[2][2], b[0][1] * b[1][2] - b[0][2] * b[1][1]}, {b[1][2] * b[2][0] - b[1][0] * b[2][2], b[0][0] * b[2][2] - b[0][2] * b[2][0], b[0][2] * b[1][0] - b[0][0] * b[1][2]}, {b[1][0] * b[2][1] - b[1][1] * b[2][0], b[0][1] * b[2][0] - b[0][0] * b[2][1], b[0][0] * b[1][1] - b[0][1] * b[1][0]}};
  for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) o[i * 4 + j] = r[i][j] / d; o[i * 4 + 3] = -(o[i * 4] * a[3] + o[i * 4 + 1] * a[7] + o[i * 4 + 2] * a[11]); } }
static void app(const double *m, const double *p, double w, double *o) { for (int i = 0; i < 3; i++) o[i] = m[i * 4] * p[0] + m[i * 4 + 1] * p[1] + m[i * 4 + 2] * p[2] + m[i * 4 + 3] * w; }
/* solids: V[vo[m]..], F[fo[m]..] (own numbering); places: mesh[i], A[i] three rows of a matrix */
Scene *scene(int nm, const float *V, const int *F, const int64_t *vo, const int64_t *fo, int ni, const int *mesh, const double *A, int threads) {
  Scene *s = calloc(1, sizeof(Scene)); s->nm = nm; s->ni = ni; s->V = V; s->F = F; s->vo = vo; s->fo = fo; s->mesh = mesh; s->mt = calloc(nm, sizeof(Tree)); s->A = malloc(ni * 96L); s->I = malloc(ni * 96L); memcpy(s->A, A, ni * 96L); s->ib = malloc(ni * 24L);
#ifdef _OPENMP
  omp_set_num_threads(threads);
#endif
#pragma omp parallel for schedule(dynamic, 8)
  for (int m = 0; m < nm; m++) { int n = (int)(fo[m + 1] - fo[m]); float (*bx)[6] = malloc(24L * (n + 1)); const float *v = V + 3 * vo[m]; const int *f = F + 3 * fo[m]; for (int t = 0; t < n; t++) for (int j = 0; j < 3; j++) { float a = v[3 * f[3 * t] + j], b = v[3 * f[3 * t + 1] + j], c = v[3 * f[3 * t + 2] + j]; bx[t][j] = fminf(a, fminf(b, c)); bx[t][j + 3] = fmaxf(a, fmaxf(b, c)); } s->mt[m] = tree(bx, n); free(bx); }
  for (int i = 0; i < ni; i++) { inv(s->A[i], s->I[i]); Node *r = s->mt[mesh[i]].nd; double *a = s->A[i]; for (int j = 0; j < 3; j++) { double c = a[j * 4 + 3], e = 0; for (int k = 0; k < 3; k++) { c += a[j * 4 + k] * (r->lo[k] + (double)r->hi[k]) / 2; e += fabs(a[j * 4 + k]) * (r->hi[k] - (double)r->lo[k]) / 2; } s->ib[i][j] = (float)(c - e) - .02f; s->ib[i][j + 3] = (float)(c + e) + .02f; } }
  s->top = tree(s->ib, ni); return s; }
void drop(Scene *s) { for (int m = 0; m < s->nm; m++) free(s->mt[m].nd), free(s->mt[m].it); free(s->mt); free(s->top.nd); free(s->top.it); free(s->A); free(s->I); free(s->ib); free(s); }
static inline int box(const Node *n, const double *o, const double *id, double t1) { double a = 0, b = t1; for (int j = 0; j < 3; j++) { double x = (n->lo[j] - o[j]) * id[j], y = (n->hi[j] - o[j]) * id[j]; if (x > y) { double z = x; x = y; y = z; } if (x > a) a = x; if (y < b) b = y; } return a <= b; }
/* nearest hit with one solid before t1; facing: only faces whose normal looks against the ray by more than that (0: any) */
static double solid(const Scene *s, int m, const double *o, const double *d, double t1, double facing) {
  const Tree *t = &s->mt[m]; const float *V = s->V + 3 * s->vo[m]; const int *F = s->F + 3 * s->fo[m]; double id[3]; for (int j = 0; j < 3; j++) id[j] = 1 / (fabs(d[j]) < 1e-12 ? 1e-12 : d[j]); int st[96], sp = 0; st[sp++] = 0; double best = t1;
  while (sp) { const Node *n = &t->nd[st[--sp]]; if (!box(n, o, id, best)) continue; if (!n->n) { st[sp++] = n->a; st[sp++] = n->a + 1; continue; }
    for (int i = n->a; i < n->a + n->n; i++) { const int *f = F + 3 * t->it[i]; const float *a = V + 3 * f[0], *b = V + 3 * f[1], *c = V + 3 * f[2]; double e[3], g[3], q[3], p[3], r[3]; for (int j = 0; j < 3; j++) e[j] = b[j] - (double)a[j], g[j] = c[j] - (double)a[j], r[j] = o[j] - a[j]; q[0] = d[1] * g[2] - d[2] * g[1]; q[1] = d[2] * g[0] - d[0] * g[2]; q[2] = d[0] * g[1] - d[1] * g[0]; double det = e[0] * q[0] + e[1] * q[1] + e[2] * q[2]; if (fabs(det) < 1e-12) continue;
      double u = (r[0] * q[0] + r[1] * q[1] + r[2] * q[2]) / det; if (u < -1e-6 || u > 1.000001) continue; p[0] = r[1] * e[2] - r[2] * e[1]; p[1] = r[2] * e[0] - r[0] * e[2]; p[2] = r[0] * e[1] - r[1] * e[0]; double v = (d[0] * p[0] + d[1] * p[1] + d[2] * p[2]) / det; if (v < -1e-6 || u + v > 1.000001) continue; double h = (g[0] * p[0] + g[1] * p[1] + g[2] * p[2]) / det; if (h < 0 || h >= best) continue;
      if (facing > 0) { double x = e[1] * g[2] - e[2] * g[1], y = e[2] * g[0] - e[0] * g[2], z = e[0] * g[1] - e[1] * g[0]; if (-(x * d[0] + y * d[1] + z * d[2]) < facing * sqrt(x * x + y * y + z * z)) continue; } best = h; } }
  return best; }
static const uint8_t *NOT = 0; /* solids that do not count as cover */
void leave_out(const uint8_t *m) { NOT = m; }
static double cast(const Scene *s, const double *o, const double *d, double t1, int not_, double facing, int any) {
  double id[3]; for (int j = 0; j < 3; j++) id[j] = 1 / (fabs(d[j]) < 1e-12 ? 1e-12 : d[j]); int st[128], sp = 0; st[sp++] = 0; double best = t1;
  while (sp) { const Node *n = &s->top.nd[st[--sp]]; if (!box(n, o, id, best)) continue; if (!n->n) { st[sp++] = n->a; st[sp++] = n->a + 1; continue; } for (int i = n->a; i < n->a + n->n; i++) { int k = s->top.it[i]; if (k == not_ || (NOT && NOT[s->mesh[k]])) continue; Node q; memcpy(q.lo, s->ib[k], 12); memcpy(q.hi, s->ib[k] + 3, 12); if (!box(&q, o, id, best)) continue; double lo[3], ld[3]; app(s->I[k], o, 1, lo); app(s->I[k], d, 0, ld); double h = solid(s, s->mesh[k], lo, ld, best, facing); if (h < best) { best = h; if (any) return h; } } } return best; }
/* which thinned triangles lie against another part in every sampled place. P, T, to: thinned triangles; po: where the points of a solid begin; err: its error; i0: places of solid m are i0[m]..i0[m+1] */
void covered(const Scene *s, int nm, const float *P, const int *T, const int64_t *po, const int64_t *to, const float *err, const int64_t *i0, const uint8_t *skip, double gap, int samples, uint8_t *out) {
  static const double B[7][3] = {{.3334, .3333, .3333}, {.9, .05, .05}, {.05, .9, .05}, {.05, .05, .9}, {.48, .48, .04}, {.04, .48, .48}, {.48, .04, .48}};
#pragma omp parallel for schedule(dynamic, 4)
  for (int m = 0; m < nm; m++) { int64_t ni = i0[m + 1] - i0[m]; if (skip[m] || !ni) continue; const float *v = P + 3 * po[m]; int S = ni < samples ? (int)ni : samples; double e = err[m] + .3;
    for (int64_t t = to[m]; t < to[m + 1]; t++) { double a[3][3], n[3]; for (int k = 0; k < 3; k++) for (int j = 0; j < 3; j++) a[k][j] = v[3 * T[3 * t + k] + j]; double x[3], y[3]; for (int j = 0; j < 3; j++) x[j] = a[1][j] - a[0][j], y[j] = a[2][j] - a[0][j]; n[0] = x[1] * y[2] - x[2] * y[1]; n[1] = x[2] * y[0] - x[0] * y[2]; n[2] = x[0] * y[1] - x[1] * y[0]; double l = sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (l < 1e-9) { out[t] = 1; continue; } for (int j = 0; j < 3; j++) n[j] /= l; int all = 1;
      for (int q = 0; q < S && all; q++) { int64_t i = i0[m] + (S == 1 ? 0 : q * (ni - 1) / (S - 1)); double d[3]; app(s->A[i], n, 0, d); for (int b = 0; b < 7 && all; b++) { double p[3], w[3]; for (int j = 0; j < 3; j++) p[j] = B[b][0] * a[0][j] + B[b][1] * a[1][j] + B[b][2] * a[2][j] - n[j] * e; app(s->A[i], p, 1, w); if (cast(s, w, d, 2 * e + gap, (int)i, .6, 1) >= 2 * e + gap) all = 0; } } out[t] = (uint8_t)all; } } }
static inline uint32_t rnd(uint32_t *x) { *x ^= *x << 13; *x ^= *x >> 17; *x ^= *x << 5; return *x; }
/* share of rays from the surface of a place that reach the sky, 0..255 (0: nobody outside can see it) */
void seen(const Scene *s, const float *P, const int *T, const int64_t *po, const int64_t *to, const uint8_t *cov, const int *ofm, int rays, const float *err, const uint8_t *ask, uint8_t *out) {
#pragma omp parallel for schedule(dynamic, 64)
  for (int i = 0; i < s->ni; i++) { if (!ask[i]) continue; int m = ofm[i]; int64_t nt = to[m + 1] - to[m]; uint32_t z = 2654435761u * (uint32_t)(i + 1); int free_ = 0, n = 0; for (int r = 0; r < rays; r++) { int64_t t = to[m]; for (int g = 0; g < 6; g++) { t = to[m] + rnd(&z) % nt; if (!cov[t]) break; } if (cov[t]) continue; const float *v = P + 3 * po[m]; double a[3][3], q[3], c[3]; for (int k = 0; k < 3; k++) for (int j = 0; j < 3; j++) a[k][j] = v[3 * T[3 * t + k] + j]; double u = (rnd(&z) & 0xffff) / 65536., w = (rnd(&z) & 0xffff) / 65536.; if (u + w > 1) u = 1 - u, w = 1 - w; double x[3], y[3]; for (int j = 0; j < 3; j++) x[j] = a[1][j] - a[0][j], y[j] = a[2][j] - a[0][j], q[j] = a[0][j] + u * x[j] + w * y[j]; c[0] = x[1] * y[2] - x[2] * y[1]; c[1] = x[2] * y[0] - x[0] * y[2]; c[2] = x[0] * y[1] - x[1] * y[0]; double l = sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]); if (l < 1e-9) continue;
      double d[3], h; do { h = 0; for (int j = 0; j < 3; j++) { d[j] = (rnd(&z) & 0xffff) / 32768. - 1; h += d[j] * d[j]; } } while (h > 1 || h < 1e-4); h = sqrt(h); double dn = 0; for (int j = 0; j < 3; j++) d[j] = d[j] / h + c[j] / l; for (int j = 0; j < 3; j++) dn += d[j] * d[j]; dn = sqrt(dn) + 1e-9; double o[3], wd[3], wo[3]; for (int j = 0; j < 3; j++) d[j] /= dn, o[j] = q[j] + c[j] / l * (1.5 + 1.3 * err[m]); app(s->A[i], o, 1, wo); app(s->A[i], d, 0, wd); n++; if (cast(s, wo, wd, 5e5, -1, 0, 1) >= 5e5) free_++; } out[i] = n ? (uint8_t)(free_ * 255 / n) : 0; } }
/* squared distance of a point from a triangle */
static double gap2(const double *p, const float *A, const float *B, const float *C) { double ab[3], ac[3], ap[3], q[3]; for (int j = 0; j < 3; j++) ab[j] = B[j] - (double)A[j], ac[j] = C[j] - (double)A[j], ap[j] = p[j] - A[j];
#define DOT(a, b) (a[0] * b[0] + a[1] * b[1] + a[2] * b[2])
  double d1 = DOT(ab, ap), d2 = DOT(ac, ap), aa = DOT(ab, ab), bb = DOT(ac, ac), m = DOT(ab, ac), d3 = d1 - aa, d4 = d2 - m, d5 = d1 - m, d6 = d2 - bb, u = 0, v = 0, vc = d1 * d4 - d3 * d2, vb = d5 * d2 - d1 * d6, va = d3 * d6 - d5 * d4;
  if (d1 <= 0 && d2 <= 0) ; else if (d3 >= 0 && d4 <= d3) u = 1; else if (vc <= 0 && d1 >= 0 && d3 <= 0) u = d1 / (d1 - d3); else if (d6 >= 0 && d5 <= d6) v = 1; else if (vb <= 0 && d2 >= 0 && d6 <= 0) v = d2 / (d2 - d6); else if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { v = (d4 - d3) / (d4 - d3 + d5 - d6); u = 1 - v; } else { double w = va + vb + vc; if (fabs(w) < 1e-30) return DOT(ap, ap); u = vb / w; v = vc / w; }
  for (int j = 0; j < 3; j++) q[j] = ap[j] - u * ab[j] - v * ac[j]; return DOT(q, q); }
static double near2(const Scene *s, int m, const double *p, double best) { const Tree *t = &s->mt[m]; const float *V = s->V + 3 * s->vo[m]; const int *F = s->F + 3 * s->fo[m]; int st[96], sp = 0; st[sp++] = 0;
  while (sp) { const Node *n = &t->nd[st[--sp]]; double d = 0; for (int j = 0; j < 3; j++) { double x = p[j] < n->lo[j] ? n->lo[j] - p[j] : p[j] > n->hi[j] ? p[j] - n->hi[j] : 0; d += x * x; } if (d >= best) continue; if (!n->n) { const Node *a = &t->nd[n->a]; double c = 0, e = 0; for (int j = 0; j < 3; j++) { c += fabs(p[j] - (a->lo[j] + (double)a->hi[j]) / 2); e += fabs(p[j] - (a[1].lo[j] + (double)a[1].hi[j]) / 2); } st[sp++] = n->a + (c < e); st[sp++] = n->a + (c >= e); continue; }
    for (int i = n->a; i < n->a + n->n; i++) { const int *f = F + 3 * t->it[i]; double x = gap2(p, V + 3 * f[0], V + 3 * f[1], V + 3 * f[2]); if (x < best) best = x; } } return best; }
/* how far a thinned solid strays from the drawn one: the largest over the middles of its faces and of their edges */
void apart(const Scene *s, int nm, const float *P, const int *T, const int64_t *po, const int64_t *to, double most, float *out) {
#pragma omp parallel for schedule(dynamic, 8)
  for (int m = 0; m < nm; m++) { double w = 0; const float *v = P + 3 * po[m]; for (int64_t t = to[m]; t < to[m + 1]; t++) for (int k = 0; k < 4; k++) { double c[3]; for (int j = 0; j < 3; j++) { double a = v[3 * T[3 * t] + j], b = v[3 * T[3 * t + 1] + j], g = v[3 * T[3 * t + 2] + j]; c[j] = k == 3 ? (a + b + g) / 3 : ((k != 0) * a + (k != 1) * b + (k != 2) * g) / 2; } double h = near2(s, m, c, most * most); if (h > w) w = h; } out[m] = (float)sqrt(w); } }
