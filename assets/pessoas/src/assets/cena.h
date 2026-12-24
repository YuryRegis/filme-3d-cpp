// EXEMPLO: uma pessoa por plano, girando e mudando de expressao no estudio.
#pragma once
#include "assets/pessoa.h"
#include "film/estudio.h"
struct Estado { Quem q = MENINA; Pose p; float ang = 0; bool rosto = true; Camera cam; Look look; };
struct Cena { struct Um { Rosto r; Corpo c; Cabelo h; bool ok = false; } u[N_PESSOAS]; void init(Scene&); void emit(Scene&, const Estado& a, const Estado& b, float t); };
std::vector<std::string> cenaModulos();
