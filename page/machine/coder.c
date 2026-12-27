/* Packs solids and places for the browser; decode.js reads them back with the same arithmetic, so nothing in here may be reordered or fused:
   gcc -O2 -ffp-contract=off -shared -fPIC (no -ffast-math). Only + - * / sqrt are used in predictions.
   Bits go through a binary range coder; every bit has two running guesses, a quick one and a slow one, and their mean is used. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef struct { uint8_t *b; int64_t n, cap; uint64_t low; uint32_t range; uint8_t cache; int64_t size; double cost; } Enc;
typedef uint16_t P2[2];
static void put(Enc *e, uint8_t x) { if (e->n == e->cap) e->b = realloc(e->b, e->cap = e->cap * 2 + 65536); e->b[e->n++] = x; }
static void shift(Enc *e) { if ((uint32_t)e->low < 0xFF000000u || (e->low >> 32)) { uint8_t c = e->cache; do { put(e, (uint8_t)(c + (uint8_t)(e->low >> 32))); c = 0xFF; } while (--e->size); e->cache = (uint8_t)(e->low >> 24); } e->size++; e->low = (e->low & 0x00FFFFFFu) << 8; }
static void start(Enc *e) { memset(e, 0, sizeof *e); e->range = 0xFFFFFFFFu; e->size = 1; }
static void stop(Enc *e) { for (int i = 0; i < 5; i++) shift(e); }
static void bit(Enc *e, uint16_t *p, int v) { uint32_t m = ((uint32_t)p[0] + p[1]) >> 1, bd = (e->range >> 16) * m; if (v) { e->range = bd; e->cost += 16 - log2(m); p[0] += (65535 - p[0]) >> 4; p[1] += (65535 - p[1]) >> 7; } else { e->low += bd; e->range -= bd; e->cost += 16 - log2(65536 - m); p[0] -= p[0] >> 4; p[1] -= p[1] >> 7; } while (e->range < 0x1000000u) { e->range <<= 8; shift(e); } }
static void raw(Enc *e, uint32_t v, int n) { while (n--) { e->range >>= 1; if (v >> n & 1) e->low += e->range; e->cost++; while (e->range < 0x1000000u) { e->range <<= 8; shift(e); } } }
static void fresh(uint16_t *p, int n) { for (int i = 0; i < n; i++) p[i] = 32768; }
/* a number >= 0: how many bits it has (one yes or no after the other), the bit under the top one, the rest as it is. 2 x 32 guesses */
#define NUM 64
static void num(Enc *e, P2 *c, uint32_t v) { uint32_t w = v + 1; int n = 31 - __builtin_clz(w); for (int i = 0; i < n; i++) bit(e, c[i], 1); bit(e, c[n], 0); if (n > 0) { bit(e, c[32 + n], w >> (n - 1) & 1); if (n > 1) raw(e, w & ((1u << (n - 1)) - 1), n - 1); } }
static void snum(Enc *e, P2 *c, int32_t v) { num(e, c, v == 0 ? 0 : (uint32_t)(abs(v) * 2 - (v > 0))); }
/* ------------------------------------------------------------------ solids */
typedef struct { P2 op[36][4], eq[3][8][3][4], res[3][5][NUM], cov[4], old[NUM], size[4][NUM], flag[8], lo[3][NUM], seed[3][NUM], more[1]; } Model;
typedef struct { int a, b, c, prev, next, open, cov; } Edge;
enum { NEW, RIGHT, LEFT, OLD, NONE };
static int cls(int r) { r = abs(r); return r == 0 ? 0 : r < 3 ? 1 : r < 9 ? 2 : r < 40 ? 3 : 4; }
/* where the next point is likely to be: the far corner of a parallelogram, or the same thing turned round the axis of a round part */
static void guess(const int32_t *A, const int32_t *B, const int32_t *C, int round_, int32_t *o) { for (int j = 0; j < 3; j++) o[j] = A[j] + B[j] - C[j]; if (!round_) return; double ax = A[0], ay = A[1], bx = B[0], by = B[1], cx = C[0], cy = C[1], ra = sqrt(ax * ax + ay * ay), rb = sqrt(bx * bx + by * by), rc = sqrt(cx * cx + cy * cy); if (ra < 4 || rb < 4 || rc < 4) return; double r = ra + rb - rc; if (r < 1) return; double x = ax * bx - ay * by, y = ax * by + ay * bx, u = x * cx + y * cy, v = y * cx - x * cy, k = r / (ra * rb * rc); o[0] = (int32_t)floor(u * k + .5); o[1] = (int32_t)floor(v * k + .5); }
static void point(Enc *e, Model *M, const int32_t *A, const int32_t *B, const int32_t *C, int round_, const int32_t *v, uint8_t *last) {
  int32_t g[3]; guess(A, B, C, round_, g); static const int o0[3] = {2, 0, 1}, o1[3] = {2, 1, 0}; const int *ord = llabs((long long)g[0]) <= llabs((long long)g[1]) ? o0 : o1; int pc = 0;
  for (int i = 0; i < 3; i++) { int j = ord[i]; int32_t c[4] = {g[j], A[j], B[j], C[j]};
    if (round_ && i == 2) { /* on the same circle as a or b: whichever stands at the same height */ const int32_t *Q = v[2] == A[2] ? A : v[2] == B[2] ? B : 0; int k = ord[1]; if (Q) { double q = (double)Q[0] * Q[0] + (double)Q[1] * Q[1] - (double)v[k] * v[k]; if (q > 0) { int32_t s = (int32_t)floor(sqrt(q) + .5); c[0] = g[j] < 0 ? -s : s; } } }
    int hit = -1, n = 0, h[4]; for (int k = 0; k < 4; k++) { int dup = 0; for (int q = 0; q < k; q++) if (c[q] == c[k]) dup = 1; if (!dup) h[n++] = k; } int kk = A[j] == B[j] ? 1 : 0; int cx = last[j];
    for (int k = 0; k < n; k++) { int y = v[j] == c[h[k]]; bit(e, M->eq[i][cx][kk + (round_ && i ? 1 : 0)][h[k]], y); if (y) { hit = h[k]; break; } }
    int r = 0; if (hit < 0) { r = v[j] - c[0]; /* never 0 here */ num(e, M->res[i][pc], (uint32_t)(abs(r) * 2 - (r > 0) - 1)); } last[j] = (uint8_t)(hit < 0 ? 4 + (cls(r) > 2) : hit); pc = hit < 0 ? cls(r) : 0; } }
/* one solid: G points on the grid, T triangles, cov marks. Gives the new order of points in perm (perm[new] = old) and of triangles in tri (corner numbers in the new order) */
static void solid(Enc *e, Model *M, int nv, int nt, const int32_t *G, const int32_t *T, const uint8_t *cov, int round_, int ispart, int32_t *perm, int32_t *tri) {
  int H = 1; while (H < nt * 6) H <<= 1; int *hk = malloc(sizeof(int) * H), *hn = malloc(sizeof(int) * 3 * nt); memset(hk, -1, sizeof(int) * H);
#define KEY(a, b) (((uint32_t)(a) * 2654435761u ^ (uint32_t)(b) * 0x9E3779B1u * 31u) >> 7 & (H - 1))
  for (int t = nt - 1; t >= 0; t--) for (int j = 0; j < 3; j++) { int a = T[3 * t + j], b = T[3 * t + (j + 1) % 3], h = KEY(a, b); hn[3 * t + j] = hk[h]; hk[h] = 3 * t + j; }
  uint8_t *done = calloc(nt, 1); int *id = malloc(sizeof(int) * nv); memset(id, -1, sizeof(int) * nv); Edge *E = malloc(sizeof(Edge) * (nt * 6 + 16)); int ne = 0, *st = malloc(sizeof(int) * (nt * 6 + 16)), sp = 0, *outE = malloc(sizeof(int) * nv); memset(outE, -1, sizeof(int) * nv); int known = 0, made = 0, seed = 0, hist = 0; uint8_t last[3] = {0, 0, 0};
#define V(i) (G + 3 * perm[i])
  while (made < nt) { while (done[seed]) seed++; int c[3]; for (int j = 0; j < 3; j++) { int old = T[3 * seed + j], isnew = id[old] < 0; if (known) { bit(e, M->flag[5], isnew); } if (isnew) { id[old] = known; perm[known] = old; for (int k = 0; k < 3; k++) snum(e, M->seed[k], G[3 * old + k] - (known ? G[3 * perm[known - 1] + k] : 0)); known++; } else { num(e, M->old, known - 1 - id[old]); } c[j] = id[old]; }
    done[seed] = 1; tri[3 * made] = c[0]; tri[3 * made + 1] = c[1]; tri[3 * made + 2] = c[2]; if (ispart) bit(e, M->cov[0], cov[seed]); int cv = cov[seed]; made++; int q = ne; for (int j = 0; j < 3; j++) { Edge x = {c[j], c[(j + 1) % 3], c[(j + 2) % 3], q + (j + 2) % 3, q + (j + 1) % 3, 1, cv}; E[ne] = x; outE[c[j]] = ne; st[sp++] = ne++; }
    while (sp) { int g = st[--sp]; if (!E[g].open) continue; int a = E[g].a, b = E[g].b, p = E[g].prev, n = E[g].next, t = -1; for (int h = hk[KEY(perm[b], perm[a])]; h >= 0; h = hn[h]) if (!done[h / 3] && T[h] == perm[b] && T[h / 3 * 3 + (h % 3 + 1) % 3] == perm[a]) { t = h; break; }
      int op, w = -1, w0 = -1; if (t < 0) op = NONE; else { w0 = T[t / 3 * 3 + (t % 3 + 2) % 3]; w = id[w0]; op = w < 0 ? NEW : E[n].open && E[n].b == w ? RIGHT : E[p].open && E[p].a == w ? LEFT : OLD; }
      P2 *o = M->op[hist]; bit(e, o[0], op == NEW); if (op != NEW) { bit(e, o[1], op == RIGHT); if (op != RIGHT) { bit(e, o[2], op == LEFT); if (op != LEFT) bit(e, o[3], op == OLD); } } hist = (hist % 6) * 6 + op; if (op == NONE) { E[g].open = 0; continue; }
      if (op == NEW) { w = known; id[w0] = known; perm[known++] = w0; point(e, M, V(a), V(b), V(E[g].c), round_, G + 3 * w0, last); } else if (op == OLD) num(e, M->old, known - 1 - w);
      int k = t / 3; done[k] = 1; if (ispart) { bit(e, M->cov[1 + E[g].cov], cov[k]); } cv = cov[k]; tri[3 * made] = b; tri[3 * made + 1] = a; tri[3 * made + 2] = w; made++; E[g].open = 0;
      if (op == RIGHT) { int y = E[n].next; E[n].open = 0; Edge x = {a, w, b, p, y, 1, cv}; E[ne] = x; E[p].next = ne; E[y].prev = ne; outE[a] = ne; if (E[p].a == w && E[p].open && p == y) E[p].open = 0, E[ne].open = 0; else st[sp++] = ne; ne++; }
      else if (op == LEFT) { int y = E[p].prev; E[p].open = 0; Edge x = {w, b, a, y, n, 1, cv}; E[ne] = x; E[y].next = ne; E[n].prev = ne; outE[w] = ne; if (E[n].b == w && E[n].open && n == y) E[n].open = 0, E[ne].open = 0; else st[sp++] = ne; ne++; }
      else { int o1 = op == OLD ? outE[w] : -1; if (o1 >= 0 && !E[o1].open) o1 = -1; Edge x = {a, w, b, p, ne + 1, 1, cv}, y = {w, b, a, ne, n, 1, cv}; if (o1 >= 0) { int i1 = E[o1].prev; x.next = o1; y.prev = i1; E[ne] = x; E[ne + 1] = y; E[o1].prev = ne; E[i1].next = ne + 1; } else { E[ne] = x; E[ne + 1] = y; } E[p].next = ne; E[n].prev = ne + 1; outE[a] = ne; outE[w] = ne + 1; st[sp++] = ne; st[sp++] = ne + 1; ne += 2; } } }
  free(hk); free(hn); free(done); free(id); free(E); free(st); free(outE); (void)NONE; }
/* many solids in one stream. Returns the bytes; perm and tri are filled one solid after the other; bytes_of gets the cost of each solid */
int64_t pack_solids(int nb, const int32_t *nv, const int32_t *nt, const int32_t *G, const int32_t *T, const uint8_t *cov, const uint8_t *round_, const uint8_t *part, int32_t *perm, int32_t *tri, float *bytes_of, uint8_t **out) {
  Enc e; start(&e); Model *M = malloc(sizeof(Model)); fresh((uint16_t *)M, sizeof(Model) / 2); for (int i = 0; i < nb; i++) { double c = e.cost; num(&e, M->size[0], nv[i]); num(&e, M->size[1], nt[i]); solid(&e, M, nv[i], nt[i], G, T, cov, round_[i], part[i], perm, tri); bytes_of[i] = (float)((e.cost - c) / 8); G += 3 * nv[i]; T += 3 * nt[i]; cov += nt[i]; perm += nv[i]; tri += 3 * nt[i]; } stop(&e); free(M); *out = e.b; return e.n; }
/* ------------------------------------------------------------------ places: a turn as four numbers, a middle on a grid */
typedef struct { P2 same[3], hop[8][3], turn[4][NUM], pos[3][3][NUM], ref[NUM], lead[NUM]; } Where;
void give_back(uint8_t *p) { free(p); }
/* numbers of a table: columns of whole numbers >= 0, each column with guesses of its own (by the size of the last one in that column) */
int64_t pack_table(int rows, int cols, const uint32_t *v, uint8_t **out) { Enc e; start(&e); P2 *c = malloc(sizeof(P2) * NUM * 6 * cols); fresh((uint16_t *)c, 2 * NUM * 6 * cols); int *l = calloc(cols, sizeof(int)); for (int r = 0; r < rows; r++) for (int j = 0; j < cols; j++) { uint32_t x = v[r * cols + j]; num(&e, c + NUM * (6 * j + l[j]), x); l[j] = x == 0 ? 0 : x == 1 ? 1 : x < 8 ? 2 : x < 256 ? 3 : x < 65536 ? 4 : 5; } stop(&e); free(c); free(l); *out = e.b; return e.n; }
