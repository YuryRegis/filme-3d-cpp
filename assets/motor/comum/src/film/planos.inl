// EXEMPLO: coreografia de cada plano. n = plano (0 = primeiro), u = segundos dentro do plano, D = duracao, k = 0..1, t = tempo do filme.
// tp = tempo do personagem: a 12 poses/s no desenho, salvo nos trechos rapidos listados.
float tp = poses({{1.0f, 1.9f}});
s.luz(); // look padrao da cena
s.pisca = bump(3.0f, 3.06f, 3.10f, 3.18f, tp); s.t = tp;
switch (n) {
  case 0: { float pulo = clampf((tp - 1.05f) / .7f, 0, 1), y = 4 * .55f * pulo * (1 - pulo); // antecipa, pula, amassa ao pousar
    s.amassa = -.18f * bump(.80f, .98f, 1.0f, 1.08f, tp) + .16f * bump(1.05f, 1.2f, 1.3f, 1.5f, tp) - .20f * bump(1.72f, 1.78f, 1.80f, 2.05f, tp);
    s.heroi = simd_mul(mT(v3(-.7f + .7f * pulo, y, 0)), mRy(.25f)); c.pos = v3(-.5f + .25f * u, 1.25f, 7.2f - .25f * u); c.target = v3(.35f, .85f, 0); c.fovY = lente(38); break; }
  default: s.heroi = mRy(.25f - .35f * ease(2.3f, 2.8f, tp)); c.pos = v3(.9f, .95f, 3.6f - .3f * k); c.target = v3(.12f, .62f, 0); c.fovY = lente(55); break; }
c.focus = len(c.target - c.pos); c.fstop = 4; mao(c, t, .6f);
s.look.fade = ease(0, .4f, t) * (1 - ease(FILME_DUR - .5f, FILME_DUR - .04f, t));
