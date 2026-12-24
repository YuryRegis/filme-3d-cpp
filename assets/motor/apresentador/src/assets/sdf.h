// Modelagem por campos de distancia (SDF) -> malha (surface nets). Cada peca tem cor chapada e numero proprio (alfa do vertice) para o traco.
#pragma once
#include "engine/scene.h"
#include <mutex>
using SDF = std::function<float(float3)>;
inline float sph(float3 p, float3 c, float r) { return len(p - c) - r; }
inline float ell(float3 p, float3 c, float3 r) { float3 q = p - c; float a = len(q / r), b = len(q / (r * r)); return b < 1e-6f ? -std::min(r.x, std::min(r.y, r.z)) : a * (a - 1) / b; }
inline float rcone(float3 p, float3 a, float3 b, float ra, float rb) { float3 ab = b - a; float h = clampf(dot3(p - a, ab) / dot3(ab, ab), 0, 1); return len(p - a - ab * h) - lerpf(ra, rb, h); }
inline float rbox(float3 p, float3 c, float3 h, float r) { float3 q = simd::abs(p - c) - h + r; return len(simd::max(q, v3(0, 0, 0))) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r; }
inline float smin(float a, float b, float k) { float h = std::max(k - fabsf(a - b), 0.f) / k; return std::min(a, b) - h * h * k * .25f; }
inline float el2(float x, float y, float rx, float ry) { return (sqrtf(x * x / rx / rx + y * y / ry / ry) - 1) * std::min(rx, ry); }
inline float cap2(float x, float y, float ax, float ay, float bx, float by, float r) { float ux = bx - ax, uy = by - ay, h = clampf(((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy), 0, 1); return hypotf(x - ax - ux * h, y - ay - uy * h) - r; }
struct Part { SDF f; float3 lo, hi; float h; float3 col; int mat; };
struct Parts { std::vector<Part> v; void add(int mat, float3 col, float h, float3 lo, float3 hi, SDF f) { v.push_back({f, lo, hi, h, col, mat}); }
  void chain(int mat, float3 col, float h, std::vector<float4> c, float k = .02f) { float3 lo = v3(9, 9, 9), hi = -lo; for (auto& q : c) { lo = simd::min(lo, q.xyz - q.w - k * .5f); hi = simd::max(hi, q.xyz + q.w + k * .5f); }
    add(mat, col, h, lo, hi, [c, k](float3 p) { float d = 9; for (size_t i = 0; i + 1 < c.size(); i++) d = smin(d, rcone(p, c[i].xyz, c[i + 1].xyz, c[i].w, c[i + 1].w), k); return d; }); } };
inline std::vector<float4> spline(const std::vector<float4>& c, int n = 5) { std::vector<float4> o; int m = c.size(); for (int i = 0; i + 1 < m; i++) { float4 a = c[std::max(0, i - 1)], b = c[i], d = c[i + 1], e = c[std::min(m - 1, i + 2)]; for (int j = 0; j < n; j++) { float t = (float)j / n; float4 q = .5f * ((2 * b) + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t * t * t); q.w = std::max(q.w, .003f); o.push_back(q); } } o.push_back(c.back()); return o; }
inline int& partId() { static int n = 1; return n; }
inline float nextPart() { int& n = partId(); n = n % 1022 + 1; return n / 1023.f; }
inline Mesh meshPart(const Part& P, float id) { Mesh m; float h = P.h; float3 lo = P.lo - 2.5f * h, sz = P.hi - P.lo + 5 * h; int nx = sz.x / h + 2, ny = sz.y / h + 2, nz = sz.z / h + 2; std::vector<float> F((size_t)nx * ny * nz); std::vector<int> C(F.size(), -1);
  auto I = [&](int x, int y, int z) { return ((size_t)z * ny + y) * nx + x; }; auto pos = [&](int x, int y, int z) { return lo + v3(x, y, z) * h; };
  for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) F[I(x, y, z)] = P.f(pos(x, y, z));
  for (int z = 0; z + 1 < nz; z++) for (int y = 0; y + 1 < ny; y++) for (int x = 0; x + 1 < nx; x++) { float3 s = v3(0, 0, 0); int n = 0; float g[8]; for (int i = 0; i < 8; i++) g[i] = F[I(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2))];
    for (int i = 0; i < 8; i++) for (int b = 1; b < 8; b <<= 1) if (!(i & b) && (g[i] < 0) != (g[i | b] < 0)) { float t = g[i] / (g[i] - g[i | b]); float3 a = v3(i & 1, i >> 1 & 1, i >> 2), e = v3((b == 1), (b == 2), (b == 4)); s += a + e * t; n++; }
    if (!n) continue; float3 p = pos(x, y, z) + s / n * h; float e = h * .6f; float3 N = v3(P.f(p + v3(e, 0, 0)) - P.f(p - v3(e, 0, 0)), P.f(p + v3(0, e, 0)) - P.f(p - v3(0, e, 0)), P.f(p + v3(0, 0, e)) - P.f(p - v3(0, 0, e))); C[I(x, y, z)] = m.vert(p, norm(N), v2(0, 0), v4(P.col, id)); }
  for (int z = 1; z + 1 < nz; z++) for (int y = 1; y + 1 < ny; y++) for (int x = 1; x + 1 < nx; x++) { bool a = F[I(x, y, z)] < 0;
    auto q = [&](int A, int B, int c, int d) { if (A >= 0 && B >= 0 && c >= 0 && d >= 0) m.quad(A, B, c, d, P.mat); };
    if (a != (F[I(x + 1, y, z)] < 0)) q(C[I(x, y, z)], C[I(x, y - 1, z)], C[I(x, y - 1, z - 1)], C[I(x, y, z - 1)]);
    if (a != (F[I(x, y + 1, z)] < 0)) q(C[I(x, y, z)], C[I(x - 1, y, z)], C[I(x - 1, y, z - 1)], C[I(x, y, z - 1)]);
    if (a != (F[I(x, y, z + 1)] < 0)) q(C[I(x, y, z)], C[I(x - 1, y, z)], C[I(x - 1, y - 1, z)], C[I(x, y - 1, z)]); }
  return m; }
inline Mesh build(const Parts& ps) { int n = ps.v.size(); std::vector<Mesh> r(n); std::vector<float> id(n); for (auto& i : id) i = nextPart(); parallelFor(n, [&](int i) { r[i] = meshPart(ps.v[i], id[i]); }); Mesh m; for (auto& q : r) m.append(q); return m; }
inline void boxM(Mesh& m, float3 a, float3 b, float3 col, int mat, const M4& x = matrix_identity_float4x4) { float id = nextPart(); float3 c = (a + b) / 2, h = (b - a) / 2;
  for (int ax = 0; ax < 3; ax++) for (int s = -1; s <= 1; s += 2) { float3 n = v3(0, 0, 0), u = n, w = n; n[ax] = s; u[(ax + 1) % 3] = 1; w[(ax + 2) % 3] = 1; uint32_t v[4]; int k = 0; for (auto [p, q] : {std::pair{-1, -1}, {1, -1}, {1, 1}, {-1, 1}}) v[k++] = m.vert(xp(x, c + (n + u * (float)p + w * (float)q) * h), norm(xd(x, n)), v2(0, 0), v4(col, id)); m.quad(v[0], v[1], v[2], v[3], mat); } }
inline void latheM(Mesh& m, std::vector<float2> pr, float3 col, int mat, float3 o = v3(0, 0, 0), int n = 96) { float id = nextPart(); for (size_t i = 0; i + 1 < pr.size(); i++) { float2 a = pr[i], b = pr[i + 1]; float2 t = simd::normalize(b - a); for (int j = 0; j < n; j++) { uint32_t v[4]; int k = 0; for (int q = 0; q < 4; q++) { float an = 2 * PI * (j + (q == 1 || q == 2)) / n; float2 r = q < 2 ? a : b; v[k++] = m.vert(o + v3(cosf(an) * r.x, r.y, sinf(an) * r.x), norm(v3(cosf(an) * t.y, -t.x, sinf(an) * t.y)), v2(0, 0), v4(col, id)); } m.quad(v[0], v[1], v[2], v[3], mat); } } }
