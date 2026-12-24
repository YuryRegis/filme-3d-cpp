// Cabelo, pelos, lacos, metal e lentes. Fio: col.xyz = tangente (objeto, raiz -> ponta), col.w = sorteio do fio, uv.x = -1..1 na largura, uv.y = numero da mecha + 0..0.999 (raiz -> ponta).
// Material do fio: base = raiz, p0.rgb = ponta, p0.w = variacao de tom, p1.x = parte do 2o lobo, p1.y = transmissao, p1.z = quanto a raiz escurece.
void cabeloFio(thread Surf& s, thread const Hit& h, device const MatGPU& m) {
  float3 T = normalize(h.r0 * h.col.x + h.r1 * h.col.y + h.r2 * h.col.z), n0 = h.V - T * dot(h.V, T); n0 = normalize(n0 + 1e-5); float3 b = cross(T, n0);
  float3 Nl = s.N - T * dot(s.N, T); Nl = normalize(Nl + 1e-5); if (dot(Nl, h.V) < 0) Nl = n0; // Nl = normal da mecha, igual entre fios vizinhos
  float x = clamp(h.uv.x, -.96, .96) * .55, rn = h.col.w, lk = floor(h.uv.y + 1e-4), t = saturate(h.uv.y - lk), rl = hash1(lk * 1.37 + 3.1), r2 = fract(rn * 17.31), xi = hash1(h.P.x * 917.3 + h.P.y * 331.7 + h.P.z * 577.1);
  float3 c = mix(m.base.rgb, m.p0.rgb, saturate(smoothstep(.05, 1.0, t) * .8 + (rl - .5) * .25 + (r2 - .5) * .22)); float v = m.p0.w; c *= 1 + v * ((rn - .5) * .5 + (rl - .5) * .35); c *= mix(1 - m.p1.z, 1.0, smoothstep(0.0, .30, t));
  float3 N = normalize(mix(n0 * sqrt(1 - x * x) + b * x, Nl, .5)); float jit = (r2 - .5) * .06, longe = saturate(h.pix / .0009); // de longe o brilho alarga: menos faisca
  if (xi < m.p1.x) { // TRT: atravessa, bate no fundo e volta tingido; mais largo e deslocado para a ponta
    s.metal = 1; s.base = min(sqrt(c) * .75, .9); s.rough = min(m.pbr.x * 1.45 + .10 * longe, .8); s.N = normalize(N + T * (.11 + jit)); s.trans = 0; s.coat = 0; }
  else { s.rough = m.pbr.x + .14 * longe; float k = 1 / (1 - m.p1.x * .6); s.base = min(c * k, .85); s.metal = 0; s.trans = min(mix(c, sqrt(c), .35) * m.p1.y * k, .8); s.N = normalize(N + T * (-.07 + jit)); }
}
void shade_cabelo(thread Surf& s, thread const Hit& h, device const MatGPU& m, constant FrameGPU& f, TexArr tex) {
  int k = m.id.x;
  if (k == 300) cabeloFio(s, h, m);
  else if (k == 302) { float n = vnoise(h.Po * float3(1.4, .5, 1.4)); s.base = m.base.rgb * (.5 + .8 * n); s.spec = .1; s.rough = .8; } // forro sob os fios
  else if (k == 303) { float n = fbm(h.Po * .22, 3) - .5, w = sin((h.uv.x + .12 * n) * 60) * .5; float g = saturate(1.4 - h.pix / .0008); s.base = m.base.rgb * (1 + .25 * n + .05 * w * g); s.rough = m.pbr.x + .08 * n; bumpObj(s, h, noiseGrad(h.Po, 5.0, 2) * .6); } // fita de cetim
  else if (k == 304) { s.base = m.base.rgb * (.94 + .12 * vnoise(h.Po * .7)); }
}
