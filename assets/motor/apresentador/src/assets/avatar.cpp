// Avatar NEUTRO de exemplo: um robo com visor. Original, sem marca e sem semelhanca com ninguem. Corpo em pecas rigidas; o rosto (olhos,
// sobrancelhas, boca, dentes, lingua) sao manchas de luz coladas no visor, refeitas a cada quadro com o mesmo numero de vertices.
#include "assets/avatar.h"
#include "assets/sdf.h"
#include <cstdio>
// Logo: se existir assets/logo.png no projeto (arte oficial, fundo transparente), ele vai para o peito. Sem o arquivo, a placa fica lisa.
static bool ladoPng(const std::string& f, float& w, float& h) { FILE* a = fopen(f.c_str(), "rb"); if (!a) return false; unsigned char b[24]; bool ok = fread(b, 1, 24, a) == 24 && b[1] == 'P' && b[2] == 'N'; fclose(a); auto n = [&](int i) { return float(b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3]); }; if (ok) { w = n(16); h = n(20); } return ok; }
static struct { int tronco, cabeca, ombro, braco, ante, palma, falange[3], rosto; int casco, junta, tom, placa, visor, luz, fundo, dente, ling; } G;
M4 troncoMatriz(const Pose& p) { float3 u = v3(0, UMBIGO_Y, 0); return mT(u) * mRy(p.tGiro) * mRx(p.tInclina) * mRz(-p.tTomba) * mT(-u); }
M4 cabecaMatriz(const Pose& p) { float3 n = v3(0, 1.535f, 0); return troncoMatriz(p) * mT(n) * mRy(p.giro) * mRx(-p.inclina) * mRz(-p.tomba) * mT(CABECA_O - n) * mS(.001f); }
// ---- cabeca, mm
static float casco(float3 p) { return rbox(p, v3(0, -4, -8), v3(104, 106, 92), 74); }
static float visor(float3 p) { float d = casco(p) - 2.5f, b = rbox(p, v3(0, -8, 60), v3(83, 78, 60), 46); return std::max(d, b); }
static float visorZ(float x, float y) { float a = 20, b = 120; for (int i = 0; i < 22; i++) { float m = (a + b) / 2; (casco(v3(x, y, m)) - 2.5f < 0 ? a : b) = m; } return a; }
// mancha no visor: superelipse (cx, cy, meia largura, meia altura), curvada (cantos sobem 'curva' mm) e girada
struct Mancha { float cx, cy, w, h, curva, gira, sai; int mat; float corta = 9; }; // corta: limite de cima, em fracao de h (dentes)
static void poe(Mesh& m, const Mancha& q) { const int A = 40, R = 5; uint32_t b = m.P.size(); float w = std::max(q.w, .05f), h = std::max(q.h, .05f), cg = cosf(q.gira), sg = sinf(q.gira);
  for (int r = 0; r <= R; r++) for (int a = 0; a < A; a++) { float t = 2 * PI * a / A, k = (float)r / R, c = cosf(t), s = sinf(t), e = 2 / 2.6f; float x = copysignf(powf(fabsf(c), e), c) * w * k, y = copysignf(powf(fabsf(s), e), s) * h * k;
      y += q.curva * (x / w) * (x / w); float X = q.cx + cg * x - sg * y, Y = q.cy + sg * x + cg * y; m.vert(v3(X, Y, visorZ(X, Y) + q.sai), v3(0, 0, 1)); }
  for (int r = 0; r < R; r++) for (int a = 0; a < A; a++) { int n = (a + 1) % A; m.quad(b + r * A + a, b + (r + 1) * A + a, b + (r + 1) * A + n, b + r * A + n, q.mat); } }
static Mesh rosto(const Expressao& e) { Mesh m;
  for (int l = -1; l <= 1; l += 2) { float pi = l > 0 ? e.piscaE : e.piscaD, so = l > 0 ? e.sobeSobrE : e.sobeSobrD, ab = clampf(1 - pi, 0, 1) * (1 + .22f * e.arregala - .20f * e.aperta), ox = 36 * e.olharX, oy = 36 * e.olharY;
    poe(m, {l * 36.f + ox, 14 + oy, 13.5f + 2.5f * pi, 2.2f + 17.5f * ab, -5 * pi, 0, 1.0f, G.luz}); poe(m, {l * 36.f + ox + 4, 22 + oy, 3.6f * ab, 4.2f * ab, 0, 0, 1.6f, G.dente}); // olho e brilho
    poe(m, {l * 37.f, 43 + 9 * so - 7 * clampf(e.franze, 0, 1), 13, 2.1f, -3, l * (.16f * clampf(e.franze, -1, 1) - .05f), 1.0f, G.luz}); }
  float fe = clampf(e.fecha, 0, 1), mo = clampf(e.morde, 0, 1) * (1 - fe), bi = clampf(e.bico, 0, 1), la = clampf(e.larga, 0, 1), ma = clampf(e.mandibula, 0, 1.2f) * (1 - fe) * (1 - .6f * mo), de = clampf(e.dentes, 0, 1) * (1 - fe);
  float w = 25 + 9 * la + 8 * e.sorriso - 13 * bi - 3 * fe, h = 2.4f + 21 * ma + 4.5f * bi * (1 - fe) + 3 * de + 2.5f * mo, cu = 11 * e.sorriso * (1 - .5f * ma) - 8 * e.cantoDesce, y = -38 - 7 * ma, k = smooth(3.0f, 6.0f, h);
  float iw = (w - 3.4f) * k, ih = (h - 3.2f) * k; poe(m, {0, y, w, h, cu, 0, 1.0f, G.luz}); poe(m, {0, y, iw, ih, cu, 0, 1.6f, G.fundo}); // contorno aceso, boca escura por dentro
  float dk = k * clampf(std::max(de, mo) + .35f * ma, 0, 1), dh = std::min(3.4f, ih * .42f) * dk; poe(m, {0, y + ih - dh - .6f * k, iw * .74f * dk, dh, cu * .55f, 0, 2.2f, G.dente});
  float lg = clampf(e.lingua, 0, 1), lk = k * clampf(ma * 1.2f + lg, 0, 1), lh = ih * (.34f + .16f * lg) * lk; poe(m, {0, y - ih + lh + .8f * k + lg * ih * .45f, iw * .52f * lk, lh, 0, 0, 1.9f, G.ling}); return m; }
// ---- braco: descrito como esquerdo; o direito e o espelho (as pecas sao simetricas em x)
struct Esq { M4 om, br, an, pa, fa[5][3]; };
static M4 osso(float3 a, float3 b) { float3 y = norm(b - a), x = norm(cross3(y, fabsf(y.z) < .9f ? v3(0, 0, 1) : v3(1, 0, 0))); return mFrame(x, y, cross3(x, y), a); }
static const float FL[5][3] = {{.030f, .026f, 0}, {.033f, .024f, .020f}, {.036f, .027f, .021f}, {.033f, .025f, .020f}, {.026f, .019f, .017f}};
static Esq esqueleto(const Braco& b, float sobe, float resp) { Esq o; float3 S = OMBRO + v3(0, .025f * sobe + .003f * resp, 0), W = b.punho, d = W - S; float L = clampf(len(d), .08f, BRACO + ANTEBRACO - .002f); d = norm(d); W = S + d * L;
  float a = (BRACO * BRACO - ANTEBRACO * ANTEBRACO + L * L) / (2 * L), h = sqrtf(std::max(0.f, BRACO * BRACO - a * a)); float3 p = v3(lerpf(.28f, -.20f, smooth(1.22f, 1.38f, W.y)), -.85f, -.60f); p = norm(p - d * dot3(p, d)); p = simd_act(simd::quatf(-b.cotovelo, d), p); float3 C = S + d * a + p * h; // cotovelo cai para baixo e para tras
  o.om = mT(S); o.br = osso(S, C); o.an = osso(C, W); float3 y = norm(b.dedos), z = norm(b.palma - y * dot3(b.palma, y)), x = cross3(y, z); o.pa = mFrame(x, y, z, W);
  for (int i = 0; i < 5; i++) { bool pol = !i; float u = i - 2.5f; float3 base = pol ? v3(-.034f, .030f, .006f) : v3(u * .0205f, .092f - .004f * u * u, 0); // polegar do lado da cabeca quando a palma olha para a frente
    M4 m = o.pa * mT(base) * mRz(pol ? .85f - .45f * b.mao.dobra[0] : -u * .16f * b.mao.abre); for (int j = 0; j < 3; j++) { m = m * mRx(b.mao.dobra[i] * (pol ? .7f : j ? 1.55f : 1.35f)); o.fa[i][j] = m; m = m * mT(v3(0, FL[i][j], 0)); } }
  return o; }
void Avatar::init(Scene& s) { auto mt = [&](float3 c, float r, float me, float co, float3 em = v3(0, 0, 0), float sp = .5f) { Material m; m.base = c; m.rough = r; m.metal = me; m.coat = co; m.coatRough = .08f; m.emit = em; m.spec = sp; m.kind = 100; return s.addMat(m); };
  G.casco = mt(v3(.72f, .74f, .76f), .34f, 0, .5f); G.junta = mt(v3(.055f, .060f, .070f), .45f, .3f, 0); G.tom = mt(v3(.020f, .235f, .250f), .35f, 0, .5f); G.visor = mt(v3(.006f, .008f, .011f), .22f, 0, .25f);
  { float w, h; std::string f = projectRoot() + "/assets/logo.png"; bool tem = ladoPng(f, w, h); G.placa = mt(v3(.020f, .235f, .250f), .35f, 0, .5f); Material& m = s.mats[G.placa]; m.kind = 101; m.p0 = v4(0, 1.29f, .108f, tem ? s.addTexture(f) : -1); if (tem) m.p1 = v4(h / w, w, 0, 0); }
  G.luz = mt(v3(.05f, .30f, .32f), .6f, 0, 0, v3(.22f, .80f, .84f), .1f); G.fundo = mt(v3(.020f, .008f, .012f), .7f, 0, 0, v3(.010f, .003f, .006f), .1f); G.dente = mt(v3(.8f, .8f, .8f), .5f, 0, 0, v3(.55f, .60f, .60f), .1f); G.ling = mt(v3(.55f, .10f, .12f), .6f, 0, 0, v3(.28f, .045f, .060f), .1f);
  const float3 B = v3(1, 1, 1); { Parts P; auto tr = [](float3 p) { float t = clampf((p.y - .90f) / .50f, 0, 1), w = lerpf(.122f, .168f, smooth(0, 1, t)), z = lerpf(.098f, .118f, smooth(0, 1, t)); return .8f * std::max(smin(rbox(v3(p.x * .145f / w, p.y, p.z * .108f / z), v3(0, 1.13f, 0), v3(.145f, .315f, .108f), .098f), 9, .01f), .86f - p.y); };
    P.add(G.casco, B, .0045f, v3(-.20f, .85f, -.14f), v3(.20f, 1.46f, .14f), [=](float3 p) { return std::max(tr(p), -(fabsf(p.y - 1.075f) - .0028f)); });   // corpo, com um sulco na cintura
    P.add(G.junta, B, .0045f, v3(-.20f, 1.05f, -.14f), v3(.20f, 1.10f, .14f), [=](float3 p) { return std::max(tr(p) + .004f, fabsf(p.y - 1.075f) - .010f); });
    P.add(G.placa, B, .0025f, v3(-.09f, 1.20f, .05f), v3(.09f, 1.38f, .15f), [=](float3 p) { return std::max(fabsf(tr(p)) - .0035f, rbox(p, v3(0, 1.29f, .10f), v3(.062f, .055f, .08f), .026f)); });                // placa do peito: lugar do logo
    P.chain(G.junta, B, .003f, {v4(0, 1.40f, 0, .050f), v4(0, 1.57f, .004f, .044f)}); for (int i = 0; i < 3; i++) { float y = 1.468f + .022f * i; P.add(G.tom, B, .002f, v3(-.07f, y - .01f, -.07f), v3(.07f, y + .01f, .07f), [y](float3 p) { return hypotf(hypotf(p.x, p.z) - .047f, p.y - y) - .0055f; }); }
    G.tronco = s.addStatic(build(P)); }
  { Parts P; P.add(G.casco, B, 2.2f, v3(-108, -114, -104), v3(108, 106, 90), [](float3 p) { return std::max(casco(p), -(visor(p) - 1.2f)); }); P.add(G.visor, B, 1.8f, v3(-90, -92, 0), v3(90, 76, 92), [](float3 p) { return std::max(visor(p), 10 - p.z); });
    for (int l = -1; l <= 1; l += 2) { P.add(G.tom, B, 1.4f, v3(l * 111 - 14, -34, -42), v3(l * 111 + 14, 34, 26), [l](float3 p) { float r = hypotf(p.y, p.z + 8) - 29, x = fabsf(p.x - l * 108.f) - 9; return std::min(std::max(r + 4, x + 4), 0.f) + hypotf(std::max(r + 4, 0.f), std::max(x + 4, 0.f)) - 4; }); }
    G.cabeca = s.addStatic(build(P)); }
  auto so = [&](int mat, float h, float3 a, float3 b, SDF f) { Parts P; P.add(mat, B, h, a, b, f); return s.addStatic(build(P)); };
  G.ombro = so(G.tom, .0025f, v3(-.06f, -.06f, -.06f), v3(.06f, .06f, .06f), [](float3 p) { return len(p) - .056f; });
  { Parts P; P.chain(G.casco, B, .0025f, {v4(0, .045f, 0, .042f), v4(0, BRACO - .055f, 0, .037f)}); P.chain(G.junta, B, .0025f, {v4(0, .02f, 0, .032f), v4(0, BRACO, 0, .034f)}); G.braco = s.addStatic(build(P)); }
  { Parts P; P.chain(G.casco, B, .0025f, {v4(0, .055f, 0, .038f), v4(0, ANTEBRACO - .050f, 0, .031f)}); P.chain(G.junta, B, .002f, {v4(0, .02f, 0, .030f), v4(0, ANTEBRACO + .012f, 0, .021f)}); P.add(G.tom, B, .0015f, v3(-.04f, ANTEBRACO - .040f, -.04f), v3(.04f, ANTEBRACO - .016f, .04f), [](float3 p) { return hypotf(hypotf(p.x, p.z) - .029f, p.y - ANTEBRACO + .028f) - .006f; }); G.ante = s.addStatic(build(P)); }
  G.palma = so(G.casco, .0015f, v3(-.045f, .002f, -.02f), v3(.045f, .102f, .02f), [](float3 p) { float w = lerpf(.030f, .042f, smooth(.01f, .07f, p.y)); return .8f * rbox(v3(p.x * .04f / w, p.y, p.z), v3(0, .052f, 0), v3(.040f, .046f, .0155f), .0150f); });
  const float R[4] = {.0112f, .0104f, .0098f, .0092f}; for (int j = 0; j < 3; j++) { float l = j == 0 ? .034f : j == 1 ? .025f : .020f; Parts P; P.chain(j == 2 ? G.tom : G.casco, B, .001f, {v4(0, 0, 0, R[j]), v4(0, l, 0, R[j + 1])}); G.falange[j] = s.addStatic(build(P)); }
  G.rosto = s.addDynamic(); }
void Avatar::emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb) { M4 t0 = xa * troncoMatriz(a), t1 = xb * troncoMatriz(b), c0 = xa * cabecaMatriz(a), c1 = xb * cabecaMatriz(b); s.add(G.tronco, t0, t1); s.add(G.cabeca, c0, c1);
  Mesh m = rosto(a.e), n = rosto(b.e); s.setDynamic(G.rosto, std::move(m), std::move(n.P)); s.add(G.rosto, c0, c1, MASK_SOLID | MASK_NOSHADOW); const M4 E = mS(v3(-1, 1, 1));
  for (int l = 0; l < 2; l++) { Esq p = esqueleto(l ? a.bd : a.be, l ? a.ombroD : a.ombroE, a.respira), q = esqueleto(l ? b.bd : b.be, l ? b.ombroD : b.ombroE, b.respira); auto poeI = [&](int g, const M4& u, const M4& v, float k = 1) { M4 K = mS(v3(1, k, 1)); s.add(g, t0 * (l ? E * u * E : u) * K, t1 * (l ? E * v * E : v) * K); };
    poeI(G.ombro, p.om, q.om); poeI(G.braco, p.br, q.br); poeI(G.ante, p.an, q.an); poeI(G.palma, p.pa, q.pa); for (int i = 0; i < 5; i++) for (int j = 0; j < (i ? 3 : 2); j++) poeI(G.falange[i ? j : j + 1], p.fa[i][j], q.fa[i][j], i ? FL[i][j] / (j == 0 ? .034f : j == 1 ? .025f : .020f) : 1.05f); } }
