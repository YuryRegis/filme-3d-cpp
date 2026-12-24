// Contrato da cena: o que muda a cada quadro (Estado) e quem desenha (Cena). Em filme grande, um par X.h/X.cpp por modelo.
#pragma once
#include "engine/scene.h"
struct Estado { M4 heroi = mI(); float pisca = 0, amassa = 0, t = 0; Camera cam; Look look; void luz(); };
struct Cena { int corpo, olhos, fechados, chao, arvore; void init(Scene&); void emit(Scene&, const Estado& a, const Estado& b, float t); };
std::vector<std::string> cenaModulos(); // mat_<nome>.h; o modulo i usa Material.kind de 100*i a 100*i+99 (i a partir de 1). "ceu" nao conta: so define skyPaint
