// Rostos das seis pessoas: esculpidos como superficie implicita (mm, espaco da cabeca) e malhados uma vez em init();
// emit() so deforma os vertices com os campos de expressao. x = esquerda da pessoa, y = cima, z = frente.
#include "pessoa.h"
#include <cstring>
#include <array>
#include <mutex>
namespace {
using ::len; inline float len(float2 a) { return simd::length(a); }
inline float sq(float x) { return x * x; }
inline float gau(float x, float s) { return expf(-x * x / (2 * s * s)); }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline float smin(float a, float b, float k) { float h = std::max(k - fabsf(a - b), 0.f) / k; return std::min(a, b) - h * h * h * k * (1 / 6.f); }
inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }
inline float ell(float3 p, float3 c, float3 r) { float3 q = (p - c) / r; float k0 = len(q), k1 = len(q / r); return k0 < 1e-4f ? -std::min(r.x, std::min(r.y, r.z)) : k0 * (k0 - 1) / k1; }
inline float ellN(float3 p, float3 c, float3 r, float n) { float3 q = simd::abs((p - c) / r); float s = powf(powf(q.x, n) + powf(q.y, n) + powf(q.z, n), 1 / n); return s < .05f ? -r.x : len(p - c) * (1 - 1 / s); }
inline float sph(float3 p, float3 c, float r) { return len(p - c) - r; }
inline float cone(float3 p, float3 a, float3 b, float ra, float rb) { float3 ab = b - a, ap = p - a; float t = clampf(dot3(ap, ab) / dot3(ab, ab), 0, 1); return len(ap - ab * t) - mixf(ra, rb, t); }
struct Curve { float lo = 0, hi = 1; std::vector<float> t; Curve() {} Curve(const std::vector<std::array<float, 2>>& k) { lo = k.front()[0]; hi = k.back()[0]; int n = 512; t.resize(n + 1); int m = (int)k.size(); // Hermite nao uniforme em tabela
    auto tan = [&](int i) { int a = std::max(0, i - 1), b = std::min(m - 1, i + 1); return (k[b][1] - k[a][1]) / (k[b][0] - k[a][0]); };
    for (int i = 0; i <= n; i++) { float x = mixf(lo, hi, i / (float)n); int j = 0; while (j < m - 2 && x > k[j + 1][0]) j++; float h = k[j + 1][0] - k[j][0], u = (x - k[j][0]) / h, u2 = u * u, u3 = u2 * u; t[i] = (2 * u3 - 3 * u2 + 1) * k[j][1] + (u3 - 2 * u2 + u) * h * tan(j) + (3 * u2 - 2 * u3) * k[j + 1][1] + (u3 - u2) * h * tan(j + 1); } }
  float operator()(float x) const { float u = clampf((x - lo) / (hi - lo), 0, 1) * 512; int i = std::min((int)u, 511); return mixf(t[i], t[i + 1], u - i); } };
uint32_t hsh(uint32_t v) { uint32_t s = v * 747796405u + 2891336453u; uint32_t w = ((s >> ((s >> 28) + 4)) ^ s) * 277803737u; return (w >> 22) ^ w; }
float vn(float3 p) { float3 f = simd::floor(p); int X = (int)f.x, Y = (int)f.y, Z = (int)f.z; p -= f; p = p * p * (3 - 2 * p); auto h = [&](int a, int b, int c) { return (hsh(X + a + hsh(Y + b + hsh(Z + c))) >> 8) / 16777216.f; };
  return mixf(mixf(mixf(h(0, 0, 0), h(1, 0, 0), p.x), mixf(h(0, 1, 0), h(1, 1, 0), p.x), p.y), mixf(mixf(h(0, 0, 1), h(1, 0, 1), p.x), mixf(h(0, 1, 1), h(1, 1, 1), p.x), p.y), p.z) * 2 - 1; }

// ================================================================ medidas de cada rosto
struct Sulco { std::vector<float2> p; float larg, prof; float2 lo, hi; }; // ruga: linha no plano xy (lado +x), sobre a face da frente
struct Cara {
  float yc, ym, yn, topo;                       // fundo do queixo, linha da boca, base do nariz, topo do cranio
  std::array<float, 11> F, W;                   // perfil frontal (z) e meia largura por nivel
  float cranio;                                 // meia largura do cranio
  float decl, redQ;                             // inclinacao e raio da borda da mandibula
  float3 E; float re, ew, hU, hL, tilt, prega, capuz, bolsa, orb; // olho: centro, raio, meia largura e aberturas, inclinacao, altura da prega, palpebra caida, bolsa, fundo da orbita
  float3 nas, dor, ponta; float3 asa, asaR; float narina;       // nariz: (y, z, raio) em x = 0; asa em (x, y, z)
  float xm, hu, hl, tu, tl, canto;              // labios: meia largura, alturas, espessuras, canto sobe
  float3 maca, macaR; float kMaca, cava, gonio, arco; // maca do rosto; cavidade abaixo dela; angulo da mandibula; arco da sobrancelha
  float3 queixo, queixoR;                       // volume do queixo
  float3 or_; float orH, orAng;                 // orelha: raiz (x, y, z), altura, abertura (rad)
  float omb, rn, yg, zb, pomo, tend;                 // pescoco: raio, altura da furcula, z da base, pomo de adao, tendoes
  float idade, nlab, papada;                    // rugas 0..1, sulco nasolabial, flacidez da mandibula
  Curve cF, cW; std::vector<Sulco> rugas; float zm; // zm = perfil na boca
};
const Curve cC({{0, 40}, {.09f, 37}, {.17f, 33}, {.27f, 27}, {.40f, 20}, {.62f, 9}, {.78f, 3}, {1, 0}, {1.5f, 0}}); // centro da secao por altura relativa (0 = queixo, 1 = olhos)
const Curve cB({{0, 20}, {.09f, 22}, {.17f, 26}, {.27f, 30}, {.40f, 37}, {.62f, 50}, {.78f, 60}, {1, 72}, {1.5f, 86}});
Cara monta(Quem q) {
  Cara c; auto L = [&](std::vector<float2> p, float w, float d) { Sulco s; s.p = p; s.larg = w; s.prof = d; s.lo = p[0]; s.hi = p[0]; for (auto a : p) { s.lo = simd::min(s.lo, a); s.hi = simd::max(s.hi, a); } s.lo -= 4 * w + 2; s.hi += 4 * w + 2; c.rugas.push_back(s); };
  Medidas m = medidas(q); c.topo = (m.altura - m.cabeca.y) * 1000; c.yc = c.topo - m.altCabeca; c.omb = m.ombro * 1000; c.capuz = c.bolsa = c.arco = c.gonio = c.pomo = c.tend = c.idade = c.papada = 0; c.cava = 0; c.nlab = .25f;
  switch (q) {
  case MENINA: c.ym = -61; c.yn = -38; c.cranio = 78; c.F = {57, 67, 75, 78, 83, 84.0f, 82.5f, 81, 84, 87.5f, 88}; c.W = {15, 25, 35.5f, 47, 60, 71.5f, 75, 73, 70.5f, 69, 66}; c.decl = .26f; c.redQ = 14;
    c.E = v3(35.2f, 0, 58.2f); c.re = 18.6f; c.ew = 17.6f; c.hU = 9.0f; c.hL = 7.8f; c.tilt = 1.0f; c.prega = 3.4f; c.orb = 1.25f;
    c.nas = v3(5, 74.0f, 6.5f); c.dor = v3(-14, 79.5f, 6.0f); c.ponta = v3(-26.8f, 88.6f, 7.6f); c.asa = v3(10.4f, -30.6f, 83.0f); c.asaR = v3(5.4f, 5.2f, 7.6f); c.narina = 3.1f;
    c.xm = 23.5f; c.hu = 6.9f; c.hl = 7.6f; c.tu = 4.4f; c.tl = 4.4f; c.canto = 1.2f; c.maca = v3(39, -33, 55); c.macaR = v3(22, 20, 26); c.kMaca = 17; c.nlab = .55f; c.queixo = v3(0, -85, 65); c.queixoR = v3(10.5f, 9, 15);
    c.or_ = v3(71, -26, -8); c.orH = 54; c.orAng = .52f; c.rn = 34.5f; c.yg = -140; c.zb = -30; break;
  case MENINO: c.ym = -61; c.yn = -39; c.cranio = 77; c.F = {59, 69, 77, 79, 84, 84.6f, 82.5f, 81.5f, 84, 87.5f, 88}; c.W = {23, 34, 44, 51.5f, 59.5f, 66.5f, 69, 70, 69.5f, 69, 66}; c.decl = .30f; c.redQ = 13;
    c.E = v3(33.5f, 0, 59.0f); c.re = 17.6f; c.ew = 16.3f; c.hU = 7.3f; c.hL = 7.0f; c.tilt = .5f; c.prega = 3.2f; c.orb = 1.5f;
    c.nas = v3(5, 76, 6.5f); c.dor = v3(-14, 81, 6.2f); c.ponta = v3(-28.4f, 91, 8.3f); c.asa = v3(11.8f, -31.8f, 85); c.asaR = v3(5.8f, 5.5f, 8.0f); c.narina = 3.2f;
    c.xm = 25.5f; c.hu = 6.0f; c.hl = 7.1f; c.tu = 4.0f; c.tl = 4.1f; c.canto = 1.4f; c.maca = v3(40, -30, 51.5f); c.macaR = v3(23, 21, 25); c.kMaca = 24; c.queixo = v3(0, -86, 64); c.queixoR = v3(17, 11, 15);
    c.or_ = v3(69, -26, -8); c.orH = 57; c.orAng = .68f; c.rn = 36.5f; c.yg = -143; c.zb = -30; break;
  case MULHER: c.ym = -61.5f; c.yn = -40; c.cranio = 75; c.F = {61, 72, 80, 79.5f, 85, 85.6f, 83, 82, 85, 88, 87}; c.W = {16, 25.5f, 35, 43.5f, 53, 63, 67.5f, 68, 67, 67, 64}; c.decl = .40f; c.redQ = 10;
    c.E = v3(33.5f, 0, 59.5f); c.re = 17.5f; c.ew = 16.9f; c.hU = 7.3f; c.hL = 6.7f; c.tilt = 2.6f; c.prega = 3.6f; c.orb = 1.8f;
    c.nas = v3(5, 79.5f, 5.6f); c.dor = v3(-15, 86.5f, 5.3f); c.ponta = v3(-30.6f, 94.8f, 6.9f); c.asa = v3(10.2f, -34, 87); c.asaR = v3(5.1f, 5.4f, 8.6f); c.narina = 2.6f;
    c.xm = 25.5f; c.hu = 8.0f; c.hl = 9.0f; c.tu = 5.1f; c.tl = 5.6f; c.canto = 1.0f; c.maca = v3(40, -28, 50.5f); c.macaR = v3(22, 20, 23); c.kMaca = 25; c.queixo = v3(0, -87.5f, 66.5f); c.queixoR = v3(11, 9.5f, 15);
    c.or_ = v3(66.5f, -27, -9); c.orH = 57; c.orAng = .42f; c.rn = 40; c.yg = -184; c.zb = -36; c.tend = .7f; c.nlab = .3f; break;
  case HOMEM: c.ym = -64; c.yn = -42; c.cranio = 79; c.F = {68, 79, 87, 84.5f, 88.5f, 88.6f, 86, 85, 90, 93, 90}; c.W = {29, 41, 51, 58.5f, 63, 66.5f, 69, 69.5f, 69.5f, 69, 66}; c.decl = .40f; c.redQ = 8;
    c.E = v3(34, 0, 60.5f); c.re = 16.4f; c.ew = 15.6f; c.hU = 5.5f; c.hL = 5.6f; c.tilt = 1.2f; c.prega = 2.6f; c.orb = 2.1f;
    c.nas = v3(5, 85.5f, 6.4f); c.dor = v3(-16, 94.0f, 6.0f); c.ponta = v3(-32.6f, 101.5f, 7.2f); c.asa = v3(12.0f, -36, 91); c.asaR = v3(5.8f, 6.1f, 9.5f); c.narina = 3.0f;
    c.xm = 28; c.hu = 5.9f; c.hl = 7.4f; c.tu = 3.9f; c.tl = 4.4f; c.canto = .6f; c.maca = v3(41, -25, 52); c.macaR = v3(22, 22, 23); c.kMaca = 28; c.cava = .1f; c.gonio = 1; c.arco = 1; c.queixo = v3(0, -92.5f, 70); c.queixoR = v3(20, 12, 15);
    c.or_ = v3(69, -28, -10); c.orH = 62; c.orAng = .48f; c.rn = 54; c.yg = -192; c.zb = -38; c.pomo = 1; c.tend = .8f; c.nlab = .5f; break;
  case VELHA: c.ym = -61; c.yn = -41; c.cranio = 76; c.F = {62, 74, 81, 78, 81, 83.5f, 83, 83, 86, 88.5f, 87}; c.W = {21, 33, 43, 51, 60, 67, 69.5f, 69, 68, 67, 64}; c.decl = .27f; c.redQ = 11;
    c.E = v3(33.5f, 0, 59.5f); c.re = 16.2f; c.ew = 15.0f; c.hU = 6.0f; c.hL = 5.2f; c.tilt = -.4f; c.prega = 2.4f; c.orb = 1.5f; c.capuz = .7f; c.bolsa = .7f;
    c.nas = v3(5, 80.5f, 6.3f); c.dor = v3(-15, 89, 6.3f); c.ponta = v3(-34, 97.0f, 8.5f); c.asa = v3(12.4f, -36, 88); c.asaR = v3(6.1f, 6.2f, 9.3f); c.narina = 2.9f;
    c.xm = 28; c.hu = 4.2f; c.hl = 5.8f; c.tu = 2.8f; c.tl = 3.8f; c.canto = 1.6f; c.maca = v3(41, -25, 51); c.macaR = v3(21, 20, 22); c.kMaca = 26; c.cava = .05f; c.queixo = v3(0, -88, 67); c.queixoR = v3(15, 11, 15);
    c.or_ = v3(69, -30, -9); c.orH = 64; c.orAng = .46f; c.rn = 42; c.yg = -174; c.zb = -44; c.tend = 1.5f; c.idade = .72f; c.nlab = .95f; c.papada = .65f; break;
  default: c.ym = -64; c.yn = -44; c.cranio = 81; c.F = {66, 78, 85, 82, 84.5f, 87, 86, 86, 91, 93.5f, 90}; c.W = {26, 38, 48, 57, 64, 71, 73.5f, 73, 72, 71, 68}; c.decl = .30f; c.redQ = 9;
    c.E = v3(35, 0, 61.0f); c.re = 16.0f; c.ew = 14.9f; c.hU = 5.5f; c.hL = 5.2f; c.tilt = -.8f; c.prega = 2.0f; c.orb = 1.9f; c.capuz = 1; c.bolsa = 1;
    c.nas = v3(5, 85.5f, 7.3f); c.dor = v3(-16, 94, 7.4f); c.ponta = v3(-36, 100.5f, 9.8f); c.asa = v3(14, -38, 91); c.asaR = v3(6.9f, 7.0f, 10); c.narina = 3.3f;
    c.xm = 30; c.hu = 3.6f; c.hl = 5.8f; c.tu = 2.6f; c.tl = 3.8f; c.canto = .4f; c.maca = v3(43, -24, 53); c.macaR = v3(21, 19, 22); c.kMaca = 25; c.cava = .1f; c.gonio = .5f; c.arco = 1; c.queixo = v3(0, -92, 69); c.queixoR = v3(19, 12, 15);
    c.or_ = v3(72, -32, -10); c.orH = 69; c.orAng = .55f; c.rn = 53; c.yg = -186; c.zb = -46; c.pomo = .7f; c.tend = 1.7f; c.idade = 1; c.nlab = 1.3f; c.papada = .9f; break;
  }
  float Y[11] = {c.yc + 1, c.yc + 7, c.yc + 15, c.ym - 14, c.ym, c.yn, -22, 0, 12, 26, 45}; std::vector<std::array<float, 2>> f, w; for (int i = 0; i < 11; i++) { f.push_back({Y[i], c.F[i]}); w.push_back({Y[i], c.W[i]}); } c.cF = Curve(f); c.cW = Curve(w); c.zm = c.cF(c.ym);
  if (c.idade > .3f) { float g = c.idade, ex = c.E.x + c.ew; bool v = q == VELHO; // rugas permanentes
    for (int i = 0; i < 4; i++) { float y = 31 + 7.6f * i, h = i == 3 ? .6f : 1; L({v2(0, y - 1.2f), v2(9, y - .2f), v2(20, y + 1.4f), v2(31, y + 1.0f), v2(41 - 2 * i, y - 2.6f)}, .95f, .62f * g * h * (v ? 1.25f : .85f)); }
    L({v2(4.4f, 9), v2(5.0f, 15), v2(6.2f, 22), v2(6.0f, 27)}, .9f, .75f * g); if (v) L({v2(9.5f, 14), v2(10.5f, 20), v2(12.5f, 25)}, .8f, .45f);
    L({v2(-9, 3.6f), v2(0, 2.8f), v2(9, 3.6f)}, .9f, .45f * g);
    L({v2(ex + 3, 3), v2(ex + 9, 7), v2(ex + 15, 13)}, .8f, .6f * g); L({v2(ex + 3, 0), v2(ex + 10, .5f), v2(ex + 17, 2.5f)}, .8f, .65f * g); L({v2(ex + 2, -4), v2(ex + 9, -7), v2(ex + 16, -9)}, .8f, .6f * g); L({v2(ex - 1, -8), v2(ex + 6, -13), v2(ex + 12, -19)}, .8f, .45f * g);
    L({v2(c.E.x - 13, -9), v2(c.E.x - 5, -13), v2(c.E.x + 5, -13.6f), v2(c.E.x + 14, -10)}, .8f, .5f * g); L({v2(c.E.x - 14, -12), v2(c.E.x - 6, -18), v2(c.E.x + 4, -20)}, 1.2f, .75f * g);
    L({v2(c.xm + 3, c.ym - 1), v2(c.xm + 5.5f, c.ym - 9), v2(c.xm + 5, c.ym - 19), v2(c.xm + 2, c.ym - 27)}, 1.3f, 1.0f * g); L({v2(c.xm + 14, c.ym + 20), v2(c.xm + 18, c.ym + 8), v2(c.xm + 17, c.ym - 6), v2(c.xm + 12, c.ym - 17)}, 1.6f, .35f * g);
    if (v) L({v2(c.xm + 24, c.ym + 26), v2(c.xm + 27, c.ym + 10), v2(c.xm + 25, c.ym - 4)}, 1.6f, .3f); else { L({v2(c.xm + 21, c.ym + 22), v2(c.xm + 25, c.ym + 9), v2(c.xm + 24, c.ym - 5)}, 1.5f, .28f); }
    for (int i = 0; i < 5; i++) { float x = 3 + 4.6f * i; L({v2(x, c.ym + c.hu + 1.5f), v2(x + .5f, c.ym + c.hu + 6 - .4f * i)}, .55f, .28f * g); } }
  if (q == HOMEM) for (int i = 0; i < 2; i++) { float y = 36 + 9 * i; L({v2(0, y - 1), v2(14, y), v2(30, y - .5f)}, 1.1f, .16f); }
  return c; }
const Cara& cara(Quem q) { static const std::array<Cara, N_PESSOAS> T = [] { std::array<Cara, N_PESSOAS> t; for (int i = 0; i < N_PESSOAS; i++) t[i] = monta((Quem)i); return t; }(); return T[q]; }

// ================================================================ escultura
const Curve lipU({{-.4f, .30f}, {0, .45f}, {.18f, .82f}, {.42f, 1}, {.75f, .90f}, {.95f, .70f}, {1.12f, .36f}, {1.45f, .12f}, {2.2f, 0}});
const Curve lipL({{-.4f, .30f}, {0, .48f}, {.18f, .88f}, {.42f, 1}, {.72f, .84f}, {.95f, .48f}, {1.2f, .10f}, {1.6f, -.12f}, {2.4f, 0}});
inline float linhaBoca(const Cara& c, float x) { float s = std::min(fabsf(x) / c.xm, 1.15f), s2 = s * s; return c.ym - .75f * gau(x, 4.0f) + .5f * gau(fabsf(x) - 8.5f, 4) + c.canto * s2 * s2 - .4f * s2; }
inline float altU(const Cara& c, float ax) { float s = std::min(ax / c.xm, 1.f); return c.hu * powf(1 - s * s, .60f + .75f * s) * (1 - .24f * gau(ax, 2.4f) + .13f * gau(ax - 5.4f, 2.8f)) + .15f; }
inline float altL(const Cara& c, float ax) { float s = std::min(ax / (c.xm - 1), 1.f); return c.hl * powf(1 - s * s, .60f + .75f * s) * (1 - .05f * gau(ax, 2.5f)) + .15f; }
inline float palU(const Cara& c, float s) { float k = clampf(s, -1, 1), q = 1 - powf(fabsf(k + .10f * (1 - k * k)), 2.1f); return c.hU * powf(std::max(q, 0.f), .80f) + c.tilt * k; } // s: -1 nariz .. +1 tempora
inline float palL(const Cara& c, float s) { float k = clampf(s, -1, 1), q = 1 - powf(fabsf(k - .14f * (1 - k * k)), 2.25f); return -c.hL * powf(std::max(q, 0.f), .86f) + c.tilt * k; }
inline float distLinha(const Sulco& s, float2 p, float& u) { float best = 1e9; u = 0; int n = (int)s.p.size(); for (int i = 0; i + 1 < n; i++) { float2 a = s.p[i], ab = s.p[i + 1] - a, ap = p - a; float t = clampf(simd::dot(ap, ab) / simd::dot(ab, ab), 0, 1); float d = simd::length_squared(ap - ab * t); if (d < best) { best = d; u = (i + t) / (n - 1); } } return sqrtf(best); }
float cranioF(const Cara& c, float3 p) { float d = ellN(p, v3(0, c.topo - 83, 12), v3(c.cranio - 9, 78, 73), 2.1f); d = smin(d, ellN(p, v3(0, c.topo - 83.5f, -20), v3(c.cranio, 80, 74), 2.05f), 34); return smin(d, ell(p, v3(0, 13, -38), v3(c.cranio - 20, 42, 51)), 26); }
float faceF(const Cara& c, float3 p) { float y = clampf(p.y, c.yc + 1, 45), u = 1 - y / c.yc, ax = fabsf(p.x), cz = cC(u), F = c.cF(y) - cz, B = cB(u), W = c.cW(y); float a = ax / W, b = p.z - cz; b = b > 0 ? b / F : -b / B; float n = 2.0f + .30f * smooth(.75f, 1.15f, u) + (c.gonio > .8f ? .15f : 0) * (1 - smooth(.2f, .5f, u)); float s = powf(powf(a, n) + powf(b, n), 1 / n), r = sqrtf(p.x * p.x + sq(p.z - cz)); float d = s < 1e-3f ? -W : r * (1 - 1 / s); d = std::max(d, -14.f);
  if (p.y > 14) d += sq(p.y - 14) * .0085f; float base = c.yc + (c.cF(c.yc + 15) - 6 - p.z) * c.decl + .0062f * p.x * p.x; return smax(d, (base - p.y) * .93f, c.redQ); }
// orelha: tubos (helice, anti-helice) sobre uma placa curva com concha, trago e lobulo. Local: u para tras, v para cima, w para fora; altura 60
float orelhaF(const Cara& c, float3 p) { float sx = p.x < 0 ? -1 : 1; float3 q = p - v3(sx * (c.or_.x + 9 * sinf(c.orAng) * c.orH / 60), c.or_.y, c.or_.z); q.x *= sx; float ca = cosf(c.orAng), sa = sinf(c.orAng); float cb = cosf(.17f), sb = sinf(.17f); q = v3(q.x, q.y * cb - q.z * sb, q.y * sb + q.z * cb); // inclina para tras
  float un = -q.z, w = q.x * ca - un * sa, u = un * ca + q.x * sa, v = q.y; float k = 60 / c.orH; u *= k; v *= k; w *= k; // dobradica na frente da orelha: a borda de tras abre
  if (u < -20 || u > 30 || fabsf(v) > 40 || fabsf(w) > 26) return 12;
  struct Fio { std::vector<float4> p; Fio(std::vector<float4> k, int sub) { int n = (int)k.size(); for (int i = 0; i + 1 < n; i++) for (int j = 0; j < sub; j++) { float u = j / (float)sub, u2 = u * u, u3 = u2 * u; float4 a = k[std::max(0, i - 1)], b = k[i], c2 = k[i + 1], d = k[std::min(n - 1, i + 2)]; p.push_back(.5f * (2 * b + (c2 - a) * u + (2 * a - 5 * b + 4 * c2 - d) * u2 + (3 * b - a - 3 * c2 + d) * u3)); } p.push_back(k.back()); } };
  static const Fio H({v4(1, -5, -4, 1.4f), v4(-5, -1, -1, 2.0f), v4(-9.5f, 5, 1.6f, 2.3f), v4(-11.5f, 12, 2.6f, 2.4f), v4(-10, 20, 2.9f, 2.4f), v4(-5, 26, 3.1f, 2.5f), v4(3, 28.6f, 3.4f, 2.6f), v4(11, 26, 3.9f, 2.6f), v4(16, 19.5f, 4.3f, 2.5f), v4(17.4f, 10, 4.4f, 2.4f), v4(15.6f, 0, 4.0f, 2.3f), v4(11.5f, -9, 3.2f, 2.1f), v4(7.5f, -16, 2.0f, 2.0f), v4(4, -20, 1, 2.0f)}, 3), H0({v4(1, -5, -4, 1.4f), v4(-5, -1, -1, 2.0f), v4(-9.5f, 5, 1.6f, 2.3f)}, 2), A({v4(-1, -14.5f, 1.6f, 1.9f), v4(5, -11.5f, 1.6f, 2), v4(8.8f, -4, 1.6f, 2), v4(9.6f, 4, 1.6f, 2), v4(7, 11, 1.4f, 1.9f), v4(2, 19, .8f, 1.6f)}, 2), A2({v4(7, 11, 1.2f, 1.6f), v4(0, 14, .6f, 1.5f), v4(-7, 15, .4f, 1.3f)}, 2);
  auto tubo = [&](const Fio& f) { float d = 1e9; for (size_t i = 0; i + 1 < f.p.size(); i++) d = std::min(d, cone(v3(u, v, w), f.p[i].xyz, f.p[i + 1].xyz, f.p[i].w, f.p[i + 1].w)); return d; };
  float hel = tubo(H), an = tubo(A), a2 = tubo(A2);
  float cu = 3.2f + (v < -4 ? (v + 4) * .16f : 0), ru = 14.6f - (v < 0 ? -v * .20f : 0); float R = sqrtf(sq((u - cu) / std::max(ru, 4.f)) + sq((v - 2.0f) / 26.5f)); float ed = (R - 1) * std::max(ru, 4.f) * .9f; float bow = .5f + .010f * (sq(u - 3) + .35f * v * v) - .5f; float plate = smax(fabsf(w - bow) - 1.15f, ed, 1.5f);
  float d = smin(plate, hel, 1.8f); d = smin(d, smin(an, a2, 2), 2.4f);
  float bowl = ell(v3(u, v, w), v3(-.5f, -4, 1.5f), v3(8.6f, 9.8f, 7.5f)); float back = ell(v3(u, v, w), v3(-.5f, -4, -.5f), v3(11, 12.5f, 9.5f)); d = smin(d, smax(back, w - 1, 2), 2.0f); d = smax(d, -bowl, 2.0f); // concha
  d = smin(d, tubo(H0), 1.6f);                                                      // raiz da helice cruza a concha
  d = smin(d, ell(v3(u, v, w), v3(-9.8f, -6.5f, 1.8f), v3(3.4f, 5.0f, 2.4f)), 2.6f);                 // trago
  d = smin(d, ell(v3(u, v, w), v3(1.5f, -15.0f, 1.8f), v3(4.2f, 2.6f, 2.4f)), 2.2f);                 // antitrago
  float lob = c.idade > .3f ? 1.18f : 1; d = smin(d, ell(v3(u, v, w), v3(-1.5f, -21.5f * (.85f + .15f * lob), .4f), v3(7.0f * lob, 6.8f * lob, 2.7f)), 4.5f); // lobulo
  d = smin(d, ell(v3(u, v, w), v3(-8, -3, -7), v3(6, 17, 9)), 4.5f); return d / k * .9f; }
float pescocoF(const Cara& c, float3 p) { float ax = fabsf(p.x); float3 a = v3(ax, p.y, p.z); float g = c.omb / 185, zc = -20; // pescoco eliptico + trapezio + clavicula + peito
  float t = clampf((-30 - p.y) / (-30 - c.yg), 0, 1.4f), cz = mixf(zc + 4, c.zb, t), rx = c.rn * (1 + .10f * sq(std::max(0.f, t - .55f) / .45f)), rz = c.rn * (.94f + .10f * smooth(.3f, 1, t)); float r = sqrtf(sq(p.x / rx) + sq((p.z - cz) / rz)); float d = r < 1e-3f ? -rz : (r - 1) * sqrtf(p.x * p.x + sq(p.z - cz)) / r; d = smax(d, p.y + 14, 10); d = smax(d, c.yg - 40 - p.y, 20);
  float zf = c.zb + c.rn * 1.04f; float3 ac = a; a.x = sqrtf(p.x * p.x + 80 * g * g); // frente na furcula; x suavizado no meio
  d = smin(d, std::min(cone(a, v3(18 * g, -48, -50), v3(26 * g, c.yg + 44 * g, c.zb - 12), 15 * g, 19 * g), cone(a, v3(26 * g, c.yg + 44 * g, c.zb - 12), v3(78 * g, c.yg - 20 * g, c.zb - 4), 19 * g, 14 * g)), 30 * g);
  a = ac; d = smin(d, ell(p, v3(0, c.yg - 70 * g, c.zb + 6 * g), v3(108 * g, 84 * g, 60 * g)), 26 * g);
  float mu = mixf(.45f, 1, std::min(1.f, c.tend)); d = smin(d, cone(a, v3(54 * g, -34, -20), v3(11 * g, c.yg + 3, zf - 7 * g), 8.0f * g * mu, 4.6f * g * mu), mixf(20, 12, std::min(1.f, c.tend)) * g); // esternocleidomastoideo
  if (c.tend > 0) d = smin(d, cone(a, v3(11 * g, c.yg - 5, zf - 15 * g), v3(76 * g, c.yg - 4, c.zb + 4 * g), 4.6f * g * mu, 5.0f * g * mu), 20 * g); // clavicula
  d = smax(d, -ell(p, v3(0, c.yg + 4, zf + (c.tend > 0 ? 7 : 11) * g), v3(8 * g, 10 * g, 10 * g * mu)), 9 * g);
  if (c.pomo > 0) d = smin(d, ell(p, v3(0, c.yc - 30, cz + rz - 3.5f), v3(7, 12, 6.0f)), 14);
  if (c.tend > 1) { float b = gau(ax - 9 - .06f * (p.y - c.yg), 2.8f) * smooth(c.yg + 2, c.yg + 22, p.y) * (1 - smooth(c.yc - 14, c.yc + 6, p.y)) * smooth(0, 15, p.z); d -= 1.5f * (c.tend - .8f) * b; float an = 0; for (int i = 0; i < 3; i++) an += gau(p.y - (c.yg + 26 + 19 * i) + .010f * ax * ax, 1.4f); d += .8f * (c.tend - 1) * an * smooth(-10, 10, p.z); }
  return d; }
float labios(const Cara& c, float ax, float r) { float s = std::min(ax / c.xm, 1.f); return r > 0 ? lipU(r / altU(c, ax)) * c.tu * powf(1 - s * s, .60f + .4f * s) : lipL(-r / altL(c, ax)) * c.tl * powf(1 - s * s, .60f + .4f * s); }
float campo(const Cara& c, float3 p) {
  float ax = fabsf(p.x); float3 a = v3(ax, p.y, p.z); float d = smin(cranioF(c, p), faceF(c, p), 20);
  if (p.y < 24) { float n = pescocoF(c, p); d = smin(d, n, mixf(mixf(36, 20, smooth(-60, -20, p.z)), 9, smooth(20, 52, p.z))); }
  if (p.z > -30 && p.y > c.yc - 25) {
    const float3 E = c.E;
    d = smin(d, ell(a, c.maca, c.macaR), c.kMaca);                                                    // maca do rosto
    d = smin(d, ell(a, c.queixo, c.queixoR), 13);
    if (c.gonio > 0) { d = smin(d, ell(a, v3(c.W[4] - 9, c.ym + 12, 12), v3(9 + 2 * c.gonio, 17, 20)), 18); if (c.queixoR.x > 18) d += .5f * gau(p.x, 2.6f) * gau(p.y - c.queixo.y, 7) * smooth(60, 75, p.z); }
    if (c.cava > 0) d += 2.6f * c.cava * gau(len((a - v3(c.xm + 20, c.ym + 11, 60)) / v3(11, 15, 22)), 1);
    if (c.papada > 0) { d = smin(d, ell(a, v3(c.W[3] - 13, c.ym - 15, 38), v3(12, 11, 20)), 16); d += 1.3f * c.papada * gau(len((a - v3(c.xm + 7, c.yc + 13, 60)) / v3(5, 8, 16)), 1); d = smin(d, ell(a, v3(0, c.yc + 6, 30), v3(20, 13, 26)), 20); }
    // orbita, arcada e palpebra superior
    float zE = E.z + c.re; d = smax(d, -ell(a, v3(E.x - 4.5f, 4.0f, zE + 13.5f - 2.0f * c.orb), v3(20, 12.5f + 1.2f * c.orb, 12.5f)), 10);
    d = smin(d, ell(a, v3(E.x - 1, 19.5f, zE - 12.5f + 1.2f * c.arco), v3(20, 7.5f, 11.5f)), 13);
    if (c.arco > 0) d = smin(d, ell(a, v3(15, 15.5f, zE - 1.5f), v3(12, 5.5f, 7.5f)), 10);
    d += 1.1f * gau(len((a - v3(62, 14, 36)) / v3(10, 16, 16)), 1);                                       // tempora
    // nariz
    float d0 = d; d = smin(d, cone(a, v3(0, c.nas.x, c.nas.y), v3(0, c.dor.x, c.dor.y), c.nas.z, c.dor.z), 11); d = smin(d, cone(a, v3(0, c.dor.x, c.dor.y), v3(0, c.ponta.x + 3, c.ponta.y - 2.2f), c.dor.z, c.ponta.z * .80f), 9);
    if (p.z > 60 && p.y < 10 && ax < 40) {
      d = smin(d, ell(a, v3(c.asa.x * .50f, mixf(c.dor.x, c.ponta.x, .55f), mixf(c.dor.y, c.ponta.y, .5f) - 8.0f), v3(c.asa.x * .58f, 12, 9)), 11); float n = sph(a, v3(0, c.ponta.x, c.ponta.y), c.ponta.z); n = smin(n, ell(a, v3(3.4f, c.ponta.x - 1.2f, c.ponta.y + .3f), v3(4.7f, 4.9f, 5.4f) * (c.ponta.z / 7.5f)), 4.5f); // ponta com dois domos
      n = smin(n, ell(a, c.asa, c.asaR), 9); n = smin(n, ell(a, v3(0, c.yn + 2.8f, c.ponta.y - 4.0f), v3(2.7f, 3.2f, 7.5f)), 3.4f); d = smin(d, n, 6);
      d += .30f * gau(ell(a, c.asa, c.asaR) - .5f, 1.1f) * smooth(c.asa.x - 5, c.asa.x - 1, ax) * smooth(-8, 3, c.asa.y + 5 - p.y + 3) * smooth(c.asa.z + 9, c.asa.z + 2, p.z) * .8f;     // sulco da asa
      float3 nq = v3(ax - (c.asa.x * .56f), p.y - (c.yn + .4f), p.z - (c.ponta.y - 5.0f)); nq = v3(nq.x * .93f + nq.z * .36f, nq.y, nq.z * .93f - nq.x * .36f); d = smax(d, -ell(nq, v3(0, 0, 0), v3(c.narina, c.narina * 1.35f, c.narina * 1.75f)), 1.5f);
    }
    // sulco nasolabial: do alto da asa ate fora do canto da boca, com volume do lado da bochecha
    if (p.z > 40 && ax < 60 && p.y < -20) { float2 q = v2(ax, p.y), A = v2(c.asa.x + c.asaR.x - .5f, c.asa.y + 5), B = v2(c.xm * .72f + 11, mixf(c.yn, c.ym, .52f)), C = v2(c.xm + 8.0f, c.ym - 3); float best = 1e9, bs = 0, bu = 0; for (int i = 0; i < 2; i++) { float2 s = i ? B : A, e = (i ? C : B) - s; float t = clampf(simd::dot(q - s, e) / simd::dot(e, e), 0, 1); float2 o = q - s - e * t; float l = len(o); if (l < best) { best = l; bs = (e.x * o.y - e.y * o.x) > 0 ? l : -l; bu = (i + t) * .5f; } }
      float w = c.nlab * smooth(-.02f, .12f, bu) * (1 - smooth(.72f, 1.0f, bu)); d += w * (1.35f * gau(bs, 1.7f) - 1.5f * gau(bs - 6, 4.2f)); }
    d = smin(d, ell(a, v3(0, c.ym + 3, c.zm - 21), v3(c.xm + 3, 19, 21.5f)), 12); // arcada: volume da boca
    // filtro e labios
    if (p.z > 55 && ax < c.xm + 14 && p.y > c.ym - 24 && p.y < c.yn + 2) { float hu0 = c.ym + c.hu * .9f; float win = smooth(hu0 - 1.5f, hu0 + 2, p.y) * (1 - smooth(c.yn - 4, c.yn + 1, p.y)); d += win * (.60f * gau(ax, 2.6f) - .32f * gau(ax - 5.4f, 2.4f)) * (1 - .4f * c.idade);
      float r = p.y - linhaBoca(c, p.x); d -= labios(c, ax, r) * .78f; d += 1.2f * gau(len(v2(ax - c.xm - 1.4f, (p.y - c.ym - c.canto) * .8f)), 2.4f) - .5f * gau(len(v2(ax - c.xm - 6.5f, (p.y - c.ym) * .55f)), 3.0f);
      d += .22f * gau(r - altU(c, ax) - .9f, .7f) * smooth(c.xm, c.xm - 6, ax) * (r > 0) * -1.f;           // filete claro acima do labio
      float cav = ell(a, v3(0, c.ym - .5f, c.zm - 20), v3(c.xm + 1.5f, 15, 19)); float s = std::min(ax / c.xm, 1.f); float sl = std::max(fabsf(r) - .55f * sqrtf(1 - s * s), std::max(ax - c.xm, c.zm - 17 - p.z)); d = smax(d, -std::min(cav, sl), .9f); }
    // palpebras
    float3 e = a - E; float re = len(e), RL = c.re + 1.9f; if (re < 34 && p.z > 45) { float s = e.x / c.ew, as = fabsf(s); d = smin(d, smax(re - RL, (as - 1.6f) * c.ew, 3), 3.4f);
      float yu = palU(c, s), yl = palL(c, s), cr = yu + c.prega - .7f * s * s; float faixa = smooth(1.28f, .8f, as);
      if (c.capuz > 0) d = smin(d, ell(e, v3(2.0f, c.hU + c.prega + 3.6f - 1.2f * c.capuz, c.re - 4.8f), v3(12.0f, 5.0f, 5.2f)), 9); 
      if (c.bolsa > 0) d = smin(d, ell(e, v3(-1, -c.hL - 6.5f, c.re - 4.6f), v3(12, 4.2f, 4.0f)), 4.5f);
      if (e.z > 0) { d += .95f * gau(e.y - cr, .8f) * faixa - .55f * gau(e.y - cr - 2.6f, 1.6f) * faixa; d += .45f * gau(e.y - (yl - 4.4f - .7f * s), 1.1f) * smooth(1.2f, .5f, as) - .30f * gau(e.y - (yl - 2.2f), 1.1f) * smooth(1.1f, .6f, as); }
      float open = std::max(std::max(e.y - yu, yl - e.y), (as - 1) * c.ew); if (e.z > 0) d = smax(d, -open, .85f); d = smax(d, -(re - c.re - .12f), .3f);
      d = smin(d, ell(e, v3(-c.ew + 2.1f, -c.tilt - .3f, sqrtf(sq(c.re) - sq(c.ew - 2.1f)) - .8f), v3(3.0f, 2.2f, 2.6f)), 1.0f); } // caruncula
    if (!c.rugas.empty() && fabsf(d) < 6 && p.z > 15) { float f = 1 - smooth(3, 6, fabsf(d)); float2 q = v2(ax + .5f * vn(p * .13f), p.y + .7f * vn(v3(p.x * .09f + 5, p.y * .09f, 3))); for (auto& s : c.rugas) { if (q.x < s.lo.x || q.y < s.lo.y || q.x > s.hi.x || q.y > s.hi.y) continue; float u, l = distLinha(s, q, u); float t = smooth(0, .18f, u) * (1 - smooth(.8f, 1, u)); if (s.p[0].x <= 0) t = 1 - smooth(.8f, 1, u); d += f * t * s.prof * (gau(l, s.larg) - .42f * gau(l - 2.6f * s.larg, 1.3f * s.larg)); } }
  }
  if (ax > 50 && p.y > c.or_.y - 48 && p.y < c.or_.y + 45 && p.z > -55 && p.z < 32) d = smin(d, orelhaF(c, p), 4);
  return d; }

// ================================================================ expressao
struct Mov { Expressao e; float bU[2], bL[2], jaw, aberto; float3 olhar; simd::quatf pq; bool pesc; float k; };
const float ESCALA[N_PESSOAS] = {1.18f, 1.20f, 1.09f, 1.07f, 1.12f, 1.09f}; // cabeca maior em torno do alto do cranio; a base do pescoco fica em escala 1
inline float rampa(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); const float r = .22f, s = 1 / (1 - r); return t < r ? s * t * t / (2 * r) : t > 1 - r ? 1 - s * sq(1 - t) / (2 * r) : s * (t - r / 2); } // entrada e saida suaves, meio reto: comprime menos que smoothstep
inline float3 centroEsc(float topo) { return v3(0, topo, -20); }
inline float3 escala(float3 p, float topo, float k) { float3 c = centroEsc(topo); return c + (p - c) * k; }
inline float3 pivo(Quem q) { return v3(0, q <= MENINO ? -66 : -72, -22); }
M4 giroDe(const Pose& p) { return mRy(p.giro) * mRx(-p.inclina) * mRz(-p.tomba); }
Mov movDe(Quem q, const Pose& p) { Mov m; m.k = ESCALA[q]; m.e = p.e; Expressao& e = m.e; float* f = (float*)&e; for (int i = 0; i < 14; i++) f[i] = clampf(f[i], 0, 1.3f); e.piscaE = std::min(e.piscaE, 1.f); e.piscaD = std::min(e.piscaD, 1.f); m.jaw = e.boca * .30f; m.aberto = e.boca;
  m.olhar = v3(sinf(e.olharX) * cosf(e.olharY), sinf(e.olharY), cosf(e.olharX) * cosf(e.olharY)); M4 r = simd_transpose(giroDe(p)); m.pq = simd::quatf(r); if (m.pq.vector.w < 0) m.pq = simd::quatf(-m.pq.vector); m.pesc = m.pq.vector.w < .999999f; return m; }
inline float cornea(float cosg, float re) { float a = acosf(clampf(cosg, -1, 1)); return .072f * re * (1 - smooth(.24f, .60f, a)); }
float3 deforma(const Cara& c, float3 p, const Mov& m, const float3 pv) {
  const Expressao& x = m.e; float sx = p.x < 0 ? -1.f : 1.f, ax = fabsf(p.x); float3 a = v3(ax, p.y, p.z), o = a; int lado = p.x < 0; float as = lado ? .93f : 1.07f; // leve assimetria viva
  if (p.z > 5 && p.y > c.yc - 45) {
  float sor = x.sorriso * as, boch = clampf(x.bochecha + .45f * x.sorriso, 0, 1.3f) * (lado ? .97f : 1.03f), pis = lado ? x.piscaD : x.piscaE, esc = c.xm / 25.5f, front = smooth(38, 70, p.z);
  // palpebras: giram em torno do eixo horizontal do globo, coladas nele
  float3 e = a - c.E; float re = len(e), RL = c.re + 1.9f, ew = c.ew;
  if (re < c.re + 19 && e.z > -6) { float s = e.x / ew, cs = clampf(s, -1, 1), rx = sqrtf(std::max(20.f, RL * RL - sq(cs * ew * .95f))), au = asinf(clampf(palU(c, cs) / rx, -1, 1)), al = asinf(clampf(palL(c, cs) / rx, -1, 1)), g = (au - al) / asinf(clampf((c.hU + c.hL) / RL, .1f, 1)); // g: 1 no meio, 0 nos cantos
    float gs = g * std::min(1.f, (c.hU + c.hL) / RL / .82f), r = sqrtf(e.y * e.y + e.z * e.z), an = atan2f(e.y, e.z), oy = x.olharY; float meet = al + (.13f + .22f * std::min(boch, 1.f)) * (au - al);
    float tu = au + g * ((oy < 0 ? .80f : .55f) * oy + .16f * x.arregala) - gs * (.13f * boch + x.franze * (.10f - .07f * cs) + .05f * x.cantoDesce + .05f * x.sobrTriste * (cs > 0) * cs), tl = al + g * ((oy < 0 ? .30f : .15f) * oy - .05f * x.arregala) + gs * (.23f * boch + .10f * x.franze); tl = std::min(tl, mixf(al, au, .55f)); tu = std::max(tu, tl + .10f * (au - al)); tu = mixf(tu, meet, pis); tl = mixf(tl, meet, pis);
    float ld = 1 - smooth(1.0f, 1.45f, fabsf(s)), dep = 1 - smooth(RL + 1.5f, c.re + 18, re), mid = .5f * (au + al), w, dl; if (an > mid) { float t = (an - au) / .95f; w = 1 - smooth(.10f, .85f, t); dl = tu - au; } else { float t = (al - an) / .85f; w = 1 - smooth(.05f, .9f, t); dl = tl - al; }
    w *= ld * dep; float an2 = an + w * dl, cl = clampf(-dl / std::max(.05f, au - al), 0, 1) * (an > mid); float3 q = v3(e.x, r * sinf(an2), r * cosf(an2)); float rr = len(q); if (an > mid && rr > RL) rr = mixf(rr, RL + (rr - RL) * .35f, w * cl * smooth(RL + 5, RL, rr));
    float3 gz = m.olhar; if (lado) gz.x = -gz.x; rr += cornea(dot3(norm(q), gz), c.re) * smooth(0, .5f, w) * .95f; o = c.E + norm(q) * rr; }
  float3 dd = v3(0, 0, 0); float id = c.idade;
  // sobrancelhas e testa
  if (p.y > -14) { float ys = 19, g = gau(p.y - ys, p.y > ys ? 13 : 8.5f) * front * (1 - smooth(48, 66, ax)), dentro = gau(ax - 9, 11), fora = smooth(18, 44, ax);
    dd += v3(0, 6.2f, .5f) * (g * x.sobeSobr * (.75f + .25f * gau(ax - 32, 16))); dd += v3(-3.4f * dentro * smooth(1, 6, ax), -6.0f * (.40f + .80f * dentro), 1.8f * dentro) * (g * x.franze); dd += v3(-1.6f * dentro * smooth(1, 6, ax), 6.0f * gau(ax - 8, 11) - 2.0f * fora, .6f * dentro) * (g * x.sobrTriste); dd.y += 1.2f * g * (.6f * x.sorriso * (1 - x.franze)) - 1.0f * g * x.bochecha;
    float tz = 0; if (p.y > 24 && p.y < 64) { float k = x.sobeSobr * (.30f + .75f * id) + x.sobrTriste * gau(ax, 17) * (.45f + .6f * id), y = p.y + .8f * sinf(ax * .13f) - .0018f * ax * ax; float ph = (y - 31) / 7.6f; tz -= .85f * k * (gau((ph - roundf(ph)) * 7.6f, 1.15f) - .28f) * smooth(24, 30, p.y) * (1 - smooth(50, 60, p.y)) * (1 - smooth(30, 50, ax)); }
    if (p.y > 2 && p.y < 36 && ax < 20) { float k = (x.franze + .35f * x.sobrTriste) * smooth(3, 12, p.y) * (1 - smooth(23, 34, p.y)); tz -= k * (1.7f * gau(ax - 5.4f - .06f * (p.y - 10), 1.1f) - 1.0f * gau(ax - 10, 2.8f) - .7f * gau(ax, 2.2f)); } if (p.y < 14) tz -= .7f * x.franze * gau(p.y - 3.5f, 1.2f) * gau(ax, 8); dd.z += tz * front; }
  if (boch > .05f && ax > c.E.x + 6 && p.y > -30 && p.y < 26 && p.z > 20) { float ex = c.E.x + ew + 2; float2 v = v2(ax - ex + 6, p.y - 1); float l = len(v), an = atan2f(v.y, v.x); float k = an / .42f; float t = gau((k - roundf(k)) * .42f * l, 1.0f) * smooth(7, 11, l) * (1 - smooth(16, 26, l)) * (1 - smooth(.7f, 1.15f, fabsf(an))); dd -= norm(v3(a.x, 0, a.z)) * (t * boch * (.05f + .85f * id)); } // pes de galinha
  // boca
  float ym = linhaBoca(c, p.x), r = p.y - ym, cc = ax < c.xm ? powf(1 - sq(ax / c.xm), .56f + .07f * std::min(1.f, x.boca * 2.5f) + .63f * std::min(1.f, x.boca * 1.6f) * std::min(1.f, sor)) : 0; bool baixo = r < 0; float O = m.aberto, nr = gau(r, 9 * esc) * front, z1 = smooth(c.zm - 32, c.zm - 14, p.z);
  { float sep = std::max(O * 8, x.dentes * 3); float cl = 1 - smooth(0, 1, sep); if (ax < c.xm + 1 && p.z > c.zm - 22) { float k = cl * .56f * cc * gau(r, 3.5f); dd.y += baixo ? k : -k; } }
  float wjaw = 0; { float puxa = 1 - .60f * std::min(1.f, sor), larg = smooth(c.xm - 15, c.xm + 1, ax), bs = .42f * puxa * smooth(20, 60, p.z) * larg; float wj = baixo ? (cc + (1 - cc) * (bs + (1 - bs) * smooth(0, mixf(20, 42, smooth(c.xm - 4, 55, ax)), -r))) * smooth(7, mixf(58, 36, smooth(4, 26, -r)), p.z) : (1 - cc) * .42f * puxa * smooth(20 * esc, 0, r) * smooth(20, 60, p.z) * larg; wj *= smooth(c.yc - 32, c.yc + 6, p.y + .35f * std::max(0.f, p.z - 45)); float A = m.jaw * wj; wjaw = A; if (A > 0) { float3 h = v3(0, -16, 2), q = o - h; float cA = cosf(A), sA = sinf(A); dd += v3(q.x, q.y * cA - q.z * sA, q.y * sA + q.z * cA) - q; } }
  float perto = gau(len(v2(std::max(0.f, ax - c.xm * .55f), r)), 13 * esc) * front; dd.x -= ax * .24f * O * (1 - .85f * std::min(1.f, sor)) * perto; dd.z += 1.4f * O * (1 - std::min(1.f, sor)) * gau(ax, 12) * nr; if (!baixo) dd.y += (2.4f * O * (1 - .9f * std::min(1.f, sor))) * cc * nr;
  if (O > 0 && p.y < c.yn + 25) dd.x -= smooth(20, 55, p.z) * smooth(c.yn + 25, c.yn - 5, p.y) * 2.2f * O * gau(len(v2(ax - c.xm - 14, p.y - c.ym + 8)), 13) * (1 - .8f * std::min(1.f, sor)); // bochechas esticam para dentro
  if (sor > 0) { float g = gau(len((a - v3(c.xm + 1, c.ym + 1, c.zm - 6)) * v3(1, 1, .7f)), 12.5f * esc); { float g2 = gau(len((a - v3(c.xm + 2, c.ym + 1, c.zm - 6)) * v3(1, .85f, .7f)), 9.5f * esc); dd += v3(6.0f * g, 9.8f * g2, -4.6f * g) * (sor * esc); } dd.y -= sor * cc * nr * (baixo ? -.12f * std::min(-r, c.hl) : .18f * std::min(r, c.hu) - .8f * gau(ax, 5)) * z1; dd.x += (1 - g) * nr * ax * .11f * sor; dd.z -= nr * (1 - g) * 1.5f * sor * gau(ax, 14); if (r > 0) dd.y += .8f * sor * cc * nr; }
  if (boch > 0) { float ck = gau(len((a - v3(c.maca.x - 2, c.maca.y + 4, 66)) * v3(.95f, 1.1f, .8f)), 13); dd += v3(1.4f, 4.4f, 4.0f) * (ck * boch); float bg = gau(e.y + c.hL + 5.5f, 2.6f) * gau(e.x, 11); if (p.z > 58) dd.z += .9f * boch * bg; dd -= norm(v3(a.x * .5f, 0, a.z)) * (id * .5f * boch * gau(e.y + c.hL + 9.5f - .03f * e.x * e.x, .9f) * gau(e.x, 12) * (p.z > 58)); }
  { float nk = std::max(sor, .55f * x.dentes) + .25f * x.bochecha; if (nk > 0 && p.y < -18 && p.z > 40) { float2 A = v2(c.asa.x + c.asaR.x, c.asa.y + 5), B = v2(c.xm + 7.5f, c.ym + 5), v = B - A, w = v2(ax, p.y) - A; float t = clampf(simd::dot(w, v) / simd::dot(v, v), 0, 1); float2 u = w - v * t; float s = v.x * u.y - v.y * u.x > 0 ? len(u) : -len(u); float k = nk * smooth(0, .25f, t) * (1 - smooth(.5f, 1.0f, t)) * front; dd.z += k * (-(.70f + .50f * id) * gau(s, 3.0f) + 1.5f * gau(s - 7, 4.8f)); dd.x += k * .8f * gau(s - 5, 4); } dd.x += 1.3f * sor * gau(len(a - v3(c.asa.x + 2, c.asa.y, c.asa.z)), 6); }
  if (x.dentes > 0) { float D = x.dentes, k = powf(std::max(0.f, 1 - sq(ax / (c.xm + .3f))), .95f) * front * (p.z > c.zm - 22); if (baixo) dd.y -= 2.6f * D * k * gau(r, 9 * esc) * (1 - .55f * O); else { dd.y += 2.7f * D * k * gau(r, 10 * esc); dd.z += .5f * D * k * gau(r - 12, 6); } }
  if (x.cantoDesce > 0) { float K = x.cantoDesce, g = gau(len((a - v3(c.xm + 1, c.ym, c.zm - 6)) * v3(1, 1, .7f)), 9.5f * esc); dd += v3(.8f, -4.6f, -.6f) * (g * K); dd.y += 1.7f * K * gau(ax, 11) * nr; float q = gau(len((a - v3(0, c.ym - 19, c.zm - 2)) * v3(.75f, 1, .4f)), 7); dd += v3(0, 1.8f, 1.0f) * (q * K); dd.z += K * q * .35f * (gau(vn(p * .33f), .3f) - .5f); if (baixo) dd.z += 1.0f * K * cc * nr; }
  if (x.bico > 0) { float K = x.bico; float g = gau(len(v2(std::max(0.f, ax - c.xm * .7f), r)), 10 * esc) * front; dd.x -= ax * .26f * K * g; dd.z += 4.6f * K * gau(ax, 13) * gau(r, 9) * front; dd.y += (baixo ? -.6f : .8f) * K * cc * nr; }
  if (x.aperta > 0) { float K = x.aperta, h = r > 0 ? altU(c, ax) : altL(c, ax), t = fabsf(r) / std::max(h, 1.f); float g = cc * gau(t, .8f) * z1; dd.y -= (baixo ? -1 : 1) * K * g * std::min(fabsf(r), h) * .34f; dd.z -= 1.7f * K * g; dd.z += .9f * K * gau(len(v2(ax - c.xm - 4, r)), 4.5f) * front; dd.x -= .05f * ax * K * nr; }
  o += dd;
  // arcada dentaria: os labios escorregam por cima dos dentes
  if (p.z > c.zm - 24 && ax < c.xm + 16 && fabsf(r) < 17 && (sor > 0 || x.dentes > 0 || O > 0)) { float A = c.xm * .82f + 2.6f, D = 21.5f + 2.6f, z0 = c.zm - 5.6f - 21.5f; const float3 hj = v3(0, -16, 2); float cA = 1, sA = 0; z0 -= 1.6f * cc * baixo * std::min(1.f, O * 5); if (wjaw > 0) { cA = cosf(wjaw); sA = sinf(wjaw); float3 q = o - hj; o = hj + v3(q.x, q.y * cA + q.z * sA, -q.y * sA + q.z * cA); } float dz = o.z - z0; if (dz > 0) { float k = sqrtf(sq(o.x / A) + sq(dz / D)); float lim = 1.02f + .09f * smooth(c.zm - 8, c.zm, p.z); if (k < lim && k > .5f) { float u = lim / k; u = 1 + (u - 1) * smooth(17, 11, fabsf(r)) * smooth(c.zm - 15, c.zm - 8, p.z) * smooth(c.xm + 8, c.xm + 1, ax); o.x *= u; o.z = z0 + dz * u; } } if (sA > 0) { float3 q = o - hj; o = hj + v3(q.x, q.y * cA - q.z * sA, q.y * sA + q.z * cA); } }
  o.x *= sx; } else o = p;
  { // pescoco: de cima (cabeca escalada e girada) ate a base (parada e em escala 1 no corpo)
    float h = p.y + std::max(0.f, p.z - 15) * .9f, w = smooth(-44, c.yg + 14, h), topoW = c.yc - c.yg < 60 ? c.yc + 38 : c.yc + 22, we = rampa(topoW + 16 * smooth(-10, -45, p.z), c.yg + 14, h);
    if (w > 0 || we > 0) { float3 s = escala(o, c.topo, m.k); s += (o - s) * we; float3 pe = escala(pv, c.topo, m.k), r = s - pe; if (m.pesc) { simd::float4 v = m.pq.vector * w; v.w += 1 - w; r = simd_act(simd::quatf(simd::normalize(v)), r); } float3 b = centroEsc(c.topo); o = b + (r + pe - b) / m.k; } }
  return o; }

// ================================================================ malha: surface nets esparso em grade retilinea, simetrico em x
std::vector<float> eixo(float lo, float hi, const std::function<float(float)>& h) { std::vector<float> v; float x = lo; while (x < hi) { v.push_back(x); x += h(x); } v.push_back(hi); return v; }
struct Soup { std::vector<float3> P; std::vector<uint32_t> idx; };
template <class F> Soup surfaceNets(const F& f, const std::vector<float>& X, const std::vector<float>& Y, const std::vector<float>& Z) { // X simetrico em torno de 0
  int nx = (int)X.size(), ny = (int)Y.size(), nz = (int)Z.size(); std::vector<float> D((size_t)nx * ny * nz); auto at = [&](int i, int j, int k) { return (size_t)k * nx * ny + (size_t)j * nx + i; }; const int S = 6; int hx = nx / 2; // metade x <= 0
  int by = (ny + S - 1) / S, bz = (nz + S - 1) / S; parallelFor(by * bz, [&](int b) { int j0 = (b % by) * S, k0 = (b / by) * S, j1 = std::min(ny, j0 + S), k1 = std::min(nz, k0 + S); for (int i0 = 0; i0 <= hx; i0 += S) { int i1 = std::min(hx + 1, i0 + S); float3 lo = v3(X[i0], Y[j0], Z[k0]), hi = v3(X[std::min(i1, nx - 1)], Y[std::min(j1, ny - 1)], Z[std::min(k1, nz - 1)]); float v = f((lo + hi) * .5f); bool longe = fabsf(v) > len(hi - lo) * .5f * 1.35f + 2.5f;
      for (int k = k0; k < k1; k++) for (int j = j0; j < j1; j++) for (int i = i0; i < i1; i++) { float d = longe ? v : f(v3(X[i], Y[j], Z[k])); D[at(i, j, k)] = d; D[at(nx - 1 - i, j, k)] = d; } } });
  std::vector<int> id((size_t)nx * ny * nz, -1); Soup s;
  for (int k = 0; k + 1 < nz; k++) for (int j = 0; j + 1 < ny; j++) for (int i = 0; i + 1 < nx; i++) { size_t o = at(i, j, k); const float* q = &D[o]; bool n0 = q[0] < 0; if ((q[1] < 0) == n0 && (q[nx] < 0) == n0 && (q[nx + 1] < 0) == n0) { const float* w = q + (size_t)nx * ny; if ((w[0] < 0) == n0 && (w[1] < 0) == n0 && (w[nx] < 0) == n0 && (w[nx + 1] < 0) == n0) continue; }
    float d[8]; for (int c = 0; c < 8; c++) d[c] = D[at(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))]; float3 a = v3(0, 0, 0); int n = 0; auto pt = [&](int c) { return v3(X[i + (c & 1)], Y[j + (c >> 1 & 1)], Z[k + (c >> 2)]); };
    for (int c = 0; c < 8; c++) for (int b = 1; b < 8; b <<= 1) if (!(c & b) && (d[c] < 0) != (d[c | b] < 0)) { a += lerp3(pt(c), pt(c | b), d[c] / (d[c] - d[c | b])); n++; } id[o] = (int)s.P.size(); s.P.push_back(a / (float)n); }
  auto quad = [&](int a, int b, int c, int d, bool fl) { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (fl) std::swap(b, d); if (len(s.P[a] - s.P[c]) < len(s.P[b] - s.P[d])) { uint32_t t[6] = {(uint32_t)a, (uint32_t)b, (uint32_t)c, (uint32_t)a, (uint32_t)c, (uint32_t)d}; s.idx.insert(s.idx.end(), t, t + 6); } else { uint32_t t[6] = {(uint32_t)b, (uint32_t)c, (uint32_t)d, (uint32_t)b, (uint32_t)d, (uint32_t)a}; s.idx.insert(s.idx.end(), t, t + 6); } };
  for (int k = 1; k + 1 < nz; k++) for (int j = 1; j + 1 < ny; j++) for (int i = 1; i + 1 < nx; i++) { if (id[at(i, j, k)] < 0) continue; bool a = D[at(i, j, k)] < 0;
    if (a != (D[at(i + 1, j, k)] < 0)) quad(id[at(i, j - 1, k - 1)], id[at(i, j, k - 1)], id[at(i, j, k)], id[at(i, j - 1, k)], !a);
    if (a != (D[at(i, j + 1, k)] < 0)) quad(id[at(i - 1, j, k - 1)], id[at(i - 1, j, k)], id[at(i, j, k)], id[at(i, j, k - 1)], !a);
    if (a != (D[at(i, j, k + 1)] < 0)) quad(id[at(i - 1, j - 1, k)], id[at(i, j - 1, k)], id[at(i, j, k)], id[at(i - 1, j, k)], !a); }
  parallelFor((int)s.P.size(), [&](int i) { for (int it = 0; it < 3; it++) { float3 p = s.P[i]; float e = .15f, d = f(p); float3 g = v3(f(p + v3(e, 0, 0)) - f(p - v3(e, 0, 0)), f(p + v3(0, e, 0)) - f(p - v3(0, e, 0)), f(p + v3(0, 0, e)) - f(p - v3(0, 0, e))) / (2 * e); float g2 = dot3(g, g); if (g2 < .05f) break; float3 st = g * (d / g2); float l = len(st); if (l > .25f) st *= .25f / l; s.P[i] = p - st; } }, 512);
  return s; }
void adjacency(size_t nv, const std::vector<uint32_t>& idx, std::vector<uint32_t>& off, std::vector<uint32_t>& adj) { off.assign(nv + 1, 0); for (auto i : idx) off[i + 1]++; for (size_t i = 0; i < nv; i++) off[i + 1] += off[i]; adj.resize(idx.size()); auto c = off; for (size_t i = 0; i < idx.size(); i++) adj[c[idx[i]]++] = (uint32_t)(i / 3); }
void normais(const std::vector<float3>& P, const std::vector<uint32_t>& idx, const std::vector<uint32_t>& off, const std::vector<uint32_t>& adj, std::vector<float3>& N) { size_t nt = idx.size() / 3; std::vector<float3> F(nt); parallelFor((int)nt, [&](int t) { F[t] = cross3(P[idx[3 * t + 1]] - P[idx[3 * t]], P[idx[3 * t + 2]] - P[idx[3 * t]]); }, 8192); N.resize(P.size()); parallelFor((int)P.size(), [&](int i) { float3 n = v3(0, 0, 0); for (uint32_t k = off[i]; k < off[i + 1]; k++) n += F[adj[k]]; N[i] = norm(n); }, 4096); }

struct Dados { Quem q; Mesh m; std::vector<uint32_t> off, adj; int gPele, gOlho, gCima, gBaixo; };
std::vector<Dados> BANCO;
// paleta e pele
struct Tom { float3 pele, lab; float verm, sarda, mancha, barba; float3 irisF, irisD; float amarelo; };
const Tom TOM[N_PESSOAS] = {
  {v3(0.856f, 0.500f, 0.377f), v3(.52f, .170f, .135f), 1.2f, .95f, 0, 0, v3(.070f, .085f, .065f), v3(.21f, .20f, .125f), .0f},
  {v3(0.835f, 0.475f, 0.350f), v3(.50f, .165f, .125f), 1.1f, 1.0f, 0, 0, v3(.060f, .080f, .080f), v3(.18f, .19f, .15f), .0f},
  {v3(0.813f, 0.456f, 0.336f), v3(.46f, .125f, .105f), .9f, .75f, .1f, 0, v3(.058f, .080f, .045f), v3(.21f, .185f, .080f), .02f},
  {v3(0.749f, 0.403f, 0.281f), v3(.42f, .150f, .110f), .62f, .30f, .15f, 1, v3(.045f, .045f, .026f), v3(.17f, .110f, .045f), .05f},
  {v3(0.802f, 0.461f, 0.340f), v3(.43f, .150f, .120f), .9f, .25f, 1, 0, v3(.070f, .095f, .100f), v3(.17f, .17f, .13f), .15f},
  {v3(0.738f, 0.398f, 0.285f), v3(.40f, .150f, .115f), .85f, .20f, 1, .25f, v3(.060f, .075f, .075f), v3(.15f, .13f, .09f), .25f}};
void dente(Mesh& m, float3 c, float3 r, float yaw, uint32_t mat, bool sup) { Mesh k; k.grid(18, 14, mat, [&](float u, float v) { float a = u * 2 * PI, b = v * PI; auto pw = [](float x, float e) { return copysignf(powf(fabsf(x), e), x); }; float3 q = v3(pw(sinf(b), .60f) * pw(cosf(a), .66f) * r.x, pw(cosf(b), .55f) * r.y, -pw(sinf(b), .55f) * pw(sinf(a), .8f) * r.z); float g = (sup ? q.y : -q.y) / r.y; q.x *= 1 - .10f * std::max(0.f, g); q.z *= 1 + .15f * g; q.z += .10f * r.z * (1 - g * g); return q; }, true); m.append(k, mT(c) * mRy(yaw)); }
}  // namespace

float cabecaSdf(Quem q, float3 p) { return campo(cara(q), p); }
float3 cabecaDeforma(Quem q, const Pose& p, float3 mm) { thread_local Pose P0; thread_local Quem Q0 = N_PESSOAS; thread_local Mov M; if (Q0 != q || memcmp(&P0, &p, sizeof(Pose))) { P0 = p; Q0 = q; M = movDe(q, p); } return deforma(cara(q), mm, M, pivo(q)); }
M4 cabecaMatriz(Quem q, const Pose& p) { const float tp = cara(q).topo, k = ESCALA[q]; float3 pv = escala(pivo(q), tp, k) * .001f, ce = centroEsc(tp) * (.001f * (1 - k)); return mT(medidas(q).cabeca + pv + v3(0, .0012f * p.respira, .0006f * p.respira)) * giroDe(p) * mT(-pv + ce) * mS(.001f * k); }
Expressao mistura(const Expressao& a, const Expressao& b, float k) { Expressao r; const float *x = (const float*)&a, *y = (const float*)&b; float* z = (float*)&r; for (size_t i = 0; i < sizeof(Expressao) / 4; i++) z[i] = lerpf(x[i], y[i], k); return r; }
Expressao humor(Quem q, Humor h) { Expressao e; bool cr = q <= MENINO, id = q >= VELHA; static const float PB[N_PESSOAS] = {.17f, .14f, .13f, .06f, .05f, .03f}; const float pb = PB[q];
  switch (h) {
  case NEUTRO: e.sorriso = id ? .26f : .24f; e.piscaE = e.piscaD = pb; break;
  case ALEGRE: e.sorriso = .85f; e.dentes = q == VELHA ? .25f : .70f; e.boca = q == MENINO ? .18f : .06f; e.bochecha = id ? .45f : .42f; e.sobeSobr = .25f; e.piscaE = e.piscaD = pb * .6f; if (q == MULHER) { e.dentes = .45f; e.boca = .03f; } break;
  case RINDO: e.sorriso = 1.1f; e.dentes = .60f; e.boca = .62f; e.bochecha = 1; e.piscaE = e.piscaD = id ? .35f : .92f; e.sobeSobr = .35f; break;
  case SURPRESO: e.boca = cr ? .70f : .70f; e.dentes = .15f; e.bico = .25f; e.sobeSobr = 1; e.arregala = 1; e.sobrTriste = .15f; break;
  case BRAVO: e.franze = 1; e.aperta = .55f; e.cantoDesce = .45f; e.bochecha = .1f; if (cr) e.bico = .25f; e.olharY = -.05f; break;
  case TRISTE: e.sobrTriste = 1; e.cantoDesce = .62f; e.franze = .12f; e.aperta = .10f; e.piscaE = e.piscaD = .08f + pb * .6f; e.olharY = -.10f; break;
  case PENSATIVO: e.olharX = .30f; e.olharY = .24f; e.sobeSobr = .30f; e.franze = q == HOMEM ? .55f : .20f; e.aperta = .25f; e.bico = .30f; e.sorriso = id ? .25f : .12f; e.piscaE = e.piscaD = pb * .5f; break; }
  return e; }

void Rosto::init(Scene& s, Quem q) {
  const Cara& c = cara(q); const Tom& T = TOM[q]; Dados D; D.q = q; Material m;
  m.kind = 100; m.base = T.pele * 1.06f; m.rough = q <= MENINO ? .47f : .45f; m.spec = 1.15f; m.sss = .48f; m.sssRadius = v3(.0030f, .00125f, .0007f) * (c.idade > .3f ? .8f : 1); m.p0 = v4(T.sarda, T.mancha, T.barba, c.idade); m.p1 = v4(c.ym, c.xm, c.yn, c.yc); m.trans = v3(0, 0, 0); m.w = q; int mp = s.addMat(m); m.w = 0;
  m = Material(); m.kind = 101; m.rough = .25f; m.spec = 0; m.coat = 2.2f; m.coatRough = .15f; m.sss = .4f; m.sssRadius = v3(.0012f, .0007f, .0005f); m.p0 = v4(T.irisF, c.re * (q <= MENINO ? .475f : q == MULHER ? .465f : .44f)); m.w = q <= MULHER; m.p1 = v4(T.irisD, c.re); m.base = lerp3(v3(.70f, .655f, .62f), v3(.62f, .54f, .46f), T.amarelo); int mo = s.addMat(m); m.w = 0;
  m = Material(); m.kind = 102; m.base = lerp3(v3(.93f, .85f, .72f), v3(.80f, .67f, .48f), T.amarelo * 2); m.p0 = v4(c.xm * .82f, 0, 0, 0); m.rough = .28f; m.sss = .5f; m.sssRadius = v3(.0012f, .0009f, .0006f); m.coat = .45f; m.coatRough = .16f; int md = s.addMat(m); m.kind = 103; m.base = v3(.74f, .27f, .24f); m.rough = .35f; m.sssRadius = v3(.002f, .0007f, .0005f); int mg = s.addMat(m);
  float xf = c.xm + 18, yo = c.or_.y; auto X = eixo(0, c.cranio + 26, [&](float x) { return x < c.E.x + c.ew + 6 ? .56f : x < c.or_.x - 8 ? 1.0f : .80f; }); std::vector<float> X2; for (size_t i = X.size(); i-- > 0;) X2.push_back(-X[i] - .28f); for (float x : X) X2.push_back(x + .28f);
  auto Y = eixo(c.yg - 62, c.topo + 9, [&](float y) { return y < c.yc - 12 ? 2.2f : y < c.ym - 22 ? 1.0f : y < c.ym + 14 ? .50f : y < -16 ? .65f : y < 15 ? .50f : y < 50 ? (c.idade > .3f ? .62f : .95f) : 2.4f; });
  auto Z = eixo(-104, c.ponta.y + c.ponta.z + 4, [&](float z) { return z < -44 ? 2.8f : z < 18 ? .95f : z < 54 ? 1.5f : z < 62 ? .8f : .56f; });
  Soup k = surfaceNets([&](float3 p) { return campo(c, p); }, X2, Y, Z); Mesh& h = D.m; size_t n = k.P.size(); h.P = k.P; h.idx = k.idx; h.mat.assign(k.idx.size() / 3, mp); h.uv.resize(n); h.col.resize(n); adjacency(n, h.idx, D.off, D.adj);
  parallelFor((int)n, [&](int i) { float3 p = k.P[i]; float ax = fabsf(p.x), lip = 0, dentro = 0, red = 0, mol = 0; float3 a = v3(ax, p.y, p.z); h.uv[i] = v2(p.x, p.y);
    if (p.z > 45) { float r = p.y - linhaBoca(c, p.x), t = r > 0 ? r / altU(c, ax) : -r / altL(c, ax); if (p.z > c.zm - 14 && ax < c.xm + 1) lip = (1 - smooth(.80f, 1.12f, t)) * smooth(c.xm + 1, c.xm - 2.5f, ax); float cav = ell(a, v3(0, c.ym - .5f, c.zm - 20), v3(c.xm + 2.3f, 16, 19.8f)); if (cav < 0) dentro = smooth(0, -1.0f, cav);
      float3 nq = v3(ax - (c.asa.x * .56f), p.y - (c.yn + 1.0f), p.z - (c.ponta.y - 5.0f)); nq = v3(nq.x * .93f + nq.z * .36f, nq.y, nq.z * .93f - nq.x * .36f); dentro = std::max(dentro, .85f * smooth(.6f, -1.2f, ell(nq, v3(0, 0, 0), v3(c.narina, c.narina * 1.35f, c.narina * 1.75f)))); }
    red = .95f * gau(len((a - v3(c.maca.x + 1, c.maca.y + (q == MENINO ? -5 : q == MENINA ? 1 : 3), 62)) * v3(.85f, 1.0f, .5f)), 13) + .60f * gau(len(a - v3(0, c.ponta.x, c.ponta.y + 5)), 7.5f) + .30f * gau(len(a - c.asa), 6) + .22f * gau(len(a - v3(0, c.queixo.y, 80)), 10) + .15f * gau(p.y - 40, 14) * smooth(60, 85, p.z); if (ax > c.or_.x - 2 && p.z < 14 && fabsf(p.y - yo) < 42) red += .75f * smooth(c.or_.x + 1, c.or_.x + 9, ax) * gau(p.y - yo, 22) * 0 + .75f * smooth(3.0f, -.3f, orelhaF(c, p));
    float3 e = a - c.E; float re = len(e), RL = c.re + 1.9f; if (re < c.re + 11 && p.z > 58) { red += (.36f + .06f * c.idade) * gau(re - RL, 2.4f) * (1 - smooth(8, 15, fabsf(e.y))); if (fabsf(e.x / c.ew) < 1.03f && re < RL + .5f) { float ed = std::max(e.y - palU(c, e.x / c.ew), palL(c, e.x / c.ew) - e.y); red += .7f * smooth(1.0f, .1f, ed); mol = smooth(.25f, -.45f, ed); } float car = len(e - v3(-c.ew + 2.1f, -c.tilt - .3f, sqrtf(sq(c.re) - sq(c.ew - 2.1f)))); red += 1.1f * smooth(3.4f, 1.8f, car); mol = std::max(mol, smooth(3.4f, 2.0f, car)); }
    h.col[i] = v4(p.z, lip, red * T.verm, mol - 2 * dentro); }, 2048);
  D.gPele = s.addDynamic();
  { Mesh e; e.grid(96, 96, mo, [&](float u, float v) { float a = u * 2 * PI, t = powf(v, 1.3f) * PI, r = c.re + cornea(cosf(t), c.re); return v3(sinf(t) * cosf(a), sinf(t) * sinf(a), cosf(t)) * r; }, true); D.gOlho = s.addStatic(std::move(e)); }
  { Mesh u, l; float es = c.xm / 24.0f; float wU[6] = {7.4f, 5.7f, 6.4f, 6.0f, 6.0f, 7.5f}, hU[6] = {8.6f, 7.7f, 8.3f, 7.2f, 6.6f, 6.0f}, wL[6] = {4.8f, 5.3f, 6.1f, 6.2f, 6.4f, 8}, hL[6] = {6.4f, 6.4f, 6.8f, 6.2f, 5.8f, 5.4f}; Rng R(7 + q);
    for (int k2 = 0; k2 < 2; k2++) { float A = c.xm * .82f - (k2 ? 1.6f : 0), Dz = 21.5f - (k2 ? 2.0f : 0), z0 = c.zm - 5.6f - 21.5f - (k2 ? 1.6f : 0); for (int sd = -1; sd <= 1; sd += 2) { float ph = 0; for (int i = 0; i < 6; i++) { float w = (k2 ? wL[i] : wU[i]) * es, hh = (k2 ? hL[i] : hU[i]) * (.90f + .10f * es); auto at = [&](float t) { return v3(A * sinf(t) * sd, 0, z0 + Dz * cosf(t)); }; float dp = (w - .30f) / sqrtf(sq(A * cosf(ph)) + sq(Dz * sinf(ph))), t = ph + dp * .5f; ph += dp; if (t > 1.62f) break; float3 q2 = at(t), tn = norm(at(t + .02f) - at(t - .02f)); float yaw = atan2f(-tn.z * sd, tn.x * sd), inc = k2 ? c.ym - 2.0f : c.ym - 1.6f + (i == 1 ? .55f : i > 2 ? .5f : 0); q2.y = k2 ? inc - hh * .5f + R.r(-.25f, .2f) : inc + hh * .5f + R.r(-.22f, .22f); dente(k2 ? l : u, q2, v3(w * .5f, hh * .56f, 2.3f), yaw + R.r(-.04f, .04f), md, !k2); } }
      Mesh g; float gy = k2 ? c.ym - 10.0f : c.ym + 9.0f; g.grid(60, 14, mg, [&](float x, float v) { float t = (x * 2 - 1) * 1.75f, a = v * 2 * PI; float3 q2 = v3(A * sinf(t), gy, z0 + Dz * cosf(t)), o = norm(v3(sinf(t) * Dz, 0, cosf(t) * A)); return q2 + o * (cosf(a) * 2.7f - .4f) + v3(0, sinf(a) * 3.4f, 0); }, false); (k2 ? l : u).append(g);
      if (k2) { Mesh t; t.grid(40, 24, mg, [&](float x, float v) { float a = x * 2 * PI, b = v * PI; float3 d = v3(sinf(b) * cosf(a), cosf(b), -sinf(b) * sinf(a)); return v3(0, c.ym - 6.8f, c.zm - 27) + v3(d.x * A * .80f, d.y * 7.0f - 1.8f * gau(d.x, .13f) * (d.y > 0) + 1.0f * smooth(-.2f, .8f, d.z), d.z * 16.0f); }, true); l.append(t); } }
    D.gCima = s.addStatic(std::move(u)); D.gBaixo = s.addStatic(std::move(l)); }
  static std::mutex mx; std::lock_guard<std::mutex> g(mx); id = (int)BANCO.size(); BANCO.push_back(std::move(D)); }

void Rosto::emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb) {
  if (id < 0) return; const Dados& D = BANCO[id]; const Cara& c = cara(D.q); const Pose* P[2] = {&a, &b}; Mov mv[2] = {movDe(D.q, a), movDe(D.q, b)}; M4 H[2] = {xa * cabecaMatriz(D.q, a), xb * cabecaMatriz(D.q, b)}; float3 pv = pivo(D.q); size_t n = D.m.P.size(); bool igual = !memcmp(&a, &b, sizeof(Pose));
  Mesh h; h.idx = D.m.idx; h.mat = D.m.mat; h.uv = D.m.uv; h.col = D.m.col; h.P.resize(n); std::vector<float3> p1(n); for (int k = 0; k < (igual ? 1 : 2); k++) { float3* o = k ? p1.data() : h.P.data(); parallelFor((int)n, [&](int i) { o[i] = deforma(c, D.m.P[i], mv[k], pv); }, 2048); } if (igual) p1 = h.P;
  normais(h.P, h.idx, D.off, D.adj, h.N); s.setDynamic(D.gPele, std::move(h), std::move(p1)); s.add(D.gPele, H[0], H[1], MASK_SOLID, (float)D.q);
  for (int e = 0; e < 2; e++) { M4 E[2]; for (int k = 0; k < 2; k++) E[k] = H[k] * mT(v3(e ? -c.E.x : c.E.x, c.E.y, c.E.z)) * mRy(P[k]->e.olharX) * mRx(-P[k]->e.olharY); s.add(D.gOlho, E[0], E[1], MASK_SOLID, (float)(e + 2 * D.q)); }
  M4 J[2]; for (int k = 0; k < 2; k++) { float3 hg = v3(0, -16, 2); J[k] = H[k] * mT(hg) * mRx(mv[k].jaw) * mT(-hg); } s.add(D.gCima, H[0], H[1]); s.add(D.gBaixo, J[0], J[1]); }
