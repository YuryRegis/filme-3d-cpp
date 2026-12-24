// Trilha e efeitos do filme. EXEMPLO: troque a musica e os efeitos, mantendo os tempos iguais aos do ROTEIRO.md.
// Tempos em segundos absolutos do filme; PLANO_INI[i] e o inicio do plano i (gerado de plano.json).
#include "som.h"
static void vento(Stereo& o, double g) { Rng R(7); Wander w(8, 2.5); SVF a, b; Pink p, q; for (int i = 0; i < N; i++) { static double m = 0; if (i % 64 == 0) { m = w.step(64); a.set(420 + 160 * m, .7); b.set(470 + 160 * m, .7); } double e = g * (.7 + .3 * m); o.add(i, a.L(p.run(R.b())) * e, b.L(q.run(R.b())) * e); } }
int main(int argc, char** argv) { if (argc < 2) return 1; Stereo mus, fx, wet; Rng R(1);
  static const int esc[] = {60, 64, 67, 72, 74, 76, 79}; int k = 0; for (double t = .4; t < DUR - 1.2; t += .5, k++) pianoNote(mus, t, .9, esc[(k * 3) % 7], .30 + (k % 4 ? 0 : .12), R); // musica
  vento(fx, .05); for (int i = 1; i < PLANO_N; i++) bellNote(fx, PLANO_INI[i], 880, .10, R);                                                                                     // efeitos
  Stereo in; in.mix(mus); in.mix(fx, .5); fdn(in, wet, 2.0, .02, .3, 1.0, 120); Stereo X; X.mix(mus); X.mix(fx); X.mix(wet, .6);
  for (int i = 0; i < N; i++) { double t = i / SR; float f = float(smooth01(t / .05) * smooth01((DUR - t) / 1.0)); X.l[i] *= f; X.r[i] *= f; } // entrada e saida
  const double alvo = -15, teto = -1.8; double gain = alvo - lufs(X), red = 0; Stereo Y; for (int it = 0; it < 4; it++) { Y = Stereo(); Y.mix(X, db(gain)); red = limiter(Y, teto); if (it < 3) gain += alvo - lufs(Y); }
  writeWav(argv[1], Y); printf("integrado %.1f LUFS, limitador %.1f dB\n", lufs(Y), red); }
