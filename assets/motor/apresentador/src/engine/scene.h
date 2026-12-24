// Scene description used by every asset. Units: metres, Y up, right handed, column vectors.
#pragma once
#include "shared.h"
#include <vector>
#include <string>
#include <cmath>
#include <functional>
#include <algorithm>
#include <thread>
#include <atomic>
using M4 = simd::float4x4;
static const float PI = 3.14159265358979f;
inline float3 v3(float x, float y, float z) { return simd::make_float3(x, y, z); }
inline float2 v2(float x, float y) { return simd::make_float2(x, y); }
inline float4 v4(float x, float y, float z, float w) { return simd::make_float4(x, y, z, w); }
inline float4 v4(float3 a, float w) { return simd::make_float4(a, w); }
inline float dot3(float3 a, float3 b) { return simd::dot(a, b); }
inline float3 cross3(float3 a, float3 b) { return simd::cross(a, b); }
inline float len(float3 a) { return simd::length(a); }
inline float3 norm(float3 a) { float l = simd::length(a); return l > 1e-12f ? a / l : v3(0, 1, 0); }
inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline float3 lerp3(float3 a, float3 b, float t) { return a + (b - a) * t; }
inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
inline M4 mI() { return matrix_identity_float4x4; }
inline M4 mT(float3 t) { M4 m = mI(); m.columns[3] = v4(t, 1); return m; }
inline M4 mS(float3 s) { M4 m = mI(); m.columns[0].x = s.x; m.columns[1].y = s.y; m.columns[2].z = s.z; return m; }
inline M4 mS(float s) { return mS(v3(s, s, s)); }
inline M4 mR(float3 axis, float a) { return simd::float4x4(simd::quatf(a, norm(axis))); }
inline M4 mRx(float a) { return mR(v3(1, 0, 0), a); }
inline M4 mRy(float a) { return mR(v3(0, 1, 0), a); }
inline M4 mRz(float a) { return mR(v3(0, 0, 1), a); }
inline float3 xp(const M4& m, float3 p) { return simd_mul(m, v4(p, 1)).xyz; }
inline float3 xd(const M4& m, float3 d) { return simd_mul(m, v4(d, 0)).xyz; }
inline M4 mFrame(float3 x, float3 y, float3 z, float3 o) { M4 m; m.columns[0] = v4(x, 0); m.columns[1] = v4(y, 0); m.columns[2] = v4(z, 0); m.columns[3] = v4(o, 1); return m; }

struct Rng { uint32_t s; explicit Rng(uint32_t seed = 1) : s(seed * 747796405u + 2891336453u) {}
  uint32_t u() { s = s * 747796405u + 2891336453u; uint32_t w = ((s >> ((s >> 28) + 4)) ^ s) * 277803737u; return (w >> 22) ^ w; }
  float f() { return (u() >> 8) * (1.0f / 16777216.0f); } float r(float a, float b) { return a + (b - a) * f(); } };

template <class F> void parallelFor(int n, F f, int grain = 1) {
  int nt = std::min<int>(std::max(1u, std::thread::hardware_concurrency()), (n + grain - 1) / std::max(1, grain));
  if (nt <= 1) { for (int i = 0; i < n; i++) f(i); return; }
  std::atomic<int> next{0}; std::vector<std::thread> th;
  for (int t = 0; t < nt; t++) th.emplace_back([&] { for (;;) { int i = next.fetch_add(grain); if (i >= n) break; for (int j = i; j < std::min(n, i + grain); j++) f(j); } });
  for (auto& t : th) t.join();
}

// Indexed triangle mesh. uv/col are optional per vertex (defaults 0 and white). mat is one material id PER TRIANGLE.
inline float3 hex(uint32_t c) { auto l = [](float x) { return x <= .04045f ? x / 12.92f : powf((x + .055f) / 1.055f, 2.4f); }; return v3(l(((c >> 16) & 255) / 255.f), l(((c >> 8) & 255) / 255.f), l((c & 255) / 255.f)); }
struct Mesh {
  std::vector<float3> P, N; std::vector<float2> uv; std::vector<float4> col; std::vector<uint32_t> idx, mat;
  uint32_t vert(float3 p, float3 n, float2 t = v2(0, 0), float4 c = v4(1, 1, 1, 1)) { P.push_back(p); N.push_back(n); uv.push_back(t); col.push_back(c); return (uint32_t)P.size() - 1; }
  void tri(uint32_t a, uint32_t b, uint32_t c, uint32_t m) { idx.push_back(a); idx.push_back(b); idx.push_back(c); mat.push_back(m); }
  void quad(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t m) { tri(a, b, c, m); tri(a, c, d, m); }
  void append(const Mesh& o, const M4& x = matrix_identity_float4x4);
  void smoothNormals();                 // area weighted, from indices (shared vertices smooth)
  // (nu+1)x(nv+1) grid from a function u,v in 0..1 -> position; normals by finite difference of the grid
  void grid(int nu, int nv, uint32_t m, const std::function<float3(float, float)>& f, bool flip = false);
};

struct Material {
  float3 base = v3(.8, .8, .8); float rough = .5, metal = 0, spec = .5, coat = 0, coatRough = .05;
  float3 trans = v3(0, 0, 0); float sss = 0; float3 sssRadius = v3(.004, .0015, .0008); float3 emit = v3(0, 0, 0);
  float4 p0 = v4(0, 0, 0, 0), p1 = v4(0, 0, 0, 0); int kind = 0; int tex = -1; bool glass = false; int w = 0;
};
enum { MASK_SOLID = 1, MASK_GLASS = 2, MASK_NOSHADOW = 4 }; // glass and noshadow are ignored by shadow rays
struct Instance { int geom; M4 x0, x1; uint32_t mask; float seed; };
struct AreaLight { float3 pos, u, v, emit; };
struct Camera { float3 pos, target, up = v3(0, 1, 0); float fovY = 30 /*deg*/, focus = 10, fstop = 0 /*0 = pinhole*/; float roll = 0; };
// lens in mm for a 36 mm wide sensor -> vertical fov at the film aspect 2.39
inline float lensFov(float mm, float aspect = 1920.f / 804.f) { return 2 * atanf((18.f / mm) / aspect) * 180 / PI; }

struct Look {   // everything that is not geometry
  float3 sunDir = norm(v3(-.76, .09, .60)); float sunRadiusDeg = .45; float3 sunCol = v3(7.5, 3.3, 1.05); float sunDisc = 40;
  float3 skyZen = v3(.30, .21, .30), skyHor = v3(1.05, .40, .13), skySun = v3(3.4, 1.25, .30), skyAnti = v3(.68, .30, .24); float horFall = 3.2, glow = 8;
  float3 ground = v3(.20, .11, .11);
  bool clouds = true; float cloudBase = 1500, cloudTop = 2700, coverage = .60, extinction = .03; float2 cloudOff = v2(0, 0); float cloudScale = 8000, cloudDetail = .55, cloudFar = 60000, cloudAmb = .8; float cirrus = .45;
  float fogDensity = 0.00006, fogHeight = 900, fogGain = 1, fogSun = 1;
  float exposure = .62, fade = 1, bloom = .10, grain = .018, vignette = .35, saturation = 1.12, contrast = 1.12, denoise = 1;
  float4 user[4] = {}; // user[3] = transparent background: w = 1 on; x..y = fade from the bottom of the picture (0..1 of the height) // user[0] = cloud bank centre xyz + extinction (0 = off); user[1].xyz = bank radii, user[1].w = relief of the cloud sea 0..1 (0 = off, old look)
};

struct Scene {
  static uint64_t novaVersao() { static uint64_t n = 0; return ++n << 24; } // unique across scenes: the engine caches geometry by index + version, so a new Scene must never repeat one
  struct Geom { Mesh m; std::vector<float3> P1; bool dynamic = false; uint64_t version = 0; bool freeCpu = false; };
  std::vector<Geom> geoms; std::vector<Material> mats; std::vector<std::string> textures;
  std::vector<Instance> inst; std::vector<AreaLight> lights; Camera cam0, cam1; Look look; float time = 0;
  int addMat(const Material& m) { mats.push_back(m); return (int)mats.size() - 1; }
  int addTexture(const std::string& path) { textures.push_back(path); return (int)textures.size() - 1; } // max 16, png/jpg, sampled as sRGB->linear
  int addStatic(Mesh&& m) { geoms.push_back({std::move(m), {}, false, novaVersao(), false}); return (int)geoms.size() - 1; }
  int addDynamic() { geoms.push_back({{}, {}, true, novaVersao(), false}); return (int)geoms.size() - 1; }
  void setDynamic(int id, Mesh&& open, std::vector<float3>&& closeP) { auto& g = geoms[id]; g.m = std::move(open); g.P1 = std::move(closeP); g.version++; }
  void add(int geom, const M4& x0, const M4& x1, uint32_t mask = MASK_SOLID, float seed = 0) { inst.push_back({geom, x0, x1, mask, seed}); }
  void add(int geom, const M4& x, uint32_t mask = MASK_SOLID, float seed = 0) { add(geom, x, x, mask, seed); }
  void beginFrame() { inst.clear(); lights.clear(); cam0 = cam1 = Camera(); } // camera too: a second view must not inherit focus and fstop
};

struct RenderOpts { int w = 960, h = 402, spp = 32, bounces = 4; bool denoise = true; uint32_t seed = 0; };
struct Engine { // implemented in renderer.mm
  Engine(const std::vector<std::string>& matModules, const std::string& root); ~Engine();
  void render(Scene& s, const RenderOpts& o, const std::string& pngPath); // blocking
  struct Impl; Impl* d;
};
std::string projectRoot(); // absolute path of the project
