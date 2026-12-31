// Trazador por negociacion de congestion (PathFinder): las redes pueden solaparse al principio y el costo las separa.
// Compilar: zig cc -O2 -shared -o trazador.dll trazador.c
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define EXP __declspec(dllexport)
typedef struct { float f; int q; } H;
static H *h; static int nh, mh;
static void push(float f, int q) {
    if (nh == mh) { mh = mh ? 2 * mh : 1 << 20; h = realloc(h, mh * sizeof(H)); }
    int i = nh++;
    while (i && h[(i - 1) / 2].f > f) { h[i] = h[(i - 1) / 2]; i = (i - 1) / 2; }
    h[i].f = f; h[i].q = q;
}
static H pop(void) {
    H r = h[0], x = h[--nh]; int i = 0;
    for (;;) { int c = 2 * i + 1; if (c >= nh) break; if (c + 1 < nh && h[c + 1].f < h[c].f) c++; if (h[c].f >= x.f) break; h[i] = h[c]; i = c; }
    h[i] = x; return r;
}
typedef struct { int *q, n, m; } L;
static void add(L *l, int q) { if (l->n == l->m) { l->m = l->m ? 2 * l->m : 256; l->q = realloc(l->q, l->m * sizeof(int)); } l->q[l->n++] = q; }

// celda = c*N*N + i*N + j. libre[red] = 3 mapas N*N (arriba, abajo, via). patas: red, celda, grupo (una pata pasante da dos celdas del mismo grupo)
EXP int trazar(int N, int nr, const unsigned char *libre, const float *base, int np, const int *pr, const int *pq, const int *pg, float rT, float rV, float rVV, float cvia, int vueltas, int *sal, int msal) {
    int NN = N * N, conf = 1;
    short *oT = calloc(2 * NN, 2), *oV = calloc(NN, 2); float *his = calloc(2 * NN, 4), *g = malloc(8 * NN); int *pre = malloc(8 * NN), *ver = calloc(2 * NN, 4), *vis = calloc(2 * NN, 4), nver = 0, nvis = 0;
    unsigned char *arb = calloc(2 * NN, 1); int *fin = malloc(8 * NN);
    memset(fin, 255, 8 * NN);
    L *cam = calloc(nr, sizeof(L)), T[1] = {{0}}, tr = {0}; L *mT = calloc(nr, sizeof(L)), *mV = calloc(nr, sizeof(L)); char *pend = malloc(nr); memset(pend, 1, nr);
    int R = (int)ceil(rVV) + 1;
    for (int it = 0; it < vueltas && conf; it++) {
        float pres = it < 25 ? .5f * powf(1.3f, it) : 350.f;
        for (int r = 0; r < nr; r++) {
            if (!pend[r]) continue;
            for (int k = 0; k < mT[r].n; k++) oT[mT[r].q[k]]--;
            for (int k = 0; k < mV[r].n; k++) oV[mV[r].q[k]]--;
            mT[r].n = mV[r].n = cam[r].n = tr.n = 0;
            const unsigned char *ok = libre + (size_t)r * 3 * NN;
            int g0 = -1, falt = 0, hechos[64] = {0}, ng = 0;
            for (int k = 0; k < np; k++) if (pr[k] == r) { if (g0 < 0) g0 = pg[k]; if (pg[k] == g0) { arb[pq[k]] = 1; add(&tr, pq[k]); } else fin[pq[k]] = pg[k]; if (pg[k] + 1 > ng) ng = pg[k] + 1; }
            falt = ng - 1; hechos[g0] = 1;
            while (falt) {
                nh = 0; nver++; nvis++;
                #define HEU(ii, jj) ({ float m_ = 1e9f; for (int k_ = 0; k_ < np; k_++) if (pr[k_] == r && !hechos[pg[k_]]) { int a_ = abs((ii) - pq[k_] % NN / N), e_ = abs((jj) - pq[k_] % N); float z_ = a_ > e_ ? a_ + .414f * e_ : e_ + .414f * a_; if (z_ < m_) m_ = z_; } m_; })
                for (int k = 0; k < tr.n; k++) { int q = tr.q[k]; g[q] = 0; ver[q] = nver; pre[q] = -1; push(HEU(q % NN / N, q % N), q); }
                int t = -1;
                while (nh) {
                    int q = pop().q; if (vis[q] == nvis) continue; vis[q] = nvis;
                    if (fin[q] >= 0 && !hechos[fin[q]]) { t = q; break; }
                    int c = q / NN, p = q % NN, i = p / N, j = p % N;
                    if (i < 1 || j < 1 || i > N - 2 || j > N - 2) continue;
                    for (int a = -1; a < 2; a++) for (int e = -1; e < 2; e++) if (a || e) {
                        int u = q + a * N + e; if (!ok[u]) continue;
                        float w = (a && e ? 1.41421f : 1.f) * (base[p + a * N + e] + his[u] + pres * oT[u]) * (c ? 1.f : 6.f) * (ok[u] == 1 ? 1.5f : 1.f), z = g[q] + w;
                        if (ver[u] != nver || z < g[u]) { ver[u] = nver; g[u] = z; pre[u] = q; push(z + HEU(i + a, j + e), u); }
                    }
                    if (ok[2 * NN + p]) { int u = (1 - c) * NN + p; float z = g[q] + cvia + pres * 3 * oV[p]; if (ver[u] != nver || z < g[u]) { ver[u] = nver; g[u] = z; pre[u] = q; push(z + HEU(i, j), u); } }
                }
                if (t < 0) { printf("red %d sin camino, faltan %d\n", r, falt); fflush(stdout); return -1 - r; }
                hechos[fin[t]] = 1; falt--;
                for (int k = 0; k < np; k++) if (pr[k] == r && pg[k] == fin[t] && !arb[pq[k]]) { arb[pq[k]] = 1; add(&tr, pq[k]); }
                for (int q = t; q >= 0; q = pre[q]) { add(&cam[r], q); if (!arb[q]) { arb[q] = 1; add(&tr, q); } }
                add(&cam[r], -1);
            }
            for (int k = 0; k < tr.n; k++) arb[tr.q[k]] = 0;
            for (int k = 0; k < np; k++) fin[pq[k]] = -1;
            // zona que esta red prohibe a las pistas y a las vias de las demas
            nvis++; nver++;                                              // vis marca pistas, ver marca vias
            #define MT(c_, r_) if (hypotf(a, e) < (r_) - 1e-4f) { int u = (c_) * NN + o; if (vis[u] != nvis) { vis[u] = nvis; add(&mT[r], u); } }
            #define MV(r_) if (hypotf(a, e) < (r_) - 1e-4f) { if (ver[o] != nver) { ver[o] = nver; add(&mV[r], o); } }
            for (int k = 0; k + 1 < cam[r].n; k++) {
                int q = cam[r].q[k], u2 = cam[r].q[k + 1]; if (q < 0) continue;
                int p = q % NN, i = p / N, j = p % N, v = u2 >= 0 && u2 % NN == p;
                for (int a = -R; a <= R; a++) for (int e = -R; e <= R; e++) { int o = p + a * N + e; if (i + a < 0 || j + e < 0 || i + a >= N || j + e >= N) continue; MT(q / NN, rT) MV(rV) if (v) { MT(0, rV) MT(1, rV) MV(rVV) } }
            }
            for (int k = 0; k < mT[r].n; k++) oT[mT[r].q[k]]++;
            for (int k = 0; k < mV[r].n; k++) oV[mV[r].q[k]]++;
        }
        conf = 0; int cel = 0;
        for (int r = 0; r < nr; r++) {
            int n = 0;
            for (int k = 0; k + 1 < cam[r].n; k++) {
                int q = cam[r].q[k], u2 = cam[r].q[k + 1]; if (q < 0) continue;
                if (oT[q] > 1) { his[q] += .5f; n++; }
                if (u2 >= 0 && u2 % NN == q % NN && oV[q % NN] > 1) { his[q] += .5f; his[u2] += .5f; n++; }
            }
            pend[r] = n > 0; conf += n > 0; cel += n;
        }
        if (it % 5 == 0 || !conf) { printf("vuelta %d: %d redes en conflicto, %d celdas\n", it, conf, cel); fflush(stdout); }
    }
    if (conf) { for (int r = 0; r < nr; r++) if (pend[r]) printf("%d ", r); printf("en conflicto\n"); fflush(stdout); }
    int n = 0;
    for (int r = 0; r < nr; r++) { for (int k = 0; k < cam[r].n; k++) { if (n >= msal) return -999; sal[n++] = cam[r].q[k]; } sal[n++] = -2; }
    return conf ? -500 : n;
}

// Alisado: cambia los escalones de la rejilla por tramos rectos con giros de 45 grados, sin acercarse a otras redes.
// p[n][2] en mm; ok: mapa fijo de la capa; o[no][5]: tramos ajenos x1 y1 x2 y2 y distancia minima permitida entre ejes; blando: distancia extra deseada
static double dpt(double px, double py, const double *s) {
    double ux = s[2] - s[0], uy = s[3] - s[1], l = ux * ux + uy * uy, t = l > 0 ? ((px - s[0]) * ux + (py - s[1]) * uy) / l : 0;
    t = t < 0 ? 0 : t > 1 ? 1 : t; return hypot(px - s[0] - t * ux, py - s[1] - t * uy);
}
static double lado(double ax, double ay, double bx, double by, double cx, double cy) { return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); }
static double dss(const double *a, const double *b) {
    if (lado(a[0], a[1], a[2], a[3], b[0], b[1]) * lado(a[0], a[1], a[2], a[3], b[2], b[3]) < 0 && lado(b[0], b[1], b[2], b[3], a[0], a[1]) * lado(b[0], b[1], b[2], b[3], a[2], a[3]) < 0) return 0;
    double d = dpt(a[0], a[1], b), e = dpt(a[2], a[3], b), f = dpt(b[0], b[1], a), g = dpt(b[2], b[3], a);
    d = d < e ? d : e; f = f < g ? f : g; return d < f ? d : f;
}
// costo de un tramo, o -1 si no cabe
static double tramo(const double *s, int N, double paso, double x0, double y0, double sy, const unsigned char *ok, int no, const double *o, double blando) {
    double l = hypot(s[2] - s[0], s[3] - s[1]); if (l < 1e-6) return 0;
    int m = (int)(l / (paso * .5)) + 1, cerca = 0;
    for (int k = 0; k <= m; k++) {
        double x = s[0] + (s[2] - s[0]) * k / m, y = s[1] + (s[3] - s[1]) * k / m; int i = (int)floor((y - y0) / sy + .5), j = (int)floor((x - x0) / paso + .5);
        if (i < 0 || j < 0 || i >= N || j >= N || !ok[i * N + j]) return -1;
        cerca += ok[i * N + j] == 1;
    }
    double c = l + 2 * l * cerca / (m + 1), lx = s[0] < s[2] ? s[0] : s[2], hx = s[0] + s[2] - lx, ly = s[1] < s[3] ? s[1] : s[3], hy = s[1] + s[3] - ly;
    for (int k = 0; k < no; k++) { const double *q = o + 5 * k; double e = q[4] + blando;
        if ((q[0] > hx + e && q[2] > hx + e) || (q[0] < lx - e && q[2] < lx - e) || (q[1] > hy + e && q[3] > hy + e) || (q[1] < ly - e && q[3] < ly - e)) continue;
        double d = dss(s, q); if (d < q[4] - 1e-6) return -1; if (d < q[4] + blando - 1e-6) c += 2 * l * (q[4] + blando - d) / blando + .2; }
    return c;
}
static int rumbo(const double *s) { double a = atan2(s[3] - s[1], s[2] - s[0]) / (M_PI / 4); return ((int)floor(a + .5) + 8) % 8; }
EXP int alisar(int n, const double *p, int N, double paso, double x0, double y0, double sy, const unsigned char *ok, int no, const double *o, double blando, double *sal) {
    static const double giro[5] = {0, .6, 3., 50, 200};
    double *c = malloc(sizeof(double) * n * 8); int *pr = malloc(sizeof(int) * n * 8), *pd = malloc(sizeof(int) * n * 8); double *es = malloc(sizeof(double) * 2 * n * 8);
    for (int k = 0; k < 8 * n; k++) c[k] = 1e18;
    for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) {
        double dx = p[2 * j] - p[2 * i], dy = p[2 * j + 1] - p[2 * i + 1], ax = fabs(dx), ay = fabs(dy), m = ax < ay ? ax : ay;
        for (int f = 0; f < 3; f++) {
            double ex, ey, w1, w2; int d1, d2;
            if (f == 2 && j > i + 1) continue;
            if (f == 0) { ex = p[2 * i] + copysign(m, dx); ey = p[2 * i + 1] + copysign(m, dy); }
            else if (f == 1) { ex = p[2 * j] - copysign(m, dx); ey = p[2 * j + 1] - copysign(m, dy); }
            else { ex = p[2 * j]; ey = p[2 * j + 1]; }
            double a[4] = {p[2 * i], p[2 * i + 1], ex, ey}, b[4] = {ex, ey, p[2 * j], p[2 * j + 1]};
            double la = hypot(a[2] - a[0], a[3] - a[1]), lb = hypot(b[2] - b[0], b[3] - b[1]);
            if (la + lb < 1e-9) continue;
            if (f == 2) { w1 = 4 * la + 3; w2 = 0; }                     // paso original de la rejilla: siempre vale, pero sale caro
            else { w1 = tramo(a, N, paso, x0, y0, sy, ok, no, o, blando); if (w1 < 0) continue; w2 = tramo(b, N, paso, x0, y0, sy, ok, no, o, blando); if (w2 < 0) continue; }
            d1 = la < 1e-6 ? rumbo(b) : rumbo(a); d2 = lb < 1e-6 ? d1 : rumbo(b);
            int g = abs(d1 - d2); if (g > 4) g = 8 - g;
            double w = w1 + w2 + giro[g] + (la > 1e-6 && la < .3 ? .3 : 0) + (lb > 1e-6 && lb < .3 ? .3 : 0);
            for (int d = 0; d < 8; d++) {
                double z; if (i == 0) { if (d) break; z = w; } else { if (c[8 * i + d] > 1e17) continue; int h_ = abs(d - d1); if (h_ > 4) h_ = 8 - h_; z = c[8 * i + d] + w + giro[h_]; }
                if (z < c[8 * j + d2]) { c[8 * j + d2] = z; pr[8 * j + d2] = i; pd[8 * j + d2] = d; es[2 * (8 * j + d2)] = ex; es[2 * (8 * j + d2) + 1] = ey; }
            }
        }
    }
    int j = n - 1, d = 0, m = 0; for (int k = 1; k < 8; k++) if (c[8 * j + k] < c[8 * j + d]) d = k;
    while (j > 0) { int q = 8 * j + d; sal[2 * m] = p[2 * j]; sal[2 * m++ + 1] = p[2 * j + 1]; sal[2 * m] = es[2 * q]; sal[2 * m++ + 1] = es[2 * q + 1]; j = pr[q]; d = pd[q]; }
    sal[2 * m] = p[0]; sal[2 * m++ + 1] = p[1];
    free(c); free(pr); free(pd); free(es); return m;
}
