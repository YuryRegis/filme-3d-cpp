// Estudio: fundo escuro, chave quente e macia, preenchimento fraco e contorno quente por tras. sunDir tambem posiciona o brilho pintado dos olhos: mudou a chave, mude sunDir.
#pragma once
#include "engine/scene.h"
inline void luzEstudio(Scene& s, float k = 1) { Look& l = s.look; l = Look(); l.clouds = false; l.cirrus = 0; l.fogDensity = 0; l.sunCol = v3(0, 0, 0); l.sunDisc = 0; l.sunDir = norm(v3(-.5f, .6f, .6f));
  l.skyZen = v3(.020f, .021f, .026f) * k; l.skyHor = v3(.010f, .0105f, .013f) * k; l.skyAnti = l.skyHor; l.skySun = v3(0, 0, 0); l.ground = v3(.012f, .012f, .014f) * k; l.exposure = 1.32f; l.contrast = 1.12f; l.saturation = 1.08f; l.grain = .008f; l.vignette = .2f; l.bloom = .06f; }
// painel retangular virado para o alvo; e = radiancia
inline void painel(Scene& s, float3 c, float3 alvo, float w, float h, float3 e) { float3 n = norm(alvo - c), x = norm(cross3(v3(0, 1, 0), n)), y = cross3(n, x); s.lights.push_back({c - x * (w / 2) - y * (h / 2), x * w, y * h, e}); }
inline void luzesEstudio(Scene& s, float3 alvo, float r) { // r = tamanho do assunto (m); chame depois de beginFrame()
  painel(s, alvo + v3(-1.1f, .9f, 1.7f) * r, alvo, r * 1.1f, r * 1.1f, v3(14, 11.2f, 8.8f)); painel(s, alvo + v3(1.8f, .2f, 1.3f) * r, alvo, r * 1.2f, r * 1.4f, v3(1.2f, 1.2f, 1.3f)); painel(s, alvo + v3(1.2f, 1.0f, -1.6f) * r, alvo, r * .6f, r * 1.4f, v3(34, 20, 11)); painel(s, alvo + v3(-1.5f, .8f, -1.4f) * r, alvo, r * .5f, r * 1.3f, v3(18, 12, 8)); }
