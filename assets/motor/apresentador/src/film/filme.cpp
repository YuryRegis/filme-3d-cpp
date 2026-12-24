// Apresentador: fundo transparente e degrade na base. Quadros PNG com alfa direto.
#include "assets/avatar.h"
#include "film/luz.h"
#include "film/fala.h"
#include "film/gestos.h"
#include "film/tempo.h"
#include <chrono>
#include <iostream>
#include <sstream>
#include <sys/stat.h>
static const float FPS = FILME_FPS;
int main(int ac, char** av) {
  std::vector<float> ts; int f0 = -1, f1 = -1, W = 480, H = 480, spp = 64; float ang = 0, zoom = 1, cy = -1; std::string out = projectRoot() + "/render/still";
  bool neutro = false;
  for (int i = 1; i < ac; i++) { std::string a = av[i]; auto nx = [&] { return std::string(av[++i]); }; if (a == "--t") { std::stringstream l(nx()); std::string p; while (std::getline(l, p, ',')) ts.push_back(stof(p)); } else if (a == "--range") { f0 = stoi(nx()); f1 = stoi(nx()); }
    else if (a == "--size") W = H = stoi(nx()); else if (a == "--w") W = stoi(nx()); else if (a == "--h") H = stoi(nx()); else if (a == "--spp") spp = stoi(nx()); else if (a == "--out") out = nx(); else if (a == "--ang") ang = stof(nx()); else if (a == "--zoom") zoom = stof(nx()); else if (a == "--cy") cy = stof(nx()); else if (a == "--neutro") neutro = true; }
  mkdir(out.c_str(), 0755); auto T0 = std::chrono::steady_clock::now(); auto el = [&] { return std::chrono::duration<double>(std::chrono::steady_clock::now() - T0).count(); };
  Engine e({"avatar"}, projectRoot()); Scene s; Avatar V; V.init(s); std::cout << "init " << el() << " s" << std::endl;
  std::vector<std::pair<int, float>> jobs; if (f0 >= 0) for (int f = f0; f <= f1; f++) jobs.push_back({f, f / FPS}); else for (float t : ts) jobs.push_back({(int)lroundf(t * 1000), t});
  for (auto& [f, t] : jobs) { char nm[64]; snprintf(nm, 64, "/q%05d.png", f); struct stat st; if (f0 >= 0 && !stat((out + nm).c_str(), &st)) continue; double b = el();
    Pose A = pose(t), B = pose(t + .25f / FPS); if (neutro) { Braco d = A.bd, e = A.be; A = Pose(); A.bd = d; A.be = e; B = A; } M4 x = mRy(ang); s.beginFrame(); s.time = t; luz(s, true, zoom > 1 ? 0 : .015f, zoom > 1 ? 0 : .20f);
    V.emit(s, A, B, x, x); // quadro: de 1,02 (abaixo do umbigo) a 1,85 m
    Camera& c = s.cam0; float y0 = 1.020f, y1 = 1.850f, alt = (y1 - y0) / zoom, y = cy > 0 ? cy : (y0 + y1) / 2; float d = (y1 - y0) / 2 / tanf(14 * PI / 360); c.fovY = 2 * atanf(alt / 2 / d) * 180 / PI; /* zoom so pela lente: mesma perspectiva do video */ c.target = v3(0, y, 0); c.pos = v3(0, y + .02f * d, d); s.cam1 = c;
    RenderOpts o; o.w = W; o.h = H; o.spp = spp; o.bounces = 4; o.seed = f * 7919 + 1; e.render(s, o, out + nm); std::cout << "q" << f << " t " << t << " s " << el() - b << std::endl; } }
