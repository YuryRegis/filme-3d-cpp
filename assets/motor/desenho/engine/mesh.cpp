#include "scene.h"
void Mesh::append(const Mesh& o, const M4& x) {
  uint32_t b = (uint32_t)P.size(); simd::float3x3 r = simd::float3x3(x.columns[0].xyz, x.columns[1].xyz, x.columns[2].xyz);
  simd::float3x3 nt = simd::transpose(simd::inverse(r)); bool flip = simd::determinant(r) < 0;
  for (size_t i = 0; i < o.P.size(); i++) vert(xp(x, o.P[i]), norm(simd_mul(nt, o.N[i])), i < o.uv.size() ? o.uv[i] : v2(0, 0), i < o.col.size() ? o.col[i] : v4(1, 1, 1, 1));
  for (size_t i = 0; i < o.mat.size(); i++) { uint32_t a = o.idx[3 * i] + b, c = o.idx[3 * i + 1] + b, e = o.idx[3 * i + 2] + b; if (flip) std::swap(c, e); tri(a, c, e, o.mat[i]); }
}
void Mesh::smoothNormals() {
  N.assign(P.size(), v3(0, 0, 0));
  for (size_t i = 0; i + 2 < idx.size(); i += 3) { float3 n = cross3(P[idx[i + 1]] - P[idx[i]], P[idx[i + 2]] - P[idx[i]]); for (int k = 0; k < 3; k++) N[idx[i + k]] += n; }
  for (auto& n : N) n = norm(n);
}
void Mesh::grid(int nu, int nv, uint32_t m, const std::function<float3(float, float)>& f, bool flip) {
  uint32_t b = (uint32_t)P.size(); std::vector<float3> g((nu + 1) * (nv + 1));
  for (int j = 0; j <= nv; j++) for (int i = 0; i <= nu; i++) g[j * (nu + 1) + i] = f((float)i / nu, (float)j / nv);
  for (int j = 0; j <= nv; j++) for (int i = 0; i <= nu; i++) {
    auto G = [&](int a, int c) { return g[std::min(std::max(c, 0), nv) * (nu + 1) + std::min(std::max(a, 0), nu)]; };
    float3 n = norm(cross3(G(i + 1, j) - G(i - 1, j), G(i, j + 1) - G(i, j - 1))); if (flip) n = -n;
    vert(G(i, j), n, v2((float)i / nu, (float)j / nv)); }
  for (int j = 0; j < nv; j++) for (int i = 0; i < nu; i++) { uint32_t a = b + j * (nu + 1) + i, c = a + 1, d = a + nu + 1, e = d + 1; if (!flip) quad(a, c, e, d, m); else quad(a, d, e, c, m); }
}
