#include <metal_stdlib>
using namespace metal; using namespace raytracing;
//@include engine/shared.h
//@include engine/shade_common.h
typedef array<texture2d<float>, 16> TexArr;
//@MODULES
typedef intersector<triangle_data, instancing, primitive_motion, instance_motion> Isect;
typedef acceleration_structure<instancing, primitive_motion, instance_motion> AS;
constexpr sampler rep3(filter::linear, address::repeat);
constexpr sampler envS(filter::linear, s_address::repeat, t_address::clamp_to_edge);

// ---------- random numbers: Halton + Cranley-Patterson, then PCG ----------
struct RngS { uint px, idx, dim, st; };
inline float halton(uint i, uint b) { float f = 1, r = 0; float ib = 1.0 / float(b); while (i > 0) { f *= ib; r += f * float(i % b); i /= b; } return r; }
constant uint PRIMES[14] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43};
inline float rndp(thread RngS& r) { r.st = pcg(r.st); return u2f(r.st); }
inline float rnd(thread RngS& r) { uint d = r.dim++; if (d < 14) return fract(halton(r.idx + 1, PRIMES[d]) + u2f(pcg(r.px + d * 7919u))); r.st = pcg(r.st); return u2f(r.st); }

// ---------- sky ----------
float3 skyCol(float3 d, constant FrameGPU& f, bool cir) {
  float3 s = f.sunDir.xyz; float c = dot(d, s); float2 dz = normalize(d.xz + 1e-5), sz = normalize(s.xz);
  float az = smoothstep(-1.0, 1.0, dot(dz, sz)); float y = max(d.y, 0.0);
  float3 hor = mix(f.skyAnti.rgb, f.skyHor.rgb, az * az);
  float3 col = mix(hor, f.skyZen.rgb, 1 - exp(-y * f.skyHor.w));
  float g = saturate(c); float k = f.skySun.w;
  float flat_ = exp(-y * 5.0);
  col += f.skySun.rgb * (.22 * pow(g, k * .55) * (.35 + .65 * flat_) + .32 * pow(g, k * 6) + .8 * pow(g, k * 60));
  if (cir && f.cloud2.z > 0 && d.y > .015) {
    float2 q = d.xz / (d.y + .06); float2 st = float2(q.x * .5 + q.y * .25, q.y * 1.7 - q.x * .5) + f.cloud1.xy * 2e-5;
    float n = fbm(float3(st * 1.3, 3.1 + f.origin.w * .002), 5), m = fbm(float3(st * 5.0 + n * 3, 9.7), 4);
    float a = smoothstep(.48, .80, n * .75 + m * .3) * f.cloud2.z * smoothstep(.015, .16, d.y);
    float3 lit = f.skySun.rgb * (.30 + 1.1 * pow(g, 5)) + f.skyHor.rgb * .45 + f.skyZen.rgb * .3;
    col = mix(col, lit, a * .65);
  }
  if (d.y < 0) col = mix(col, f.ground.rgb, smoothstep(0.0, -.12, d.y));
  return col;
}
inline float hg(float c, float g) { float q = 1 + g * g - 2 * g * c; return (1 - g * g) / (12.566 * q * sqrt(q)); }

// ---------- clouds ----------
float cloudD(float3 p, constant FrameGPU& f, texture3d<float> nz, float lodDist) {
  float h = (p.y - f.cloud0.x) / (f.cloud0.y - f.cloud0.x); if (h <= 0 || h >= 1) return 0;
  float3 q = p; q.xz += f.cloud1.xy; float is = 1 / f.cloud1.z;
  if (f.user[1].w > 0) { float r = nz.sample(rep3, float3(q.x * is * .55, .71, q.z * is * .55), level(0)).r; h /= mix(1 - f.user[1].w, 1.0, smoothstep(.42, .72, r)); if (h >= 1) return 0; } // user[1].w: relief 0..1
  float cov = f.cloud0.z + (nz.sample(rep3, float3(q.x * is * .21, .37, q.z * is * .21), level(0)).r - .5) * .85;
  float4 n = nz.sample(rep3, float3(q.x, q.y * 1.15, q.z) * is, level(0));
  float w = n.g * .6 + n.b * .28 + n.a * .12;
  float shape = saturate((n.r - (w - 1) * .75) / (1 + .75) ) ;
  float prof = smoothstep(0.0, .12, h) * (1 - smoothstep(.35, 1.0, h) * .62);
  float d = saturate((shape * prof - (1 - cov)) / max(cov, .05)); d *= smoothstep(1.0, .82, h);
  if (d <= 0) return 0;
  float4 e = nz.sample(rep3, q * is * 7.3 + .3, level(0)); float ew = e.g * .55 + e.b * .3 + e.a * .15;
  if (lodDist < 2500) { float4 e2 = nz.sample(rep3, q * is * 47.0, level(0)); float k = 1 - smoothstep(600.0, 2500.0, lodDist); ew = mix(ew, ew * .55 + (e2.g * .6 + e2.b * .4) * .45, k); }
  float er = mix(1 - ew, ew, saturate(h * 5)); // wispy base, billowy top
  d = saturate((d - (1 - ew) * f.cloud1.w * (1 - d * .55)) / (1 - f.cloud1.w * .5));
  (void)er; return d * (.45 + .8 * h);
}
float cloudTau(float3 p, constant FrameGPU& f, texture3d<float> nz, float jit, float maxD, int steps) {
  float3 s = f.sunDir.xyz; float t = 0, tau = 0, dt = maxD / (pow(1.9, float(steps)) - 1) * .9;
  for (int i = 0; i < steps; i++) { float3 q = p + s * (t + dt * jit); if (q.y > f.cloud0.y) break; tau += cloudD(q, f, nz, i < 2 ? 1500 : 1e5) * dt; t += dt; dt *= 1.9; }
  return tau * f.cloud0.w;
}
float cloudShadow(float3 p, constant FrameGPU& f, texture3d<float> nz, float jit) { // sun transmittance at a surface point
  if (f.cloud2.w < .5 || p.y > f.cloud0.y) return 1; float3 s = f.sunDir.xyz; float t0 = 0; if (p.y < f.cloud0.x) { t0 = (f.cloud0.x - p.y) / max(s.y, .02); if (t0 > 25000) return 1; }
  return exp(-cloudTau(p + s * t0, f, nz, jit, 4200, 6) * .55);
}
struct Vol { float3 L; float T; };
float fogOD(float3 o, float3 d, float t, constant FrameGPU& f) { float H = f.fog.y, a = f.fog.x * exp(-max(o.y, -500.0) / H); float k = d.y / H; return abs(k * t) < 1e-3 ? a * t : a * (1 - exp(-clamp(k * t, -40.0, 40.0))) / k; }
float3 fogCol(float3 d, constant FrameGPU& f) { float3 dh = normalize(float3(d.x, max(d.y, .015), d.z)); float c = saturate(dot(d, f.sunDir.xyz)); return skyCol(dh, f, false) * f.fog.z + f.skySun.rgb * f.fog.w * .25 * pow(c, 6); }
// one cloud bank near the heroes: user[0] = centre + extinction, user[1].xyz = radii
float bankD(float3 p, constant FrameGPU& f, texture3d<float> nz) {
  float3 q = (p - f.user[0].xyz) / f.user[1].xyz; float r = length(q); if (r > 1.25) return 0; float3 w = p - f.user[0].xyz;
  float4 a = nz.sample(rep3, w / 330 + .37, level(0)), b = nz.sample(rep3, w / 92 + .11, level(0)), c = nz.sample(rep3, w / 23 + .53, level(0)); // billows: Worley octaves, each one eats into the previous
  float n = a.g * .62 + a.b * .38, m = b.g * .6 + b.b * .4, k = c.g * .6 + c.b * .4; float e = 1.06 - r + (n - .52) * 1.7; if (e <= 0) return 0;
  e -= (1 - m) * .34; e -= (1 - k) * .13; return smoothstep(0.0, .10, e); }
Vol march(float3 o, float3 d, float tHit, constant FrameGPU& f, texture3d<float> nz, float jit, float jit2, int maxSteps) {
  Vol v{float3(0), 1}; float tEnd = min(tHit, f.cloud2.x); bool sky = tHit > 1e8;
  float tm = 0, wm = 0;
  if (f.user[0].w > 0) {
    float3 q = (o - f.user[0].xyz) / f.user[1].xyz, e = d / f.user[1].xyz; float A = dot(e, e), B = dot(q, e), C = dot(q, q) - 1.56, D = B * B - A * C;
    if (D > 0) { D = sqrt(D); float t0 = max((-B - D) / A, 0.0), t1 = min((-B + D) / A, tEnd); int N = 64; float dt = (t1 - t0) / N; float cs = dot(d, f.sunDir.xyz);
      float ph[3] = {mix(hg(cs, .78), hg(cs, -.25), .35), mix(hg(cs, .5), hg(cs, -.15), .35), mix(hg(cs, .25), hg(cs, -.05), .4)};
      if (dt > 0) for (int i = 0; i < N; i++) { float t = t0 + dt * (i + jit); float3 p = o + d * t; float den = bankD(p, f, nz); if (den <= 0) continue;
        float tau = 0, st = 2.5, x = 0; for (int j = 0; j < 6; j++) { tau += bankD(p + f.sunDir.xyz * (x + st * jit2), f, nz) * st; x += st; st *= 1.9; } tau *= f.user[0].w; float h = saturate((p.y - f.user[0].y) / f.user[1].y * .5 + .5);
        float3 sc = mix(f.sunCol.rgb, dot(f.sunCol.rgb, float3(.3, .6, .1)) * float3(1.05, .92, .95), .42);
        float lam = saturate(.5 + (den - bankD(p + f.sunDir.xyz * 9, f, nz)) * .9), up = saturate(.5 + (den - bankD(p + float3(0, 11, 0), f, nz)) * .8); // relief: which side of the billow this is
        float3 S = sc * (exp(-tau * .9) * .17 + exp(-tau * .22) * .05 + ph[0] * exp(-tau) * .5) * (.25 + 1.25 * lam) + mix(f.skyAnti.rgb * .30 + f.ground.rgb * .2, f.skyZen.rgb * 1.15 + f.skyAnti.rgb * .25, up) * f.cloud2.y * (.45 + .55 * h) * .62;
        float Ts = exp(-den * f.user[0].w * dt), w = v.T * (1 - Ts); v.L += w * S; tm += w * t; wm += w; v.T *= Ts; if (v.T < .01) { v.T = 0; break; } } }
  }
  if (f.cloud2.w > .5 && v.T > 0) {
    float a = (f.cloud0.x - o.y) / d.y, b = (f.cloud0.y - o.y) / d.y; if (abs(d.y) < 1e-5) { a = o.y > f.cloud0.x && o.y < f.cloud0.y ? -1 : 1e9; b = 1e9; }
    float t0 = max(min(a, b), 0.0), t1 = min(max(a, b), tEnd);
    if (t1 > t0) {
      float cs = dot(d, f.sunDir.xyz); float amb0 = f.cloud2.y; float3 ambT = (f.skyZen.rgb * .75 + f.skyHor.rgb * .22 + f.skyAnti.rgb * .3) * amb0, ambB = (f.ground.rgb * .5 + f.skyAnti.rgb * .25) * amb0;
      float ph[3] = {mix(hg(cs, .78), hg(cs, -.25), .35), mix(hg(cs, .5), hg(cs, -.15), .35), mix(hg(cs, .25), hg(cs, -.05), .4)};
      float t = t0, dt0 = max(9.0, t0 * .013) * 1.7; t += dt0 * jit;
      for (int i = 0; i < maxSteps && t < t1; i++) {
        float dt = max(9.0, t * .013) * 1.0; float3 p = o + d * t; float den = cloudD(p, f, nz, t);
        if (den > 0) {
          float ext = den * f.cloud0.w; float tau = cloudTau(p, f, nz, jit2, 3000, 5); float h = saturate((p.y - f.cloud0.x) / (f.cloud0.y - f.cloud0.x));
          float3 S = f.sunCol.rgb * (ph[0] * exp(-tau) + ph[1] * .62 * exp(-tau * .32) + ph[2] * .42 * exp(-tau * .09)) * 1.15;
          S += mix(ambB, ambT, h) * (.35 + .65 * h) * mix(1.0, .55, saturate(den));
          if (f.user[1].w > 0) { // same relief shading as the bank, strongest away from the sun (front lit), where phase functions alone look flat
            float k = clamp(t * .02, 18.0, 160.0), lam = saturate(.5 + (den - cloudD(p + f.sunDir.xyz * k, f, nz, t)) * 1.5), up = saturate(.5 + (den - cloudD(p + float3(0, k, 0), f, nz, t)) * 1.5); float back = smoothstep(.55, -.25, cs);
            float3 sc = mix(f.sunCol.rgb, dot(f.sunCol.rgb, float3(.3, .6, .1)) * float3(1.05, .92, .95), .42); float3 S2 = sc * (exp(-tau * .55) * .15 + exp(-tau * .12) * .075) * (.20 + 1.3 * lam) + mix(f.skyAnti.rgb * .30 + f.ground.rgb * .2, f.skyZen.rgb * 1.15 + f.skyAnti.rgb * .25, up) * amb0 * (.45 + .55 * h) * .62; S = mix(S, S2, back); }
          float Ts = exp(-ext * dt), w = v.T * (1 - Ts); v.L += w * S; tm += w * t; wm += w; v.T *= Ts; if (v.T < .01) { v.T = 0; break; }
          t += dt;
        } else t += dt * 1.7;
      }
    }
  }
  if (f.fog.x > 0) {
    float3 fc = fogCol(d, f);
    if (wm > 0) { float Tf = exp(-fogOD(o, d, tm / wm, f)); v.L = v.L * Tf + fc * (1 - Tf) * wm; }
    if (!sky) { float Tf = exp(-fogOD(o, d, tHit, f)); v.L += v.T * fc * (1 - Tf); v.T *= Tf; }
  }
  return v;
}

  float3 nH(int3 c, int per) { c = ((c % per) + per) % per; uint h = pcg(uint(c.x) + 131u * uint(c.y) + 17161u * uint(c.z) + uint(per) * 977u); return float3(u2f(h), u2f(pcg(h)), u2f(pcg(h + 77u))); }
  float nW(float3 q, int per) { q *= per; int3 c = int3(floor(q)); float m = 9; for (int z = -1; z < 2; z++) for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { int3 k = c + int3(x, y, z); float3 r = float3(k) + nH(k, per) - q; m = min(m, dot(r, r)); } return 1 - saturate(sqrt(m)); }
  float nG(float3 q, int per) { q *= per; int3 c = int3(floor(q)); float3 f = q - float3(c), u = f * f * f * (f * (f * 6 - 15) + 10); float v[8]; for (int i = 0; i < 8; i++) { int3 k = int3(i & 1, (i >> 1) & 1, i >> 2); v[i] = dot(normalize(nH(c + k, per) * 2 - 1), f - float3(k)); }
    return mix(mix(mix(v[0], v[1], u.x), mix(v[2], v[3], u.x), u.y), mix(mix(v[4], v[5], u.x), mix(v[6], v[7], u.x), u.y), u.z); }
kernel void noise3D(texture3d<float, access::write> o [[texture(0)]], uint3 g [[thread_position_in_grid]]) {
  float3 p = (float3(g) + .5) / 128.0;
  float pf = 0, a = 1, n = 0; int per = 4; for (int i = 0; i < 5; i++) { pf += a * nG(p, per); n += a; a *= .5; per *= 2; } pf = saturate(pf / n * 1.6 + .5);
  float w0 = nW(p, 4) * .625 + nW(p, 8) * .25 + nW(p, 16) * .125, w1 = nW(p, 8) * .625 + nW(p, 16) * .25 + nW(p, 32) * .125, w2 = nW(p, 16) * .6 + nW(p, 32) * .4;
  float pw = saturate(mix(pf, 1.0, w0 * .75) * 1.0 - (1 - w0) * .22);
  o.write(float4(pw, w0, w1, w2), g);
}
kernel void envMap(texture2d<float, access::write> o [[texture(0)]], texture3d<float> nz [[texture(1)]], constant FrameGPU& f [[buffer(0)]], uint2 g [[thread_position_in_grid]]) {
  float2 u = (float2(g) + .5) / float2(o.get_width(), o.get_height()); float ph = u.x * 6.2831853, th = u.y * 3.14159265; float3 d = float3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph));
  Vol v = march(f.origin.xyz, d, 1e9, f, nz, .5, .5, 70); o.write(float4(min(skyCol(d, f, true) * v.T + v.L, 30.0), 1), g);
}
inline float3 envLook(texture2d<float> env, float3 d) { return env.sample(envS, float2(atan2(d.z, d.x) / 6.2831853 + 1, acos(clamp(d.y, -1.0, 1.0)) / 3.14159265), level(0)).rgb; }

// ---------- bsdf ----------
inline void basis(float3 n, thread float3& t, thread float3& b) { float s = n.z >= 0 ? 1 : -1, a = -1 / (s + n.z), c = n.x * n.y * a; t = float3(1 + s * n.x * n.x * a, s * c, -s * n.x); b = float3(c, s + n.y * n.y * a, -n.y); }
inline float D_ggx(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1) + 1; return a2 / (3.14159265 * d * d); }
inline float V_smith(float nl, float nv, float a) { float a2 = a * a; return .5 / max(1e-5, nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2)); }
inline float3 fres(float3 f0, float c) { float k = 1 - c; float k2 = k * k; return f0 + (1 - f0) * (k2 * k2 * k); }
float3 evalB(thread const Surf& s, float3 V, float3 L) { // f*cos
  float nl = dot(s.N, L), nv = max(dot(s.N, V), 1e-3); float3 r = 0; float kd = 1 - s.metal;
  if (nl <= 0) return s.trans * kd * (-nl) / 3.14159265;
  float3 H = normalize(V + L); float nh = saturate(dot(s.N, H)), vh = saturate(dot(V, H)); float3 f0 = mix(float3(.08 * s.spec), s.base, s.metal); float a = max(s.rough * s.rough, .002);
  float3 F = fres(f0, vh); r = s.base * kd * (1 - F) / 3.14159265 + F * D_ggx(nh, a) * V_smith(nl, nv, a);
  if (s.coat > 0) { float ac = max(s.coatRough * s.coatRough, .002); float Fc = fres(float3(.04), vh).x * s.coat; r = r * (1 - Fc) + Fc * D_ggx(nh, ac) * V_smith(nl, nv, ac); }
  return r * nl;
}
struct ShadeCtx { device const InstGPU* inst; device const GeomGPU* geom; device const MatGPU* mats; };
bool surface(thread const Isect::result_type& h, float3 ro, float3 rd, float time, thread const ShadeCtx& c, constant FrameGPU& f, TexArr tex, thread Surf& s, thread Hit& H, thread int& flags, float cone) {
  device const InstGPU& I = c.inst[h.instance_id]; device const GeomGPU& G = c.geom[I.info.x]; uint p = h.primitive_id; uint i0 = G.idx[p * 3], i1 = G.idx[p * 3 + 1], i2 = G.idx[p * 3 + 2];
  float2 b = h.triangle_barycentric_coord; float w = 1 - b.x - b.y; float4 r0 = mix(I.a[0], I.b[0], time), r1 = mix(I.a[1], I.b[1], time), r2 = mix(I.a[2], I.b[2], time);
  float3 q0 = mix(float3(G.P0[i0]), float3(G.P1[i0]), time), q1 = mix(float3(G.P0[i1]), float3(G.P1[i1]), time), q2 = mix(float3(G.P0[i2]), float3(G.P1[i2]), time);
  float3 Po = q0 * w + q1 * b.x + q2 * b.y, No = float3(G.N[i0]) * w + float3(G.N[i1]) * b.x + float3(G.N[i2]) * b.y, Go = cross(q1 - q0, q2 - q0);
  H.r0 = float3(r0.x, r1.x, r2.x); H.r1 = float3(r0.y, r1.y, r2.y); H.r2 = float3(r0.z, r1.z, r2.z);
  float3 c0 = cross(H.r1, H.r2), c1 = cross(H.r2, H.r0), c2 = cross(H.r0, H.r1); float sg = dot(H.r0, c0) < 0 ? -1 : 1; // inverse transpose
  float3 Ng = normalize((c0 * Go.x + c1 * Go.y + c2 * Go.z) * sg), N = normalize((c0 * No.x + c1 * No.y + c2 * No.z) * sg);
  H.P = Po.x * H.r0 + Po.y * H.r1 + Po.z * H.r2 + float3(r0.w, r1.w, r2.w); H.Po = Po; H.V = -rd; H.uv = G.uv[i0] * w + G.uv[i1] * b.x + G.uv[i2] * b.y; H.col = G.col[i0] * w + G.col[i1] * b.x + G.col[i2] * b.y;
  if (dot(N, Ng) < 0) Ng = -Ng; H.back = dot(Ng, rd) > 0; if (H.back) { Ng = -Ng; N = -N; } H.Ng = Ng; H.seed = I.extra.x; H.dist = h.distance; H.pix = h.distance * cone; H.prim = p;
  device const MatGPU& m = c.mats[G.mat[p]]; H.kind = m.id.x; flags = m.id.z;
  s.base = m.base.rgb * H.col.rgb; s.rough = m.pbr.x; s.metal = m.pbr.y; s.spec = m.pbr.z; s.coat = m.pbr.w; s.coatRough = m.sss.w; s.trans = m.trans.rgb; s.sss = m.trans.w; s.sssR = m.sss.rgb; s.emit = m.emit.rgb; s.N = N;
  if (m.id.y >= 0) s.base *= tex[m.id.y].sample(smpLin, H.uv, level(max(0.0, log2(max(1e-6, m.p1.w * H.pix))))).rgb;
  switch (m.id.x / 100) {
//@DISPATCH
    default: break; }
  float nv = dot(s.N, H.V); if (nv < .02) s.N = normalize(s.N + H.V * (.02 - nv + 1e-3));
  return true;
}
struct Out { float3 L, alb, N; float z; };

kernel void pathtrace(AS as [[buffer(0)]], constant FrameGPU& f [[buffer(1)]], device const InstGPU* inst [[buffer(2)]], device const GeomGPU* geom [[buffer(3)]], device const MatGPU* mats [[buffer(4)]], device const LightGPU* lights [[buffer(5)]],
  device float4* A [[buffer(6)]], device float4* B [[buffer(7)]], device float4* C [[buffer(8)]], device float* D [[buffer(9)]], texture3d<float> nz [[texture(0)]], texture2d<float> env [[texture(1)]], TexArr tex [[texture(2)]], uint2 g [[thread_position_in_grid]]) {
  uint pi = g.y * f.size.x + g.x; Isect I; I.assume_geometry_type(geometry_type::triangle); I.force_opacity(forced_opacity::opaque);
  Isect SI = I; SI.accept_any_intersection(true); ShadeCtx cx{inst, geom, mats};
  bool transp = f.user[3].w > 0; float cov = 0; float4 sa = 0, sb = 0, sc = 0; Vol cv; float cvT = -1; int cvAge = 1000; float cone = 2 * f.cam[0].fwd.w / float(f.size.y);
  for (uint k = 0; k < f.size.w; k++) {
    RngS R{pcg(pi + pcg(f.opt.z)), f.size.z + k, 0, 0}; R.st = pcg(R.px ^ pcg(R.idx * 9781u + 13u));
    float jx = rnd(R), jy = rnd(R), tm = rnd(R), lu = rnd(R), lv = rnd(R); // tent-ish pixel filter
    float2 px = float2(g) + .5 + float2(jx - .5, jy - .5) * 1.25; float2 nd = float2(px.x / f.size.x * 2 - 1, 1 - px.y / f.size.y * 2);
    float3 cp = mix(f.cam[0].pos.xyz, f.cam[1].pos.xyz, tm), cr = normalize(mix(f.cam[0].right.xyz, f.cam[1].right.xyz, tm)), cu = normalize(mix(f.cam[0].up.xyz, f.cam[1].up.xyz, tm)), cf = normalize(mix(f.cam[0].fwd.xyz, f.cam[1].fwd.xyz, tm));
    float th = mix(f.cam[0].fwd.w, f.cam[1].fwd.w, tm), asp = float(f.size.x) / f.size.y, fd = mix(f.cam[0].pos.w, f.cam[1].pos.w, tm), lr = f.cam[0].right.w;
    float3 dir = cf + cr * nd.x * th * asp + cu * nd.y * th; float3 ro = cp, rd = normalize(dir);
    if (lr > 0) { float r = sqrt(lu) * lr, a = lv * 6.2831853; float3 lo = cr * r * cos(a) * .82 + cu * r * sin(a); float3 fp = cp + dir * fd; ro = cp + lo; rd = normalize(fp - ro); }
    float3 thr = 1, L = 0, alb = 1, nrm = 0; float z = 1e9; bool first = true, primary = true, hitS = !transp; int pass = 0; float tTot = 0;
    for (uint b = 0; b <= f.opt.x;) {
      ray r(ro, rd, 1e-4 * max(1.0, tTot * .02), 1e9); auto h = I.intersect(r, as, 0xFF, tm); bool miss = h.type == intersection_type::none; float t = miss ? 1e9 : h.distance;
      if (primary && !transp) {
        if (cvAge >= int(f.opt.w) || (cvT > 1e8) != (t > 1e8) || abs(cvT - t) > .06 * t || pass > 0) { cv = march(ro, rd, t, f, nz, rnd(R), rnd(R), 150); cvT = pass > 0 ? -1 : t; cvAge = 0; } cvAge++;
        L += thr * cv.L; thr *= cv.T; if (cv.T <= 0) { break; }
      }
      if (miss) { if (primary && transp) { if (!first) hitS = true; break; } float3 e; if (primary) { e = skyCol(rd, f, true); float c = dot(rd, f.sunDir.xyz); e += f.skySun.rgb * f.sunCol.w * smoothstep(f.sunDir.w, 1 - (1 - f.sunDir.w) * .8, c) * step(0.0, rd.y); } else e = min(envLook(env, rd), 12.0); L += thr * e; break; }
      Surf s; Hit H; int fl; surface(h, ro, rd, tm, cx, f, tex, s, H, fl, cone); tTot += t; float eps = 1e-4 + 2e-6 * tTot + 2e-7 * max3(abs(H.P.x), abs(H.P.y), abs(H.P.z));
      if (fl & 1) { // thin glass pane: reflect or pass
        float c = saturate(dot(H.V, s.N)); float F = .04 + .96 * pow(1 - c, 5.0); F = min(2 * F / (1 + F), 1.0) ; L += thr * s.emit;
        if (transp && primary) { L += thr * F * min(envLook(env, reflect(rd, s.N)), 4.0); thr *= s.base * (1 - F); ro = H.P - H.Ng * eps; if (++pass > 10) break; continue; } // no split: a reflected sample would punch a hole in the alpha
        if (rnd(R) < F) { ro = H.P + H.Ng * eps; rd = reflect(rd, s.N); primary = false; b++; } else { thr *= s.base; ro = H.P - H.Ng * eps; if (++pass > 10) break; }
        continue; }
      if (first) { first = false; hitS = true; alb = mix(s.base + s.trans * .5, float3(1), s.metal * .0); nrm = s.N; z = tTot; }
      L += thr * s.emit; float3 V = H.V; float3 P = H.P + H.Ng * eps;
      // subsurface: move the diffuse exit point (Burley profile, disc probe)
      bool sssHit = false; Surf sd = s; float3 Pd = P;
      if (s.sss > 0 && rndp(R) < s.sss && b < 2) {
        float3 d3 = max(s.sssR, 1e-6); int ch = min(int(rndp(R) * 3), 2); float dd = d3[ch]; float u = rndp(R), rr = -log(1 - rndp(R) * .998) * (u < .25 ? dd : 3 * dd), an = rndp(R) * 6.2831853; float3 T, Bt; basis(H.Ng, T, Bt);
        float mx = 9 * dd; float3 o2 = H.P + (T * cos(an) + Bt * sin(an)) * rr + H.Ng * mx * .5; ray pr(o2, -H.Ng, 0, mx); auto ph = I.intersect(pr, as, 0xFF, tm);
        if (ph.type != intersection_type::none && ph.instance_id == h.instance_id) { Surf s2; Hit H2; int f2; surface(ph, o2, -H.Ng, tm, cx, f, tex, s2, H2, f2, cone);
          if (s2.sss > 0) { float3 pr3 = (exp(-rr / d3) + exp(-rr / (3 * d3))) / d3; float av = (pr3.x + pr3.y + pr3.z) / 3; thr *= mix(float3(1), min(pr3 / max(av, 1e-9), 3.0), 1.0); sd = s2; sd.spec = 0; sd.coat = 0; sd.base = s.base; Pd = H2.P + H2.Ng * (eps + 1e-4); sssHit = true; if (dot(sd.N, s.N) < 0) sd.N = s.N; } } }
      // sun
      { float u1 = rnd(R), u2 = rnd(R); float ct = 1 - u1 * (1 - f.sunDir.w), st = sqrt(max(0.0, 1 - ct * ct)); float3 T, Bt; basis(f.sunDir.xyz, T, Bt); float3 l = normalize(f.sunDir.xyz * ct + (T * cos(6.2831853 * u2) + Bt * sin(6.2831853 * u2)) * st);
        float3 e = sssHit ? sd.base / 3.14159265 * max(0.0, dot(sd.N, l)) : evalB(s, V, l); if (sssHit) { Surf sp = s; sp.base = 0; sp.trans = 0; e += evalB(sp, V, l) * .0; }
        if (max3(e.x, e.y, e.z) > 1e-5) { bool behind = dot(H.Ng, l) < 0; float3 so = sssHit ? Pd : (behind ? H.P - H.Ng * eps : P); ray sr(so, l, 0, 1e8);
          auto q = SI.intersect(sr, as, MASK_S, tm); if (q.type == intersection_type::none) { float cs = b < 2 ? cloudShadow(H.P, f, nz, rnd(R)) : 1; float3 c = thr * e * f.sunCol.rgb * cs; if (b > 0) c = min(c, 8.0); L += c; } } }
      if (sssHit && !(s.spec <= 0)) { Surf sp = s; sp.base = 0; sp.trans = 0; float3 l = f.sunDir.xyz; float3 e = evalB(sp, V, l); if (max3(e.x, e.y, e.z) > 1e-4) { ray sr(P, l, 0, 1e8); if (SI.intersect(sr, as, MASK_S, tm).type == intersection_type::none) L += thr * e * f.sunCol.rgb * cloudShadow(H.P, f, nz, .5); } }
      // one area light
      if (f.opt.y > 0) { uint li = min(uint(rnd(R) * f.opt.y), f.opt.y - 1); device const LightGPU& q = lights[li]; float3 lp = q.pos.xyz + q.u.xyz * rnd(R) + q.v.xyz * rnd(R); float3 cr2 = cross(q.u.xyz, q.v.xyz); float ar = length(cr2); float3 ln = cr2 / ar; float3 so = sssHit ? Pd : P; float3 l = lp - so; float d2 = dot(l, l), dl = sqrt(d2); l /= dl; float cl = dot(ln, -l);
        if (cl > 0) { float3 e = sssHit ? sd.base / 3.14159265 * max(0.0, dot(sd.N, l)) : evalB(s, V, l); if (max3(e.x, e.y, e.z) > 1e-6) { if (!sssHit && dot(H.Ng, l) < 0) so = H.P - H.Ng * eps; ray sr(so, l, 0, dl * .999); if (SI.intersect(sr, as, MASK_S, tm).type == intersection_type::none) { float3 c = thr * e * q.emit.rgb * (cl * ar / max(d2, 1e-4) * f.opt.y); if (b > 0) c = min(c, 8.0); L += c; } } } }
      if (b == f.opt.x) break;
      // continue the path
      float3 f0 = mix(float3(.08 * s.spec), s.base, s.metal); float nv = saturate(dot(s.N, V)); float3 F = fres(f0, nv); float ws = luma(F) , wc = s.coat * fres(float3(.04), nv).x, wd = luma(s.base) * (1 - s.metal), wt = luma(s.trans) * (1 - s.metal); if (sssHit) wt = 0; float sum = ws + wc + wd + wt + 1e-5; float u = rnd(R) * sum, u1 = rnd(R), u2 = rnd(R); float3 nd2;
      if (u < ws + wc) { bool ct = u >= ws; float a = ct ? s.coatRough * s.coatRough : s.rough * s.rough; a = max(a, .002); float cth = sqrt((1 - u1) / (1 + (a * a - 1) * u1)), sth = sqrt(max(0.0, 1 - cth * cth)); float3 T, Bt; basis(s.N, T, Bt); float3 Hh = normalize(T * cos(6.2831853 * u2) * sth + Bt * sin(6.2831853 * u2) * sth + s.N * cth); nd2 = reflect(-V, Hh); float nl = dot(s.N, nd2); if (nl <= 0 || dot(H.Ng, nd2) <= 0) break;
        float vh = saturate(dot(V, Hh)), nh = saturate(dot(s.N, Hh)); float3 Fr = ct ? float3(fres(float3(.04), vh).x * s.coat) : fres(f0, vh); thr *= Fr * V_smith(nl, max(nv, 1e-3), a) * 4 * nl * vh / max(nh, 1e-3) * sum / (ct ? wc : ws); ro = P;
      } else { bool tr = u >= ws + wc + wd; float3 n = tr ? -s.N : (sssHit ? sd.N : s.N); float rr = sqrt(u1), an = 6.2831853 * u2; float3 T, Bt; basis(n, T, Bt); nd2 = normalize(T * rr * cos(an) + Bt * rr * sin(an) + n * sqrt(max(0.0, 1 - u1))); thr *= (tr ? s.trans : s.base) * (1 - s.metal) * sum / (tr ? wt : wd); ro = tr ? H.P - H.Ng * eps : (sssHit ? Pd : P); if (!tr && !sssHit && dot(nd2, H.Ng) < 0) nd2 = reflect(nd2, H.Ng); }
      rd = nd2; primary = false; b++;
      if (b > 1) { float q = min(max3(thr.x, thr.y, thr.z), .95); if (rnd(R) > q) break; thr /= q; }
    }
    if (any(isnan(L)) || any(isinf(L))) L = 0; L = min(L, 60.0); if (!hitS && luma(L) > 0) { hitS = true; float gl = saturate(luma(L) * 1.5); cov += gl; L /= max(gl, .02); alb = 1; float w_ = gl; sa += float4(L, luma(L) * luma(L)) * w_; sb += float4(alb, luma(L)) * w_; sc += float4(0, 0, 1, 1) * w_; continue; } if (!hitS) continue; cov += 1; float l = luma(L / (alb + .05)); sa += float4(L, l * l); sb += float4(alb, l); sc += float4(nrm, z > 1e8 ? 0 : 1 / z);
  }
  A[pi] += sa; B[pi] += sb; C[pi] += sc; D[pi] += cov;
}

// ---------- denoise + finish ----------
kernel void resolve(device const float4* A [[buffer(0)]], device const float4* B [[buffer(1)]], device const float4* C [[buffer(2)]], constant FrameGPU& f [[buffer(3)]], device const float* D [[buffer(4)]], texture2d<float, access::write> o [[texture(0)]], texture2d<float, access::write> fe [[texture(1)]], texture2d<float, access::write> al [[texture(2)]], uint2 g [[thread_position_in_grid]]) {
  uint i = g.y * f.size.x + g.x; float n = f.user[3].w > 0 ? D[i] : float(f.size.z); if (n <= 0) { o.write(float4(0), g); fe.write(float4(0, 0, 0, -9), g); al.write(float4(1), g); return; } float3 a = B[i].rgb / n + .05; float m = B[i].w / n, v = max(0.0, A[i].w / n - m * m) / n; o.write(float4(A[i].rgb / n / a, v), g); fe.write(C[i] / n, g); al.write(float4(a, 1), g);
}
kernel void atrous(texture2d<float> c [[texture(0)]], texture2d<float> fe [[texture(1)]], texture2d<float> al [[texture(2)]], texture2d<float, access::write> o [[texture(3)]], constant FrameGPU& f [[buffer(0)]], constant int& st [[buffer(1)]], uint2 g [[thread_position_in_grid]]) {
  int2 p = int2(g), S = int2(f.size.xy) - 1; float4 c0 = c.read(g), f0 = fe.read(g); float3 a0 = al.read(g).rgb; float l0 = luma(c0.rgb);
  float v = 0, vw = 0; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { float w = (2.0 - abs(x)) * (2.0 - abs(y)); v += w * c.read(uint2(clamp(p + int2(x, y), int2(0), S))).w; vw += w; } v /= vw;
  float sl = 1.0 / (f.post2.w * 2.6 * sqrt(v) + 1e-4); float3 s = c0.rgb; float sw = 1, sv = c0.w; const float K[3] = {1, .6667, .1667};
  for (int y = -2; y < 3; y++) for (int x = -2; x < 3; x++) { if (!x && !y) continue; int2 q = p + int2(x, y) * st; if (any(q < 0) || any(q > S)) continue; float4 c1 = c.read(uint2(q)), f1 = fe.read(uint2(q)); float3 a1 = al.read(uint2(q)).rgb;
    float3 dn = f0.xyz - f1.xyz, da = a0 - a1; float w = K[abs(x)] * K[abs(y)] * exp(-abs(luma(c1.rgb) - l0) * sl - dot(dn, dn) * 14 - abs(f0.w - f1.w) / (abs(f0.w) * .04 * st + 1e-5) - dot(da, da) * 60); s += c1.rgb * w; sv += c1.w * w * w; sw += w; }
  o.write(float4(s / sw, sv / (sw * sw)), g);
}
kernel void remod(texture2d<float> c [[texture(0)]], texture2d<float> al [[texture(1)]], texture2d<float, access::write> o [[texture(2)]], uint2 g [[thread_position_in_grid]]) { o.write(float4(c.read(g).rgb * al.read(g).rgb, 1), g); }
float3 bicub(texture2d<float> t, float2 uv, float lod) { float2 sz = float2(t.get_width(uint(lod)), t.get_height(uint(lod))); float2 p = uv * sz - .5, i = floor(p), x = p - i; float2 w0 = (1 - x) * (1 - x) * (1 - x) / 6, w1 = (4 - 6 * x * x + 3 * x * x * x) / 6, w3 = x * x * x / 6, w2 = 1 - w0 - w1 - w3; float2 g0 = w0 + w1, g1 = w2 + w3, h0 = (i - .5 + w1 / g0 + 0.0) / sz, h1 = (i + 1.5 + w3 / g1) / sz; constexpr sampler s(filter::linear, mip_filter::nearest, address::clamp_to_edge);
  return ((t.sample(s, h0, level(lod)).rgb * g0.x + t.sample(s, float2(h1.x, h0.y), level(lod)).rgb * g1.x) * g0.y + (t.sample(s, float2(h0.x, h1.y), level(lod)).rgb * g0.x + t.sample(s, h1, level(lod)).rgb * g1.x) * g1.y); }
float3 agx(float3 c) { // AgX (Troy Sobotka) polynomial fit, punchy look
  const float3x3 m = float3x3(float3(.842479062253094, .0423282422610123, .0423756549057051), float3(.0784335999999992, .878468636469772, .0784336), float3(.0792237451477643, .0791661274605434, .879142973793104));
  const float3x3 mi = float3x3(float3(1.19687900512017, -.0528968517574562, -.0529716355144438), float3(-.0980208811401368, 1.15190312990417, -.0980434501171241), float3(-.0990297440797205, -.0989611768448433, 1.15107367264116));
  c = m * max(c, 1e-8); c = clamp(log2(c), -12.47393, 4.026069); c = (c + 12.47393) / 16.5; float3 x2 = c * c, x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232;
  float l = luma(c); c = pow(max(c, 0.0), float3(1.18)); c = l * 0 + luma(c) + 1.28 * (c - luma(c)); c = mi * c; return saturate(c); } // display-encoded
kernel void finish(texture2d<float> t [[texture(0)]], texture2d<float, access::write> o [[texture(1)]], constant FrameGPU& f [[buffer(0)]], device const float* D [[buffer(1)]], uint2 g [[thread_position_in_grid]]) {
  float2 sz = float2(f.size.xy), uv = (float2(g) + .5) / sz; float3 c = t.read(g).rgb; float3 bl = 0; float w[7] = {0, .10, .16, .2, .2, .18, .16}; int n = min(7, int(t.get_num_mip_levels())); for (int i = 1; i < n; i++) bl += bicub(t, uv, float(i)) * w[i];
  c = mix(c, bl, f.post.z); float2 q = (uv - .5) * float2(1, sz.y / sz.x) * 2; c *= 1 - f.post2.x * smoothstep(.15, 1.25, dot(q, q)); c *= f.post.x; c = agx(c); float l = luma(c); c = max(0.0, l + (c - l) * f.post2.y); c = saturate((c - .42) * f.post2.z + .42);
  uint s = pcg(g.x + pcg(g.y + pcg(f.opt.z))); float gr = (u2f(s) + u2f(pcg(s)) - 1); float gr2 = (u2f(pcg(s + 5)) + u2f(pcg(s + 9)) - 1); c += (gr * .8 + float3(gr2, 0, -gr2) * .25) * f.post.w * (1 - .6 * l); c *= f.post.y; c += (u2f(pcg(s + 3)) - .5) / 255; float al = 1; if (f.user[3].w > 0) { al = saturate(D[g.y * f.size.x + g.x] / float(f.size.z)); float v = 1 - uv.y; al *= f.user[3].y > f.user[3].x ? smoothstep(f.user[3].x, f.user[3].y, v) : 1; if (al <= 0) c = 0; } o.write(float4(saturate(c), al), g);
}
