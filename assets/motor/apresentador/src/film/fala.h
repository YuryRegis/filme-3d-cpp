// AUDIO: exemplo (troque pela impressao que 'filme.py fala' mostra. Storyboard e render final recusam enquanto for diferente)
// Fala: tabela de EXEMPLO com "Oi, meu", para mostrar a escrita. Refaca com os tempos do seu audio, medidos no espectro (segundos).
// Cada linha e o instante em que a boca CHEGA na forma. A boca antecipa o som em uns 40 ms (AVANCO), como na fala real.
#pragma once
#include "assets/avatar.h"
struct Boca { float t, mand, bico, larga, fecha, morde, lingua, dentes; };
static const Boca FALA[] = {
  {0.00f, 0, 0, 0, 0, 0, 0, 0}, {0.34f, .04f, .1f, 0, 0, 0, 0, 0},
  {0.47f, .55f, .70f, 0, 0, 0, 0, 0}, {0.55f, .42f, .40f, .1f, 0, 0, 0, .1f}, {0.65f, .16f, 0, .75f, 0, 0, 0, .5f}, {0.76f, .08f, 0, .45f, 0, 0, 0, .3f}, {0.92f, .03f, 0, .1f, .1f, 0, 0, 0}, // Oi
  {1.028f, 0, 0, 0, 1, 0, 0, 0}, {1.072f, 0, 0, 0, 1, 0, 0, 0}, {1.12f, .38f, 0, .35f, 0, 0, 0, .25f}, {1.19f, .20f, .60f, 0, 0, 0, 0, 0}, {1.40f, 0, 0, 0, 0, 0, 0, 0}, // meu (M segurado em duas linhas)
  {99999, 0, 0, 0, 0, 0, 0, 0}};
inline void falar(Expressao& e, float t) { const float AVANCO = .035f; t += AVANCO; int n = sizeof(FALA) / sizeof(FALA[0]), i = 0; while (i + 2 < n && t >= FALA[i + 1].t) i++;
  const Boca &a = FALA[i], &b = FALA[i + 1]; float k = clampf((t - a.t) / (b.t - a.t), 0, 1); k = k * k * (3 - 2 * k); auto m = [&](float x, float y) { return x + (y - x) * k; };
  e.mandibula += m(a.mand, b.mand); e.bico += m(a.bico, b.bico); e.larga += m(a.larga, b.larga); e.fecha += m(a.fecha, b.fecha); e.morde += m(a.morde, b.morde); e.lingua += m(a.lingua, b.lingua); e.dentes += m(a.dentes, b.dentes); }
