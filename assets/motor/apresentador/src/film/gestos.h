// Coreografia de PARTIDA para falas curtas: aceno no comeco, maos abertas no meio, sorriso no fim. Acerte os tempos pela fala: o gesto chega
// junto da silaba forte. Acima de uns 20 s, use coreografia.py com gestos_longos.h.
#pragma once
#include "assets/avatar.h"
#include "film/fala.h"
#include "film/tempo.h"
inline float suave(float a, float b, float t) { float x = clampf((t - a) / (b - a), 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); }
inline float janela(float a, float b, float c, float d, float t) { return suave(a, b, t) * (1 - suave(c, d, t)); }
inline Braco mistura(const Braco& a, const Braco& b, float k) { Braco r; r.punho = lerp3(a.punho, b.punho, k); r.dedos = lerp3(norm(a.dedos), norm(b.dedos), k); r.palma = lerp3(norm(a.palma), norm(b.palma), k); r.cotovelo = lerpf(a.cotovelo, b.cotovelo, k); for (int i = 0; i < 5; i++) r.mao.dobra[i] = lerpf(a.mao.dobra[i], b.mao.dobra[i], k); r.mao.abre = lerpf(a.mao.abre, b.mao.abre, k); return r; }
// gestos prontos: punho, dedos e palma no espaco do tronco
inline Braco gAceno(float t) { Braco b; float s = sinf(2 * PI * 2.3f * (t - .30f)); b.punho = v3(.278f + .030f * s, 1.415f, .140f); b.dedos = v3(-.18f + .13f * s, 1, .22f); b.palma = v3(-.12f, -.05f, 1); b.cotovelo = .10f; b.mao = {{.10f, .05f, .05f, .08f, .12f}, .60f}; return b; }
inline Braco gPeito() { Braco b; b.punho = v3(.095f, 1.235f, .175f); b.dedos = v3(-1, .28f, .02f); b.palma = v3(0, 0, -1); b.cotovelo = .45f; b.mao = {{.15f, .16f, .18f, .22f, .26f}, .3f}; return b; }
inline Braco gAberta() { Braco b; b.punho = v3(.205f, 1.215f, .225f); b.dedos = v3(.58f, .22f, .66f); b.palma = v3(-.25f, .90f, .42f); b.cotovelo = .15f; b.mao = {{.15f, .10f, .16f, .22f, .30f}, .45f}; return b; }
inline Braco gConvite() { Braco b; b.punho = v3(.212f, 1.250f, .220f); b.dedos = v3(.60f, .44f, .56f); b.palma = v3(-.30f, .72f, .62f); b.cotovelo = .18f; b.mao = {{.08f, .05f, .10f, .16f, .24f}, .5f}; return b; }
static const float ACENTOS[] = {.47f};                                   // silabas fortes (s): a cabeca desce um pouco e a sobrancelha sobe
static const float PISCADAS[] = {1.9f, 3.6f, 5.5f, 7.1f, 9.2f, 10.8f, 12.9f, 14.6f, 16.7f, 18.4f};
inline Pose pose(float t) { Pose p; p.t = t; Expressao& e = p.e; Braco r; const float D = FILME_DUR, A = std::max(1.8f, .45f * D), Z = std::max(A + 1.2f, D - .9f);
  float ac = janela(0, .56f, 1.02f, 1.60f, t), ab = janela(A, A + .5f, Z - .75f, Z, t), abE = janela(A + .08f, A + .6f, Z - 1.0f, Z - .3f, t); // a esquerda sai um pouco depois: nada de gesto espelhado
  p.bd = mistura(mistura(r, gAceno(t), ac), gConvite(), ab); p.be = mistura(r, gAberta(), abE);
  float nod = 0; for (float c : ACENTOS) nod += janela(c - .17f, c, c + .05f, c + .36f, t); p.bd.punho.y -= .012f * nod * ab; p.be.punho.y -= .012f * nod * abE;
  p.respira = .5f - .5f * cosf(2 * PI * t / 3.6f); p.ombroD = .35f * ac; p.ombroE = .07f * ac + .12f * abE;
  p.giro = .012f * sinf(t * 1.7f) + .008f * sinf(t * 2.9f + 1) - .05f * ac - .07f * ab; p.tomba = .010f * sinf(t * 1.3f + 2) - .05f * ac - .03f * ab; p.inclina = .008f * sinf(t * 2.1f) - .045f * nod; // cabeca nunca parada
  p.tGiro = .35f * p.giro; p.tTomba = .010f * sinf(t * .9f) + .012f * ac; p.tInclina = .010f + .018f * ab;
  e.sorriso = .28f + .30f * ac + .34f * suave(D - 1.1f, D - .6f, t); e.aperta = .25f * e.sorriso; falar(e, t); e.sorriso *= 1 - .55f * clampf(e.bico, 0, 1) - .30f * e.fecha; e.dentes *= 1 - e.fecha; e.franze = -.45f; // simpatico, nao bravo
  e.sobeSobrE = .22f + .55f * std::min(nod, 1.f); e.sobeSobrD = .22f + .60f * std::min(nod, 1.f);
  float b = 0; for (float c : PISCADAS) { float d = t - c; if (d > -.07f && d < .13f) b = std::max(b, d < 0 ? suave(-.07f, 0, d) : 1 - suave(.02f, .13f, d)); } e.piscaE = e.piscaD = b;
  e.olharX = -.35f * p.giro; e.olharY = -.4f * p.inclina; return p; }
