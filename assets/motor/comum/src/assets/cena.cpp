// EXEMPLO de cena: um personagem redondo num gramado com uma arvore. Serve para provar o motor; troque pelos modelos do roteiro.
#include "cena.h"
#include "sdf.h"
#ifdef ESTILO_DESENHO
std::vector<std::string> cenaModulos() { return {"cena", "ceu"}; }
static int mat(Scene& s, int kind, float ink, bool bg = false) { Material m; m.base = v3(1, 1, 1); m.kind = kind; m.ink = ink; m.inkPix = .03f; m.bg = bg; return s.addMat(m); }
void Estado::luz() { look.sunDir = norm(v3(-.55f, .50f, .67f)); look.light = v3(1, .96f, .88f); look.shadow = v3(.56f, .58f, .74f); look.haze = 0; look.user[0] = v4(hex(0x5FA8D8), 0); look.user[1] = v4(hex(0xF6E3C0), 0); look.user[2] = v4(hex(0xFFFDF4), 0); } // zenite, horizonte, nuvem
#else
std::vector<std::string> cenaModulos() { return {"cena"}; }
static int mat(Scene& s, int kind, float rough, bool = false) { Material m; m.base = v3(1, 1, 1); m.kind = kind; m.rough = rough; return s.addMat(m); }
void Estado::luz() { look.sunDir = norm(v3(-.70f, .30f, .65f)); look.sunCol = v3(6.5f, 4.6f, 2.9f); look.skyZen = v3(.16f, .28f, .55f); look.skyHor = v3(.85f, .62f, .45f); look.skyAnti = v3(.45f, .48f, .62f); look.ground = v3(.12f, .14f, .08f); look.coverage = .45f; look.exposure = .60f; }
#endif
static float colina(float x, float z) { return -.02f * x * x * .12f + .35f * sinf(x * .13f + 1) * smooth(3, 14, fabsf(z) + fabsf(x) * .5f) + .6f * smooth(6, 40, -z) * (1 + sinf(x * .09f)); }
void Cena::init(Scene& s) {
#ifdef ESTILO_DESENHO
  int PELE = mat(s, 100, 1), OLHO = mat(s, 101, 0), GRAMA = mat(s, 102, 0, true), FOLHA = mat(s, 103, 0, true);
#else
  int PELE = mat(s, 100, .45f), OLHO = mat(s, 101, .08f), GRAMA = mat(s, 102, .9f), FOLHA = mat(s, 103, .7f);
#endif
  auto cabeca = [](float3 p) { return smin(ell(p, v3(0, .56f, 0), v3(.42f, .46f, .38f)), ell(p, v3(0, .30f, 0), v3(.46f, .28f, .42f)), .16f); };
  Parts b; b.add(PELE, hex(0xF2A65A), .014f, v3(-.5f, 0, -.46f), v3(.5f, 1.06f, .46f), [=](float3 p) { return std::max(cabeca(p), .02f - p.y); });
  for (int k = -1; k <= 1; k += 2) { b.add(PELE, hex(0x8C4A32), .010f, v3(k * .20f - .16f, 0, -.05f), v3(k * .20f + .16f, .14f, .36f), [=](float3 p) { return ell(p, v3(k * .20f, .055f, .16f), v3(.13f, .055f, .17f)); }); b.chain(PELE, hex(0xF2A65A), .010f, spline({v4(k * .40f, .46f, .04f, .06f), v4(k * .52f, .36f, .10f, .055f), v4(k * .55f, .25f, .18f, .06f)}), .03f); }
  b.chain(PELE, hex(0x6E9A4E), .008f, spline({v4(0, 1.0f, 0, .018f), v4(.02f, 1.10f, 0, .016f), v4(.08f, 1.18f, 0, .014f)})); b.add(PELE, hex(0x7FB457), .008f, v3(.03f, 1.12f, -.1f), v3(.30f, 1.26f, .1f), [](float3 p) { return ell(p, v3(.17f, 1.19f, 0), v3(.11f, .025f, .055f)); });
  corpo = s.addStatic(build(b));
  // olhos e boca: adesivos sobre a cabeca (a superficie dela, um pouco para fora, recortada por um desenho 2D)
  auto ades = [&](Parts& P, float3 cor, float fora, std::function<float(float, float)> f2) { P.add(OLHO, cor, .004f, v3(-.30f, .40f, .1f), v3(.30f, .80f, .46f), [=](float3 p) { return p.z < .1f ? 1.f : std::max(fabsf(cabeca(p) - fora) - .004f, f2(p.x, p.y)); }); };
  auto boca = [&](Parts& P) { ades(P, hex(0x6B2A2A), .005f, [](float x, float y) { return cap2(x, y + .9f * x * x * -4, -.05f, .50f, .05f, .50f, .008f); }); };
  Parts ab, fe; for (int k = -1; k <= 1; k += 2) { ades(ab, hex(0x33222A), .006f, [=](float x, float y) { return el2(x - k * .15f, y - .62f, .045f, .065f); }); ades(ab, hex(0xFFFFFF), .012f, [=](float x, float y) { return el2(x - k * .15f + .014f, y - .645f, .014f, .018f); }); ades(fe, hex(0x33222A), .006f, [=](float x, float y) { float q = x - k * .15f; return cap2(q, y + 5 * q * q, -.045f, .63f, .045f, .63f, .008f); }); } boca(ab); boca(fe); olhos = s.addStatic(build(ab)); fechados = s.addStatic(build(fe));
  Mesh g; g.grid(220, 220, GRAMA, [](float u, float v) { float x = (u - .5f) * 120, z = 14 - v * 110; return v3(x, colina(x, z), z); }); for (auto& n : g.N) if (n.y < 0) n = -n;
  float idg = nextPart(); g.col.assign(g.P.size(), v4(1, 1, 1, idg)); chao = s.addStatic(std::move(g));
  Parts t; t.chain(PELE, hex(0x7A5238), .03f, spline({v4(0, -.1f, 0, .20f), v4(.05f, .8f, 0, .14f), v4(-.03f, 1.7f, 0, .11f)}), .1f); Mesh T = build(t); Rng r(5); // copa: a cor de cada folha segue a direcao da COPA, nao a propria
  const float4 cp[5] = {v4(0, 2.4f, 0, .85f), v4(-.7f, 2.1f, .1f, .55f), v4(.7f, 2.15f, -.1f, .6f), v4(.15f, 3.0f, 0, .55f), v4(0, 2.0f, .5f, .5f)};
  for (int i = 0; i < 26000; i++) { float4 c = cp[r.u() % 5]; float y = r.r(-1, 1), a = r.r(0, 2 * PI), q = sqrtf(1 - y * y); float3 n = v3(q * cosf(a), y, q * sinf(a)), p = c.xyz + n * c.w * r.r(.82f, 1.04f); float3 x = norm(cross3(n, v3(r.r(-1, 1), r.r(-1, 1), r.r(-1, 1)))), w = norm(cross3(n, x) + n * r.r(-.5f, .5f)); float l = r.r(.035f, .06f); float4 cor = v4(r.f(), r.f(), r.f(), idg); uint32_t v0 = T.vert(p - x * l * .5f, n, v2(0, 0), cor), v1 = T.vert(p - w * l, n, v2(0, 0), cor), v2_ = T.vert(p + x * l * .5f, n, v2(0, 0), cor), v3_ = T.vert(p + w * l, n, v2(0, 0), cor); T.quad(v0, v1, v2_, v3_, FOLHA); }
  arvore = s.addStatic(std::move(T)); }
void Cena::emit(Scene& s, const Estado& a, const Estado& b, float) { auto X = [](const Estado& e) { float k = 1 + e.amassa, q = 1 / sqrtf(k); return simd_mul(e.heroi, mS(v3(q, k, q))); }; // amassa e estica sem perder volume
  s.add(corpo, X(a), X(b)); s.add(a.pisca > .5f ? fechados : olhos, X(a), X(b)); s.add(chao, mI()); s.add(arvore, mT(v3(2.1f, colina(2.1f, -2.6f), -2.6f))); s.add(arvore, simd_mul(mT(v3(-5.5f, colina(-5.5f, -9), -9)), simd_mul(mRy(2), mS(1.3f)))); }
