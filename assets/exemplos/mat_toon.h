// Take giratorio: personagens a tinta, folhagem em guache, lago e ceu de chuva. kinds 500-599
inline float3 tH(uint c) { float3 s = float3((c >> 16) & 255, (c >> 8) & 255, c & 255) / 255; return select(pow((s + .055) / 1.055, float3(2.4)), s / 12.92, s <= .04045); }
inline float tRidge(float a, float fr, float sd) { return fbm(float3(a * fr + sd, sd, 0), 5); }
float3 skyPaint(float3 d, constant FrameGPU& f) {
  float e = max(d.y, 0.0), a = d.x / max(.15, abs(d.z)) + (d.z > 0 ? 3 : 0); float px = 1.6e-4;
  float w = fbm(float3(a * 5, e * 26, 1), 4) * .75 + fbm(float3(a * 14, e * 60, 7), 3) * .25; float g = w + (e - .05) * 1.2;
  float3 c = tH(0xA9C9D6); c = mix(c, tH(0x86ADC2), smoothstep(.42, .445, g)); c = mix(c, tH(0x6A93AE), smoothstep(.50, .53, g)); c = mix(c, tH(0x537B99), smoothstep(.58, .61, g)); c = mix(c, tH(0x426684), smoothstep(.67, .72, g));
  float r1 = .030 + .050 * tRidge(a, 3.2, 3) + .030 * exp(-pow((a - .19) * 7, 2.0)), r2 = .014 + .040 * tRidge(a, 5.5, 21) + .018 * exp(-pow((a + .22) * 6, 2.0)), r3 = .004 + .020 * tRidge(a, 13, 40) + .010 * tRidge(a, 70, 44), r4 = .001 + .012 * tRidge(a, 24, 60) + .009 * tRidge(a, 110, 64);
  float n = fbm(float3(a * 60, e * 160, 3), 3); 
  c = mix(c, mix(tH(0x7FA6BB), tH(0x5F88A3), smoothstep(.0, .05, e) * .7 + .3 * step(.5, n)), smoothstep(-px, px, r1 - e));
  c = mix(c, mix(tH(0x6D98A8), tH(0x42708A), smoothstep(.0, .035, e) * .75 + .25 * step(.52, n)), smoothstep(-px, px, r2 - e));
  c = mix(c, mix(tH(0x4F7F86), tH(0x2F5F6C), step(.47, n)), smoothstep(-px * 2, px * 2, r3 - e));
  c = mix(c, mix(tH(0x2F6460), tH(0x1C4650), step(.5, n)), smoothstep(-px * 2, px * 2, r4 - e));
  return mix(tH(0x86AEBB), c, smoothstep(-.002, .011, e)); }
void shade_toon(thread Surf& s, thread const Hit& h, device const MatGPU& m, constant FrameGPU& f, TexArr tex) { int k = h.kind; float3 b = s.base; float lum = luma(b);
  if (k == 500) { s.shade = mix(float3(lum), b, 1.12) * float3(.52, .55, .70); s.shade = max(s.shade, b * .3); return; }
  if (k == 501) { s.shade = b * float3(.80, .56, .52); return; }                                        // pele: sombra quente
  if (k == 502) { float3 n = h.back ? -s.N : s.N, L = f.sunDir.xyz; float t = .42 * dot(n, L) + .22 * n.y + .36 + (h.col.x - .5) * .30 + (h.col.y - .5) * .34; const float3 c0 = tH(0x0C4743), c1 = tH(0x146052), c2 = tH(0x2A7746), c3 = tH(0x5C9A4C), c4 = tH(0x95BC5C);
    float3 c = mix(c0, c1, smoothstep(.20, .23, t)); c = mix(c, c2, smoothstep(.38, .41, t)); c = mix(c, c3, smoothstep(.56, .59, t)); c = mix(c, c4, smoothstep(.76, .79, t)); if (h.col.z > .985 && t > .5) c = tH(0xB77B62); s.flat = true; s.base = c; s.emit = 0; return; }
  if (k == 503) { float T = f.sky.w; float2 p = h.P.xz; float ring = 0; float2 gr = 0; for (int l = 0; l < 3; l++) { float cs = l == 0 ? .62 : l == 1 ? .47 : .85; float2 q = p / cs + l * 7.3; float2 id = floor(q); float r1 = hash1(float3(id, l)), r2 = hash1(float3(id, l + 9)), r3 = hash1(float3(id, l + 19)); float ph = fract(T / 1.25 + r3); float2 c = (q - id - .5 - (float2(r1, r2) - .5) * .4) * cs; float r = length(c), R = .02 + .20 * ph; float a = (1 - ph) * (1 - ph); float dl = abs(r - R); ring = max(ring, a * smoothstep(.022, .008, dl)); gr += c / max(r, 1e-3) * a * smoothstep(.05, .0, dl) * sin((r - R) * 60) * .05; }
    float far = smoothstep(9., 40., h.dist); float2 w = float2(fbm(float3(p * float2(1.2, 5), 1), 3), fbm(float3(p * float2(1.2, 5), 8), 3)) - .5; s.N = normalize(float3(gr.x + w.x * .02, 1, gr.y + w.y * .05)); s.flat = true;
    float3 c = mix(tH(0x2F6076), tH(0x7FAABB), far); c = mix(c, tH(0xE3F2F2), ring * .9 * (1 - far)); float mist = smoothstep(25., 260., h.dist); c = mix(c, tH(0x86AEBB), mist); s.base = c; s.mirror = mix(mix(.62, .80, far), .25, mist) * (1 - ring * .8 * (1 - far)); s.emit = 0; return; }
  if (k == 505) { float3 w = mix(float3(lum), b, 1.15); s.shade = w * float3(.74, .53, .43); return; }  // interior aquecido pelo abajur
  if (k == 506) { s.flat = true; return; }
  if (k == 508) { s.shade = b * float3(.50, .44, .52); float a = atan2(h.Po.x, h.Po.z + .028); float w = .024 * smoothstep(.30, .75, vnoise(float3(a * 11, 3, 0))); float br = smoothstep(.003, -.003, abs(h.Po.y - 1.565 - .012 * sin(a * 3)) - w); s.base = mix(b, b * 1.45 + .012, br * smoothstep(.1, .2, dot(s.N, f.sunDir.xyz))); return; }
}
