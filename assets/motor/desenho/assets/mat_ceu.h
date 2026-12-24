// Ceu pintado: gradiente e nuvens de guache. Cores em Look.user: [0] zenite, [1] horizonte, [2] nuvem.
float3 skyPaint(float3 d, constant FrameGPU& f) { float e = max(d.y, 0.0); float w = fbm(float3(d.x * 3, d.y * 16, d.z * 3), 3) - .5; float3 c = mix(f.user[1].rgb, f.user[0].rgb, smoothstep(.0, .30, e + w * .06));
  float2 q = d.xz / (e + .22); float n = fbm(float3(q * float2(1.1, 1.7) + f.sky.xy, 2), 5), g = smoothstep(.02, .10, e) * smoothstep(.75, .35, e); float m = smoothstep(.535, .56, n) * g; float3 cl = mix(f.user[2].rgb, mix(f.user[1].rgb, f.user[0].rgb, .45), smoothstep(.60, .68, n + .5 * (.2 - e))); c = mix(c, cl, m);
  float a = acos(clamp(dot(d, f.sunDir.xyz), -1.0, 1.0)); return mix(c, float3(1.05, .98, .80), .5 * exp(-a * 5)); }
