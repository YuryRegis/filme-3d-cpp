// Ponto de entrada: monta e renderiza qualquer instante do filme. Em geral nao precisa mudar; a coreografia fica em planos.inl.
#include "assets/cena.h"
#include "film/tempo.h"
#include <chrono>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <iostream>
// ---------- utilidades de movimento ----------
static float ease(float a, float b, float t) { float x = clampf((t - a) / (b - a), 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); }        // sai e chega devagar
static float bump(float a, float b, float c, float d, float t) { return ease(a, b, t) * (1 - ease(c, d, t)); }                                  // sobe em a-b, desce em c-d
static float wob(float t, float s) { return .5f * sinf(t * 1.13f + s * 7.1f) + .3f * sinf(t * 2.31f + s * 3.7f) + .2f * sinf(t * 4.07f + s * 1.9f); } // nunca parado
static float spring(float t0, float t, float w = 14, float z = .5f) { float x = t - t0; if (x <= 0) return 0; float d = w * sqrtf(1 - z * z); return 1 - expf(-z * w * x) * (cosf(d * x) + z * w / d * sinf(d * x)); } // passa do ponto e acomoda
static float lente(float mm) { return lensFov(mm, FILME_ASP); }
static void mao(Camera& c, float t, float amt) { c.target += v3(wob(t * .7f, 1), wob(t * .7f, 6), wob(t * .7f, 12)) * len(c.target - c.pos) * .003f * amt; } // camera respira

static Estado estado(float t) { // tudo e funcao do tempo: qualquer quadro sai sozinho, em qualquer ordem
  Estado s; int n = 0; while (n < PLANO_N - 1 && t >= PLANO_INI[n + 1] - 1e-4f) n++;
  float u = t - PLANO_INI[n], D = PLANO_INI[n + 1] - PLANO_INI[n], k = u / D; Camera& c = s.cam; (void)k; (void)D;
#ifdef ESTILO_DESENHO
  auto poses = [&](std::initializer_list<std::pair<float, float>> rapidos) { for (auto& r : rapidos) if (t > r.first && t < r.second) return t; return floorf(t * 12 + 1e-3f) / 12; }; // personagem a 12 poses/s; trechos rapidos a 24
#else
  auto poses = [&](std::initializer_list<std::pair<float, float>>) { return t; };
#endif
#include "film/planos.inl"
  return s; }

int main(int ac, char** av) {
  RenderOpts o; std::vector<float> ts; std::string out = projectRoot() + "/render/quadros"; int f0 = -1, f1 = -1, step = 1;
  for (int i = 1; i + 1 < ac; i++) { std::string a = av[i]; auto nx = [&] { return i + 1 < ac ? std::string(av[++i]) : std::string("0"); };
    if (a == "--t") { std::stringstream l(nx()); std::string p; while (std::getline(l, p, ',')) ts.push_back(atof(p.c_str())); } else if (a == "--range") { f0 = std::stoi(nx()); f1 = std::stoi(nx()); } else if (a == "--step") step = std::stoi(nx());
    else if (a == "--w") o.w = std::stoi(nx()); else if (a == "--h") o.h = std::stoi(nx()); else if (a == "--spp") o.spp = std::stoi(nx()); else if (a == "--out") out = nx(); }
  std::filesystem::create_directories(out); auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }; double T0 = now();
  Engine e(cenaModulos(), projectRoot()); Scene sc; Cena C; C.init(sc); size_t tri = 0; for (auto& g : sc.geoms) tri += g.m.mat.size(); std::cout << "init " << now() - T0 << " s, " << tri << " triangulos" << std::endl;
  std::vector<std::pair<int, float>> jobs; if (f0 >= 0) for (int f = f0; f <= f1; f += step) jobs.push_back({f, f / FILME_FPS}); else for (float t : ts) jobs.push_back({(int)lroundf(t * FILME_FPS), t});
  for (auto& [f, t] : jobs) { char nm[64]; snprintf(nm, 64, "/q%05d.png", f); if (f0 >= 0 && std::filesystem::exists(out + nm)) continue; double b = now();
    Estado A = estado(t), B = A;
#ifndef ESTILO_DESENHO
    { float t1 = t + .22f / FILME_FPS; int n = 0; while (n < PLANO_N - 1 && t >= PLANO_INI[n + 1] - 1e-4f) n++; if (t1 < PLANO_INI[n + 1] - 1e-3f) B = estado(t1); } // obturador de 180 graus, sem atravessar o corte
#endif
    sc.beginFrame(); sc.time = t; sc.look = A.look; sc.cam0 = A.cam; sc.cam1 = B.cam; C.emit(sc, A, B, t); RenderOpts q = o; q.seed = f * 7919 + 1; e.render(sc, q, out + nm); std::cout << "q" << f << " t " << t << " s " << now() - b << std::endl; } }
