// Materiais da cena de exemplo em realista. kinds 100-199. Cor e albedo linear; o ceu e as nuvens sao do motor (Look).
void shade_cena(thread Surf& s, thread const Hit& h, device const MatGPU& m, constant FrameGPU& f, TexArr tex) { int k = h.kind; float fade = saturate(1 - h.pix / .004);
  if (k == 100) { float n = fbm(h.Po * 34, 4); s.base *= .86 + .28 * n; s.rough = .42 + .2 * n; s.sss = .35; s.sssR = float3(.03, .012, .006); if (fade > 0) bumpObj(s, h, noiseGrad(h.Po, .02, 3) * .0012 * fade); return; }
  if (k == 101) { s.rough = .06; s.coat = 1; return; }
  if (k == 102) { float n = fbm(h.P * .7, 4), d = fbm(h.P * float3(26, 8, 26), 4); s.base = mix(float3(.045, .085, .018), float3(.13, .15, .040), n) * (.55 + .9 * d); s.rough = .95; s.spec = .2; float fd = saturate(1 - h.pix / .02); if (fd > 0) bumpObj(s, h, noiseGrad(h.Po, .07, 3) * .03 * fd); return; }
  if (k == 103) { s.base = mix(float3(.035, .075, .012), float3(.12, .17, .030), h.col.x); s.trans = s.base * float3(1.3, 1.5, .6); s.rough = .5; return; }
}
