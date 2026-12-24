// Layout compartilhado entre C++ e Metal Shading Language.
#pragma once
#ifdef __METAL_VERSION__
#define GPTR(T) device const T*
typedef packed_float3 pf3;
#else
#include <simd/simd.h>
#include <cstdint>
using simd::float2; using simd::float3; using simd::float4; using simd::int4; using simd::uint4;
#define GPTR(T) uint64_t
struct pf3 { float x, y, z; };
#endif

struct MatGPU {
  float4 base;   // rgb linear
  float4 pbr;    // roughness, metallic, specular(0..1, 0.5 = F0 4%), clearcoat
  float4 trans;  // rgb = diffuse transmission colour (feathers, leaves, cloth), w = sss amount 0..1
  float4 sss;    // rgb = mean free path (metres) per channel, w = clearcoat roughness
  float4 emit;   // rgb radiance
  float4 p0, p1; // free parameters for the custom shading function
  int4 id;       // x kind, y texture index or -1, z flags (1 = thin glass), w free
};
struct GeomGPU {
  GPTR(pf3) P0; GPTR(pf3) P1; GPTR(pf3) N; GPTR(float2) uv; GPTR(float4) col; GPTR(uint32_t) idx; GPTR(uint32_t) mat; uint64_t pad;
};
struct InstGPU { float4 a[3]; float4 b[3]; uint4 info; float4 extra; }; // object->world rows at shutter open/close; info.x geom, extra.x seed
struct LightGPU { float4 pos; float4 u; float4 v; float4 emit; };        // parallelogram pos..pos+u+v, one sided along cross(u,v)
struct CamGPU { float4 pos, right, up, fwd; };                          // fwd.w = tan(vfov/2), pos.w focus distance, right.w lens radius
struct FrameGPU {
  CamGPU cam[2];
  float4 sunDir;     // xyz towards the sun, w = cos(angular radius)
  float4 sunCol;     // rgb irradiance, w = visible disc radiance multiplier
  float4 skyZen, skyHor, skySun, skyAnti; // art-directed sky; w: skySun.w glow tightness, skyHor.w horizon falloff
  float4 ground;     // radiance seen below the horizon when nothing is hit
  float4 cloud0;     // base altitude, top altitude, coverage 0..1, extinction 1/m
  float4 cloud1;     // offset x, offset z, base scale (m per tile), detail strength
  float4 cloud2;     // max march distance, ambient gain, cirrus amount, enabled
  float4 fog;        // density at y=0 (1/m), scale height (m), in-scatter gain, sun glow gain
  float4 origin;     // env map capture point, w = film time in seconds
  uint4 size;        // w, h, sample index start, samples this pass
  uint4 opt;         // max bounces, light count, frame seed, cloud samples stride
  float4 post;       // exposure, fade 0..1, bloom, grain
  float4 post2;      // vignette, saturation, contrast, denoise strength
  float4 user[4];    // free per-frame uniforms for asset shaders
};
