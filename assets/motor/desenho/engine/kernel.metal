#include <metal_stdlib>
using namespace metal; using namespace raytracing;
//@include engine/shared.h
//@include engine/shade_common.h
typedef array<texture2d<float>, 16> TexArr;
//@MODULES
typedef intersector<triangle_data, instancing, primitive_motion, instance_motion> Isect;
typedef acceleration_structure<instancing, primitive_motion, instance_motion> AS;

// ---------- random numbers: Halton + Cranley-Patterson, then PCG ----------
struct RngS { uint px, idx, dim, st; };
inline float halton(uint i, uint b) { float f = 1, r = 0; float ib = 1.0 / float(b); while (i > 0) { f *= ib; r += f * float(i % b); i /= b; } return r; }
constant uint PRIMES[14] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43};
inline float rnd(thread RngS& r) { uint d = r.dim++; if (d < 14) return fract(halton(r.idx + 1, PRIMES[d]) + u2f(pcg(r.px + d * 7919u))); r.st = pcg(r.st); return u2f(r.st); }

inline void basis(float3 n, thread float3& t, thread float3& b) { float s = n.z >= 0 ? 1 : -1, a = -1 / (s + n.z), c = n.x * n.y * a; t = float3(1 + s * n.x * n.x * a, s * c, -s * n.x); b = float3(c, s + n.y * n.y * a, -n.y); }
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
  s.base = m.base.rgb * H.col.rgb; s.rough = m.pbr.x; s.metal = m.pbr.y; s.spec = m.pbr.z; s.coat = m.pbr.w; s.coatRough = m.sss.w; s.trans = m.trans.rgb; s.sss = m.trans.w; s.sssR = m.sss.rgb; s.emit = m.emit.rgb; s.N = N; s.shade = -1; s.glint = 0; s.glintSize = 0; s.soft = .025; s.wob = 0; s.bias = 0; s.rim = 0; s.mirror = 0; s.flat = false;
  if (m.id.y >= 0) s.base *= tex[m.id.y].sample(smpLin, H.uv, level(max(0.0, log2(max(1e-6, m.p1.w * H.pix))))).rgb;
  switch (m.id.x / 100) {
//@DISPATCH
    default: break; }
  float nv = dot(s.N, H.V); if (nv < .02) s.N = normalize(s.N + H.V * (.02 - nv + 1e-3));
  return true;
}

// ---------- ink lines: probe rays around the sample look for another object, another part or a crease ----------
struct Probe { float t; uint key; float3 N; float w; bool bg; float ip; };
inline Probe probe(thread const Isect& I, AS as, thread const ShadeCtx& c, float3 ro, float3 rd, float tm) {
  Probe p; float t0 = 1e-4; p.t = 1e9; p.key = 0; p.N = 0; p.w = 0; p.bg = true; p.ip = 0; float acc = 0;
  for (int i = 0; i < 4; i++) { ray r(ro, rd, t0, 1e9); auto h = I.intersect(r, as, 0xFF, tm); if (h.type == intersection_type::none) return p;
    device const InstGPU& N = c.inst[h.instance_id]; device const GeomGPU& G = c.geom[N.info.x]; uint q = h.primitive_id; device const MatGPU& m = c.mats[G.mat[q]]; if (m.id.z & 1) { ro += rd * h.distance; acc += h.distance; t0 = 1e-3; continue; }
    uint i0 = G.idx[q * 3]; float2 b = h.triangle_barycentric_coord; p.t = acc + h.distance; p.w = m.ink.x; p.bg = m.id.z & 2; p.ip = m.emit.w; uint part = m.id.x / 100 == 2 ? 0u : uint(G.col[i0].w * 1023.0 + .5); /* plane: alpha is the wing chord */ p.key = pcg(h.instance_id * 2654435761u + part * 131u + 7u);
    p.N = normalize(float3(G.N[i0]) * (1 - b.x - b.y) + float3(G.N[G.idx[q * 3 + 1]]) * b.x + float3(G.N[G.idx[q * 3 + 2]]) * b.y); return p; }
  return p; }

// one hit -> cel colour
float3 cel(thread const Surf& s, thread const Hit& H, float lit, constant FrameGPU& f) {
  if (s.flat) return s.base + s.emit;
  float nl = dot(s.N, f.sunDir.xyz) - s.bias; if (s.wob > 0) nl += (fbm(H.Po * 9 / max(.05, H.dist * .12) + H.seed, 3) - .5) * 2 * s.wob;
  float3 sh = s.shade.x < 0 ? s.base * f.shadow.rgb : s.shade; float k = smoothstep(-s.soft, s.soft, nl) * lit; float3 c = mix(sh, s.base * f.light.rgb, k);
  float deep = smoothstep(-.45 - s.soft, -.45 + s.soft, nl); c = mix(c * .86, c, max(deep, k)); // third tone, away from the light
  float nv = saturate(dot(s.N, H.V));
  if (s.glintSize > 0) { float nh = saturate(dot(s.N, normalize(H.V + f.sunDir.xyz))); float e = 1 - s.glintSize * .12; c = mix(c, s.glint, smoothstep(e - .004, e + .004, nh) * lit); }
  if (s.rim > 0) { float r = smoothstep(.62, .68, 1 - nv) * smoothstep(-.25, .15, dot(s.N, f.sunDir.xyz)); c = mix(c, max(c, f.rim.rgb), r * s.rim * (.35 + .65 * lit)); }
  return c + s.emit; }

struct CamR { float3 cp, cr, cu, cf, ro; float th, asp, fd, lr; float2 sz; };
inline float3 camDir(thread const CamR& c, float2 q) { float2 nd = float2(q.x / c.sz.x * 2 - 1, 1 - q.y / c.sz.y * 2); float3 d = c.cf + c.cr * nd.x * c.th * c.asp + c.cu * nd.y * c.th; return normalize(c.lr > 0 ? c.cp + d * c.fd - c.ro : d); }

kernel void pathtrace(AS as [[buffer(0)]], constant FrameGPU& f [[buffer(1)]], device const InstGPU* inst [[buffer(2)]], device const GeomGPU* geom [[buffer(3)]], device const MatGPU* mats [[buffer(4)]],
  device float4* A [[buffer(6)]], device float4* B [[buffer(7)]], TexArr tex [[texture(2)]], uint2 g [[thread_position_in_grid]]) {
  uint pi = g.y * f.size.x + g.x; Isect I; I.assume_geometry_type(geometry_type::triangle); I.force_opacity(forced_opacity::opaque); Isect SI = I; SI.accept_any_intersection(true); ShadeCtx cx{inst, geom, mats};
  float4 sa = 0, sb = 0; float cone = 2 * f.cam[0].fwd.w / float(f.size.y); float px1 = float(f.size.y) / 804.0; // line widths are defined at 804 lines
  for (uint k = 0; k < f.size.w; k++) {
    RngS R{pcg(pi + 77u), f.size.z + k, 0, 0}; R.st = pcg(R.px ^ pcg(R.idx * 9781u + 13u)); // no frame seed: anti-aliasing noise must not boil
    float jx = rnd(R), jy = rnd(R), tr = rnd(R), lu = rnd(R), lv = rnd(R), an = rnd(R) * 6.2831853; float tm = f.cam[0].up.w > 0 ? tr : 0.0;
    float2 px = float2(g) + .5 + float2(jx - .5, jy - .5) * 1.2; float th = f.cam[0].fwd.w, asp = float(f.size.x) / f.size.y, fd = f.cam[0].pos.w, lr = f.cam[0].right.w; float3 cp = f.cam[0].pos.xyz, cr = f.cam[0].right.xyz, cu = f.cam[0].up.xyz, cf = f.cam[0].fwd.xyz;
    float3 lo = 0; if (lr > 0) { float r = sqrt(lu) * lr, a = lv * 6.2831853; lo = cr * r * cos(a) + cu * r * sin(a); } float3 ro = cp + lo;
    CamR cam{cp, cr, cu, cf, ro, th, asp, fd, lr, float2(f.size.xy)};
    float3 rd0 = camDir(cam, px), rd = rd0, o = ro, L = 0, thr = 1; float tTot = 0, bg = 1; bool first = true;
    float veil = 1; for (int b = 0; b < 14; b++) {
      ray r(o, rd, 1e-4, 1e9); auto h = I.intersect(r, as, 0xFF, tm); if (h.type == intersection_type::none) { L += thr * skyPaint(rd, f); break; }
      Surf s; Hit H; int fl; surface(h, o, rd, tm, cx, f, tex, s, H, fl, cone); tTot += h.distance; H.dist = tTot; H.pix = tTot * cone; float eps = 1e-4 + 2e-6 * tTot + 2e-7 * max3(abs(H.P.x), abs(H.P.y), abs(H.P.z));
      if (fl & 1) { L += thr * s.emit; thr *= s.base; o = H.P - H.Ng * eps; continue; }
      if (first) { bg = (fl & 2) ? 1 : 0; veil = luma(thr); }
      float lit = 1; if (!s.flat && dot(H.Ng, f.sunDir.xyz) > -.02) { float u1 = rnd(R), u2 = rnd(R); float3 T, Bt; basis(f.sunDir.xyz, T, Bt); float q = sqrt(u1) * .006; float3 l = normalize(f.sunDir.xyz + T * q * cos(6.2831853 * u2) + Bt * q * sin(6.2831853 * u2)); ray sr(H.P + H.Ng * eps * 4, l, 0, 1e8); lit = SI.intersect(sr, as, MASK_S, tm).type == intersection_type::none ? 1 : 0; }
      float3 c = cel(s, H, lit, f); float hz = 1 - exp(-tTot * f.haze.w); c = mix(c, f.haze.rgb, hz); first = false;
      if (s.mirror > 0 && b < 10) { L += thr * c * (1 - s.mirror); thr *= s.mirror; o = H.P + H.Ng * eps; rd = reflect(rd, s.N); tTot = 0; continue; }
      L += thr * c; break; }
    // lines
    if (f.ink.w > 0) { Probe c0 = probe(I, as, cx, ro, rd0, tm); float ink = 0;
      const float rO = 2.3 * px1 * f.ink.w, rI = 1.15 * px1 * f.ink.w;
      if (c0.w > 0) { float pixm = c0.t * cone; float wI = 1 - smoothstep(c0.ip * .5, c0.ip, pixm), wO = mix(.45, 1.0, wI); // far objects get a finer outline
        for (int i = 0; i < 6 && ink < 1; i++) { float a = an + i * 1.0471976; float2 e = float2(cos(a), sin(a)); Probe p = probe(I, as, cx, ro, camDir(cam, px + e * rO * c0.w * wO), tm); float dz = p.t - c0.t; if (p.key != c0.key && dz > .012 * c0.t + pixm * 14) ink = 1; }
        for (int i = 0; i < 5 && ink < 1 && wI > 0; i++) { float a = an * 1.7 + i * 1.2566371; float2 e = float2(cos(a), sin(a)); Probe p = probe(I, as, cx, ro, camDir(cam, px + e * rI * c0.w), tm);
          if (p.key == c0.key) { if (dot(p.N, c0.N) < .55) ink = max(ink, .75 * wI); } else if (p.w > 0 && (p.t > c0.t || (p.t == c0.t && p.key > c0.key))) ink = max(ink, wI); } }
      float hz = 1 - exp(-c0.t * f.haze.w); L = mix(L, mix(f.ink.rgb, f.haze.rgb, hz * .8), ink * veil * (1 - .3 * hz)); if (ink > 0) bg = 0; }
    if (any(isnan(L)) || any(isinf(L))) L = 0; sa += float4(min(L, 12.0), 0); sb += float4(bg, 0, 0, 0);
  }
  A[pi] += sa; B[pi] += sb;
}

// ---------- brush filter (Kuwahara, 8 soft sectors) on the painted background only, then finish ----------
kernel void resolve(device const float4* A [[buffer(0)]], device const float4* B [[buffer(1)]], constant FrameGPU& f [[buffer(3)]], texture2d<float, access::write> o [[texture(0)]], uint2 g [[thread_position_in_grid]]) { uint i = g.y * f.size.x + g.x; float n = float(f.size.z); o.write(float4(A[i].rgb / n, B[i].x / n), g); }
kernel void brush(texture2d<float> c [[texture(0)]], texture2d<float, access::write> o [[texture(1)]], constant FrameGPU& f [[buffer(0)]], uint2 g [[thread_position_in_grid]]) {
  float4 c0 = c.read(g); float rr = f.sky.z * float(f.size.y) / 804.0; if (c0.w < .02 || rr < 1) { o.write(float4(c0.rgb, 1), g); return; }
  int R = int(ceil(rr)); int2 p = int2(g), S = int2(f.size.xy) - 1; float4 m[8]; float3 q[8]; for (int i = 0; i < 8; i++) { m[i] = 0; q[i] = 0; }
  for (int y = -R; y <= R; y++) for (int x = -R; x <= R; x++) { float d2 = float(x * x + y * y); if (d2 > rr * rr + .5) continue; float4 v = c.read(uint2(clamp(p + int2(x, y), int2(0), S))); float w = exp(-d2 / (rr * rr) * 1.5) * step(.98, v.w); if (w <= 0) continue; float a = atan2(float(y), float(x)) / 6.2831853 * 8 + 8;
    for (int i = 0; i < 8; i++) { float d = abs(fract((a - i) / 8 + .5) - .5) * 8; float ww = d2 < .5 ? w * .5 : w * saturate(1.2 - d); if (ww > 0) { m[i] += float4(v.rgb, 1) * ww; q[i] += v.rgb * v.rgb * ww; } } }
  float3 s = 0; float sw = 0; for (int i = 0; i < 8; i++) if (m[i].w > 1e-4) { float3 a = m[i].rgb / m[i].w, v = max(q[i] / m[i].w - a * a, 0.0); float w = 1 / (1e-6 + pow(dot(v, float3(1)) * 900, 4.0) + 1e-3); s += a * w; sw += w; }
  o.write(float4(mix(c0.rgb, sw > 0 ? s / sw : c0.rgb, smoothstep(.02, .98, c0.w)), 1), g); }
float3 bicub(texture2d<float> t, float2 uv, float lod) { float2 sz = float2(t.get_width(uint(lod)), t.get_height(uint(lod))); float2 p = uv * sz - .5, i = floor(p), x = p - i; float2 w0 = (1 - x) * (1 - x) * (1 - x) / 6, w1 = (4 - 6 * x * x + 3 * x * x * x) / 6, w3 = x * x * x / 6, w2 = 1 - w0 - w1 - w3; float2 g0 = w0 + w1, g1 = w2 + w3, h0 = (i - .5 + w1 / g0 + 0.0) / sz, h1 = (i + 1.5 + w3 / g1) / sz; constexpr sampler s(filter::linear, mip_filter::nearest, address::clamp_to_edge);
  return ((t.sample(s, h0, level(lod)).rgb * g0.x + t.sample(s, float2(h1.x, h0.y), level(lod)).rgb * g1.x) * g0.y + (t.sample(s, float2(h0.x, h1.y), level(lod)).rgb * g0.x + t.sample(s, h1, level(lod)).rgb * g1.x) * g1.y); }

inline float3 enc(float3 c) { return select(1.055 * pow(max(c, 1e-6), float3(1 / 2.4)) - .055, c * 12.92, c <= .0031308); }
kernel void finish(texture2d<float> t [[texture(0)]], texture2d<float, access::write> o [[texture(1)]], constant FrameGPU& f [[buffer(0)]], uint2 g [[thread_position_in_grid]]) {
  float2 sz = float2(f.size.xy), uv = (float2(g) + .5) / sz; float3 c = t.read(g).rgb, bl = 0; float w[7] = {0, .06, .12, .2, .24, .2, .18}; int n = min(7, int(t.get_num_mip_levels())); for (int i = 1; i < n; i++) bl += bicub(t, uv, float(i)) * w[i];
  c = 1 - (1 - min(c, 1.0)) * (1 - min(bl * bl * f.post.z * 2.2, 1.0)) + max(c - 1, 0.0) * .25; // screen glow, like light on the camera stand
  float2 q = (uv - .5) * float2(1, sz.y / sz.x) * 2; c *= 1 - f.post2.x * smoothstep(.35, 1.3, dot(q, q)); c = enc(saturate(c * f.post.x)); float l = luma(c); c = l + (c - l) * f.post2.y; c = (c - .5) * f.post2.z + .5;
  uint s = pcg(g.x + pcg(g.y + pcg(f.opt.z))); float pa = fbm(float3(float2(g) * .55 * 804.0 / sz.y, 3), 2) - .5; c += ((u2f(s) - .5) * .6 + pa * .9) * f.post.w; c *= f.post.y; o.write(float4(saturate(c + (u2f(pcg(s + 3)) - .5) / 255), 1), g); }
