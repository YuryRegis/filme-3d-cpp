// Materiais da cena de exemplo em desenho. kinds 100-199. Um caso por tipo de superficie; prefixe funcoes com o nome do modulo.
void shade_cena(thread Surf& s, thread const Hit& h, device const MatGPU& m, constant FrameGPU& f, TexArr tex) { int k = h.kind; float3 b = s.base;
  if (k == 100) { s.shade = b * float3(.72, .52, .56); return; }             // personagem: sombra quente
  if (k == 101) { s.flat = true; return; }                                   // olhos e boca: cor pura
  if (k == 102) { float n = fbm(h.P * float3(.5, 1, 1.1), 3), d = fbm(h.P * float3(5, 1, 14), 3); float3 c = mix(float3(.17, .34, .085), float3(.30, .46, .11), smoothstep(.44, .56, n)); s.base = mix(c, c * 1.22, step(.56, d) * smoothstep(40., 8., h.dist)); s.shade = s.base * float3(.42, .55, .66); s.soft = .06; return; }
  if (k == 103) { float t = .45 * dot(h.back ? -s.N : s.N, f.sunDir.xyz) + .2 * s.N.y + .36 + (h.col.x - .5) * .3; float3 c = mix(float3(.012, .075, .045), float3(.035, .17, .055), smoothstep(.22, .26, t)); c = mix(c, float3(.13, .33, .075), smoothstep(.45, .49, t)); c = mix(c, float3(.36, .52, .13), smoothstep(.70, .74, t)); s.flat = true; s.base = c; return; } // folhagem em 4 tons
}
