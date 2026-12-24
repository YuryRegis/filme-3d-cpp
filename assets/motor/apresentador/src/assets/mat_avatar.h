// Materiais do avatar. kind 100: sem funcao propria (plastico, metal, luz do visor): tudo vem do Material.
// kind 101: superficie com logo projetado de frente (placa do peito ou camiseta). p0 = centro x, y (m, tronco em repouso), largura (m), textura;
// p1.x = altura/largura da arte, p1.y = largura da arte em pixels. A arte precisa de fundo transparente.
void shade_avatar(thread Surf& s, thread const Hit& h, device const MatGPU& m, constant FrameGPU& f, TexArr tex) {
  if (h.kind != 101 || m.p0.w < 0 || h.back || dot(s.N, h.r2) <= 0) return;
  float2 q = float2((h.Po.x - m.p0.x) / m.p0.z + .5, .5 - (h.Po.y - m.p0.y) / (m.p0.z * m.p1.x)); if (any(q <= 0) || any(q >= 1)) return;
  float4 c = tex[int(m.p0.w)].sample(smpClamp, q, level(max(0.0, log2(max(1e-6, m.p1.y / m.p0.z * h.pix * .8))))); s.base = mix(s.base, c.rgb, c.a); s.rough = mix(s.rough, .5, c.a);
}
