// Luz do apresentador: chave quente e macia na frente, a esquerda da tela; preenchimento neutro; dois contornos por tras. Fundo transparente.
#pragma once
#include "engine/scene.h"
inline void painel(Scene& s, float3 c, float3 alvo, float w, float h, float3 e) { float3 n = norm(alvo - c), x = norm(cross3(v3(0, 1, 0), n)), y = cross3(n, x); s.lights.push_back({c - x * (w / 2) - y * (h / 2), x * w, y * h, e}); }
inline void luz(Scene& s, bool transparente = true, float fade0 = 0, float fade1 = 0) { // chame depois de beginFrame()
  Look& l = s.look; l = Look(); l.clouds = false; l.cirrus = 0; l.fogDensity = 0; l.sunCol = v3(0, 0, 0); l.sunDisc = 0; l.skySun = v3(0, 0, 0); l.sunDir = norm(v3(-.55f, .55f, .75f));
  l.skyZen = v3(.16f, .16f, .18f); l.skyHor = v3(.09f, .09f, .10f); l.skyAnti = l.skyHor; l.ground = v3(.05f, .045f, .04f);
  l.exposure = 1.28f; l.contrast = 1.08f; l.saturation = 1.10f; l.grain = 0; l.vignette = 0; l.bloom = 0; l.user[3] = v4(fade0, fade1, 0, transparente ? 1 : 0);
  float3 a = v3(0, 1.50f, 0); painel(s, a + v3(-1.5f, .95f, 2.0f), a, 1.3f, 1.3f, v3(12.6f, 11.6f, 10.8f)); painel(s, a + v3(1.9f, .15f, 1.7f), a, 1.4f, 1.6f, v3(4.4f, 4.3f, 4.4f));
  painel(s, a + v3(1.4f, .9f, -1.7f), a, .6f, 1.5f, v3(24, 18.5f, 14.5f)); painel(s, a + v3(-1.5f, .9f, -1.6f), a, .6f, 1.5f, v3(20, 16, 13)); }
