// Helpers available to every material module (mat_*.h).
struct Surf {            // filled with the material defaults BEFORE your shade_*() runs; modify what you need
  float3 base; float rough, metal, spec, coat, coatRough;
  float3 trans;          // diffuse transmission colour (light from behind)
  float sss; float3 sssR; // subsurface amount and mean free path in metres
  float3 emit; float3 N; // world-space shading normal (already facing the viewer)
  // --- cel look (see MOTOR.md). Defaults are set by the engine before your shade_*() runs.
  float3 shade;          // colour in shadow (linear). < 0 = derive from base (base * shadow tint)
  float3 glint;          // colour of the hard highlight, 0 = none
  float glintSize;       // 0..1, how big the hard highlight is (.05 small dot on metal, .3 broad on enamel)
  float soft;            // half width of the light/shadow border in N.L units (.02 = cel edge, .3 = painted cloud)
  float wob;             // brush wobble of that border (N.L units), 0 = none
  float bias;            // moves the border: + = more shadow
  float rim;             // 0..1 warm back-light band on the silhouette
  float mirror;          // 0..1 mixes a sharp reflection of the scene (eye lens, chrome)
  bool flat;             // true: no lighting at all, final colour = base + emit
};
struct Hit {
  float3 P, Po;          // world position, object-space position
  float3 Ng;             // geometric normal facing the viewer (world)
  float3 V;              // towards the viewer (world)
  float2 uv; float4 col; // interpolated vertex attributes
  float3 r0, r1, r2;     // object->world rotation/scale COLUMNS (object axes in world)
  float seed;            // instance seed
  float dist;            // distance along the ray, use to fade fine detail
  float pix;             // approximate pixel footprint in metres at the hit
  bool back;             // true when hitting the back side of the triangle
  uint prim; int kind;
};
inline uint pcg(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
inline float u2f(uint v) { return float(v >> 8) * (1.0 / 16777216.0); }
inline float hash1(float3 p) { int3 i = int3(floor(p)); return u2f(pcg(uint(i.x) + pcg(uint(i.y) + pcg(uint(i.z))))); }
inline float hash1(float x) { return u2f(pcg(as_type<uint>(x))); }
inline float vnoise(float3 p) { float3 i = floor(p), f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10);
  float a = mix(mix(mix(hash1(i), hash1(i + float3(1, 0, 0)), f.x), mix(hash1(i + float3(0, 1, 0)), hash1(i + float3(1, 1, 0)), f.x), f.y),
    mix(mix(hash1(i + float3(0, 0, 1)), hash1(i + float3(1, 0, 1)), f.x), mix(hash1(i + float3(0, 1, 1)), hash1(i + float3(1, 1, 1)), f.x), f.y), f.z); return a; }
inline float fbm(float3 p, int oct) { float a = .5, s = 0, n = 0; for (int i = 0; i < oct; i++) { s += a * vnoise(p); n += a; a *= .5; p = p * 2.03 + 17.1; } return s / n; } // 0..1
inline float luma(float3 c) { return dot(c, float3(.2126, .7152, .0722)); }
// perturb the shading normal with an OBJECT-SPACE height gradient (metres of height per metre)
inline void bumpObj(thread Surf& s, thread const Hit& h, float3 g) { float3 w = h.r0 * g.x + h.r1 * g.y + h.r2 * g.z; w /= max(1e-6, length(h.r0)); s.N = normalize(s.N - (w - s.N * dot(w, s.N))); }
// gradient of vnoise-based bump of a given feature size (metres) and height (metres) in object space
inline float3 noiseGrad(float3 po, float size, int oct) { float e = .08; float3 q = po / size; float c = fbm(q, oct); return float3(fbm(q + float3(e, 0, 0), oct) - c, fbm(q + float3(0, e, 0), oct) - c, fbm(q + float3(0, 0, e), oct) - c) / (e * size); }
constexpr sampler smpLin(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));
constexpr sampler smpClamp(filter::linear, address::clamp_to_edge);
