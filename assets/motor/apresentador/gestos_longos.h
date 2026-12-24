// Coreografia para falas longas: gestos e humor vem de coreografia.h; silabas fortes e piscadas, de voz.h. As tabelas sao geradas do audio.
#pragma once
#include "assets/avatar.h"
#include "film/fala.h"
#include "film/voz.h"
#include "film/coreografia.h"
inline float suave(float a, float b, float t) { float x = clampf((t - a) / (b - a), 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); }
inline float janela(float a, float b, float c, float d, float t) { return suave(a, b, t) * (1 - suave(c, d, t)); }
inline Braco mistura(const Braco& a, const Braco& b, float k) { Braco r; r.punho = lerp3(a.punho, b.punho, k); r.dedos = lerp3(norm(a.dedos), norm(b.dedos), k); r.palma = lerp3(norm(a.palma), norm(b.palma), k); r.cotovelo = lerpf(a.cotovelo, b.cotovelo, k); for (int i = 0; i < 5; i++) r.mao.dobra[i] = lerpf(a.mao.dobra[i], b.mao.dobra[i], k); r.mao.abre = lerpf(a.mao.abre, b.mao.abre, k); return r; }
inline Braco gAceno(float t) { Braco b; float s = sinf(2 * PI * 2.3f * (t - .30f)); b.punho = v3(.278f + .030f * s, 1.415f, .140f); b.dedos = v3(-.18f + .13f * s, 1, .22f); b.palma = v3(-.12f, -.05f, 1); b.cotovelo = .10f; b.mao = {{.10f, .05f, .05f, .08f, .12f}, .60f}; return b; }
inline Braco gPeito() { Braco b; b.punho = v3(.095f, 1.235f, .175f); b.dedos = v3(-1, .28f, .02f); b.palma = v3(0, 0, -1); b.cotovelo = .45f; b.mao = {{.15f, .16f, .18f, .22f, .26f}, .3f}; return b; }
inline Braco gAberta() { Braco b; b.punho = v3(.205f, 1.215f, .225f); b.dedos = v3(.58f, .22f, .66f); b.palma = v3(-.25f, .90f, .42f); b.cotovelo = .15f; b.mao = {{.15f, .10f, .16f, .22f, .30f}, .45f}; return b; }
inline Braco gConvite() { Braco b; b.punho = v3(.212f, 1.250f, .220f); b.dedos = v3(.60f, .44f, .56f); b.palma = v3(-.30f, .72f, .62f); b.cotovelo = .18f; b.mao = {{.08f, .05f, .10f, .16f, .24f}, .5f}; return b; }
inline Braco gLeve() { Braco b = gAberta(); b.punho = v3(.225f, 1.165f, .205f); b.dedos = v3(.52f, .08f, .78f); b.mao = {{.20f, .18f, .24f, .30f, .36f}, .35f}; return b; } // mao aberta mais baixa e relaxada
inline float ruido(float t, float s) { return .5f * sinf(t * .83f + s * 7.1f) + .3f * sinf(t * 1.57f + s * 3.7f) + .2f * sinf(t * 2.71f + s * 1.9f); }
inline Pose pose(float t) { Pose p; p.t = t; Expressao& e = p.e; Braco r, bd = r, be = r; float ac = 0, om = 0, ladoD = 0, ladoE = 0, peso = 0, omL = 1;
  for (const Gesto& g : GESTOS) { if (t < g.chega - .8f || t > g.solta + 1.0f) continue; float w = janela(g.chega - .60f, g.chega, g.solta, g.solta + .74f, t), w2 = janela(g.chega - .50f, g.chega + .09f, g.solta - .08f, g.solta + .68f, t); // a segunda mao nunca vai junto
    peso = std::max(peso, w); if (g.tipo == ACENO) { bd = mistura(bd, gAceno(t - g.chega + .56f), w); ac = std::max(ac, w); } else if (g.tipo == CONV_D) { bd = mistura(bd, gConvite(), w); ladoD = std::max(ladoD, w); } else if (g.tipo == CONV_E) { be = mistura(be, gConvite(), w); ladoE = std::max(ladoE, w); }
    else if (g.tipo == LEVE_D) { bd = mistura(bd, gLeve(), w); ladoD = std::max(ladoD, .5f * w); } else if (g.tipo == LEVE_E) { be = mistura(be, gLeve(), w); ladoE = std::max(ladoE, .5f * w); }
    else { bool o = g.tipo == OMBROS, inv = int(g.chega * 10) % 2; bd = mistura(bd, o ? gLeve() : gAberta(), inv ? w2 : w); be = mistura(be, o ? gLeve() : gAberta(), inv ? w : w2); if (o) omL = inv ? 1 : -1; if (o) om = std::max(om, janela(g.chega - .35f, g.chega + .10f, g.solta - .35f, g.solta + .25f, t)); } }
  float nod = 0, forte = 0; for (const Acento& a : ACENTOS) if (fabsf(t - a.t) < .5f) { nod += a.f * janela(a.t - .17f, a.t, a.t + .05f, a.t + .36f, t); forte = std::max(forte, a.f > .85f ? janela(a.t - .20f, a.t, a.t + .12f, a.t + .45f, t) : 0.f); }
  bd.punho.y -= .013f * nod * peso; be.punho.y -= .011f * nod * peso; bd.punho += v3(ruido(t, 1), ruido(t, 2), ruido(t, 3)) * .006f * peso; be.punho += v3(ruido(t, 4), ruido(t, 5), ruido(t, 6)) * .006f * peso; p.bd = bd; p.be = be; // mao parada no ar tambem vive
  p.respira = .5f - .5f * cosf(2 * PI * t / 3.7f); p.ombroD = .35f * ac + .85f * om; p.ombroE = .07f * ac + .80f * om;
  int n = sizeof(HUMOR) / sizeof(HUMOR[0]), i = 0; while (i + 2 < n && t >= HUMOR[i + 1].t) i++; const Humor &a = HUMOR[i], &b = HUMOR[i + 1]; float k = suave(std::max(a.t, b.t - .8f), b.t, t); auto m = [&](float x, float y) { return x + (y - x) * k; };
  p.giro = .055f * ruido(t * .55f, 9) - .05f * ac - .07f * ladoD + .07f * ladoE; p.tomba = .030f * ruido(t * .45f, 11) - .04f * ac + .06f * omL * om; p.inclina = .012f * ruido(t, 13) - .045f * nod + .5f * m(a.olY, b.olY);
  p.tGiro = .35f * p.giro + .012f * ruido(t * .3f, 15); p.tTomba = .014f * ruido(t * .4f, 17) + .012f * ac; p.tInclina = .010f + .012f * peso;
  e.sorriso = m(a.sorriso, b.sorriso); e.aperta = .25f * e.sorriso; falar(e, t); e.sorriso *= 1 - .55f * clampf(e.bico, 0, 1) - .30f * e.fecha; e.dentes *= 1 - e.fecha; e.franze = -.45f + 1.6f * m(a.franze, b.franze);
  float so = clampf(m(a.sobe, b.sobe) + .45f * forte + .5f * om, 0, 1); e.sobeSobrE = .20f + .50f * so; e.sobeSobrD = .20f + .55f * so;
  float pi = 0; for (float c : PISCADAS) { float d = t - c; if (d > -.07f && d < .13f) pi = std::max(pi, d < 0 ? suave(-.07f, 0, d) : 1 - suave(.02f, .13f, d)); } e.piscaE = e.piscaD = pi;
  e.olharX = -.6f * p.giro + m(a.olX, b.olX); e.olharY = -.5f * p.inclina + m(a.olY, b.olY); return p; }
