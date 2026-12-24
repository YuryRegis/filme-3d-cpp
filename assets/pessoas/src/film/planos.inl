// EXEMPLO: plano 1 = menina de rosto, plano 2 = idoso de corpo inteiro. n, u, D, k, t: ver references/motor.md
{ Scene l; luzEstudio(l); s.look = l.look; }
s.q = n ? VELHO : MENINA; s.rosto = n == 0; s.ang = .5f * sinf(u * 1.2f); s.p.t = t; s.p.respira = .5f - .5f * cosf(t * 1.85f);
s.p.e = mistura(humor(s.q, NEUTRO), humor(s.q, ALEGRE), ease(.2f, .8f, u)); s.p.e = mistura(s.p.e, humor(s.q, RINDO), bump(1.2f, 1.5f, 1.9f, 2.2f, u));
{ float b = bump(.9f, .97f, 1.0f, 1.10f, u); s.p.e.piscaE = std::max(s.p.e.piscaE, b); s.p.e.piscaD = std::max(s.p.e.piscaD, b); }
{ float h = medidas(s.q).altura, y = s.rosto ? h * .885f : h * .52f, alt = s.rosto ? h * .30f : h * 1.17f; c.fovY = 16; float d = alt / 2 / tanf(c.fovY * PI / 360);
  c.target = v3(0, y, 0); c.pos = v3(0, y + d * .04f, d); c.fstop = s.rosto ? 5.6f : 0; c.focus = d - (s.rosto ? .09f : 0); }
