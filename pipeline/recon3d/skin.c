// What skin.py needs to know about every dot of the head's texture: where it lies on the head, which way it faces there, and how much of the room it can see.
// cc -O3 -march=native -ffast-math -shared -fPIC skin.c -o skin.so -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>

// texture -> head: place and direction for every dot of a size x size texture; full = 1 where there is skin
void unwrap(const float *P, const float *N, const float *U, const int *T, int nt, int size, float *pos, float *nor, unsigned char *full) {
    for (int t = 0; t < nt; t++) {
        const int *v = T + t * 3; float x[3], y[3]; for (int k = 0; k < 3; k++) { x[k] = U[v[k] * 2] * size - .5f; y[k] = U[v[k] * 2 + 1] * size - .5f; }
        float d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (fabsf(d) < 1e-9f) continue;
        int a = floorf(fminf(x[0], fminf(x[1], x[2])) - 1), b = ceilf(fmaxf(x[0], fmaxf(x[1], x[2])) + 1), c = floorf(fminf(y[0], fminf(y[1], y[2])) - 1), e = ceilf(fmaxf(y[0], fmaxf(y[1], y[2])) + 1);
        if (b - a > size / 2 || e - c > size / 2) continue;
        for (int j = c < 0 ? 0 : c; j <= e && j < size; j++) for (int i = a < 0 ? 0 : a; i <= b && i < size; i++) {
            float u = ((i - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (j - y[0])) / d, w = ((x[1] - x[0]) * (j - y[0]) - (i - x[0]) * (y[1] - y[0])) / d; int in = u >= 0 && w >= 0 && u + w <= 1, o = j * size + i;
            if (u < -.6f || w < -.6f || u + w > 1.6f || (!in && full[o])) continue;                       // a little over the edge, so that seams are covered
            if (!in) { u = fmaxf(0, fminf(1, u)); w = fmaxf(0, fminf(1 - u, w)); } full[o] = in ? 2 : 1;
            for (int k = 0; k < 3; k++) { pos[o * 3 + k] = P[v[0] * 3 + k] * (1 - u - w) + P[v[1] * 3 + k] * u + P[v[2] * 3 + k] * w; nor[o * 3 + k] = N[v[0] * 3 + k] * (1 - u - w) + N[v[1] * 3 + k] * u + N[v[2] * 3 + k] * w; }
        }
    }
}

// how open the sky is over every dot: the head is looked at from `dirs` directions, and a dot counts where nothing lies in front of it
void open_sky(const float *Q, const int *T, int nt, int nq, const float *pos, const float *nor, const unsigned char *full, int dots, int dirs, int res, float *sky) {
    float *z = malloc(res * res * 4), *A = calloc(dots, 4), *B = calloc(dots, 4), *S = malloc(nq * 12); float mid[3] = {0, .56f, .02f}, R = .19f, k = res / (2 * R);
    for (int s = 0; s < dirs; s++) {
        float h = 1 - 2 * (s + .5f) / dirs, r = sqrtf(1 - h * h), f = s * 2.39996323f, d[3] = {r * cosf(f), h, r * sinf(f)}, a[3] = {d[2], 0, -d[0]}, l = sqrtf(a[0] * a[0] + a[2] * a[2]);
        if (l < 1e-4f) { a[0] = 1; a[2] = 0; l = 1; } a[0] /= l; a[2] /= l; float b[3] = {d[1] * a[2] - d[2] * a[1], d[2] * a[0] - d[0] * a[2], d[0] * a[1] - d[1] * a[0]};
#define LOOK(p, X, Y, Z) { float e0 = (p)[0] - mid[0], e1 = (p)[1] - mid[1], e2 = (p)[2] - mid[2]; X = (e0 * a[0] + e1 * a[1] + e2 * a[2] + R) * k; Y = (e0 * b[0] + e1 * b[1] + e2 * b[2] + R) * k; Z = e0 * d[0] + e1 * d[1] + e2 * d[2]; }
        for (int i = 0; i < res * res; i++) z[i] = -9; for (int i = 0; i < nq; i++) LOOK(Q + i * 3, S[i * 3], S[i * 3 + 1], S[i * 3 + 2])
        for (int t = 0; t < nt; t++) {
            const float *p = S + T[t * 3] * 3, *q = S + T[t * 3 + 1] * 3, *o = S + T[t * 3 + 2] * 3; float D = (q[0] - p[0]) * (o[1] - p[1]) - (o[0] - p[0]) * (q[1] - p[1]); if (fabsf(D) < 1e-9f) continue;
            int x0 = fmaxf(0, floorf(fminf(p[0], fminf(q[0], o[0])))), x1 = fminf(res - 1, ceilf(fmaxf(p[0], fmaxf(q[0], o[0])))), y0 = fmaxf(0, floorf(fminf(p[1], fminf(q[1], o[1])))), y1 = fminf(res - 1, ceilf(fmaxf(p[1], fmaxf(q[1], o[1]))));
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float u = ((x - p[0]) * (o[1] - p[1]) - (o[0] - p[0]) * (y - p[1])) / D, w = ((q[0] - p[0]) * (y - p[1]) - (x - p[0]) * (q[1] - p[1])) / D; if (u < 0 || w < 0 || u + w > 1) continue; float v = p[2] + u * (q[2] - p[2]) + w * (o[2] - p[2]); if (v > z[y * res + x]) z[y * res + x] = v; }
        }
        for (int i = 0; i < dots; i++) {
            if (!full[i]) continue; float c = nor[i * 3] * d[0] + nor[i * 3 + 1] * d[1] + nor[i * 3 + 2] * d[2], X, Y, Z; float p[3]; float g = c > 0 ? .0012f : -.0012f; for (int m = 0; m < 3; m++) p[m] = pos[i * 3 + m] + nor[i * 3 + m] * g; LOOK(p, X, Y, Z)
            int x = X + .5f, y = Y + .5f, free_ = x < 0 || y < 0 || x >= res || y >= res || Z > z[y * res + x] - .0012f; if (free_) { if (c > 0) A[i] += c; else B[i] -= c; }       // some pieces of the head are inside out: the freer side is the outside
        }
    }
    for (int i = 0; i < dots; i++) sky[i] = fminf(1, fmaxf(A[i], B[i]) * 4 / dirs); free(z); free(A); free(B); free(S);
}
