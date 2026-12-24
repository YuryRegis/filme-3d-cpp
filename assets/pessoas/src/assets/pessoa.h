// CONTRATO das seis pessoas. rosto, corpo e cabelo dependem dele: ao mudar, confira os tres.
// Espaco da pessoa: metros, origem no chao entre os pes, +Y para cima, olha para +Z, a ESQUERDA dela e +X.
// Espaco da cabeca: milimetros, mesmos eixos, origem entre as orelhas na altura dos olhos.
#pragma once
#include "engine/scene.h"
enum Quem { MENINA, MENINO, MULHER, HOMEM, VELHA, VELHO, N_PESSOAS };
struct Medidas { const char* nome; float altura; float3 cabeca; float altCabeca; float ombro; }; // altura sem cabelo (m); origem da cabeca em repouso (m); queixo ao topo do cranio (mm); meia largura dos ombros (m)
inline Medidas medidas(Quem q) { static const Medidas T[N_PESSOAS] = {
  {"menina", 1.14f, {0, 1.020f, .005f}, 218, .125f}, {"menino", 1.18f, {0, 1.058f, .005f}, 222, .135f}, {"mulher", 1.68f, {0, 1.555f, .010f}, 226, .185f},
  {"homem", 1.80f, {0, 1.668f, .010f}, 240, .225f}, {"velha", 1.60f, {0, 1.476f, .025f}, 226, .185f}, {"velho", 1.72f, {0, 1.590f, .025f}, 238, .215f}}; return T[q]; }
struct Expressao { // 0..1 salvo indicado; somam-se
  float sorriso = 0, dentes = 0, boca = 0;            // cantos sobem; labios separam mostrando dentes; mandibula abre
  float cantoDesce = 0, bico = 0, aperta = 0;         // tristeza; labios para frente; labios apertados
  float sobeSobr = 0, franze = 0, sobrTriste = 0;     // sobrancelhas sobem; descem e juntam; cantos de dentro sobem
  float piscaE = 0, piscaD = 0, arregala = 0, bochecha = 0; // palpebras; olhos arregalados; bochecha sobe e aperta o olho
  float olharX = 0, olharY = 0;                       // rad, + = esquerda da pessoa, + = para cima
};
struct Pose { Expressao e; float giro = 0, inclina = 0, tomba = 0; float respira = 0; float t = 0; }; // cabeca: rad, + = para a esquerda dela / para cima / orelha esquerda ao ombro. respira 0..1. t = segundos
Expressao mistura(const Expressao& a, const Expressao& b, float k);
enum Humor { NEUTRO, ALEGRE, RINDO, SURPRESO, BRAVO, TRISTE, PENSATIVO }; Expressao humor(Quem q, Humor h); // rosto.cpp
// ---- rosto.cpp (rosto, orelhas, pescoco ate a gola, olhos, dentes, lingua)
float cabecaSdf(Quem q, float3 mm);                   // pele em repouso, espaco da cabeca. Negativo dentro. Serve de couro cabeludo, apoio de oculos etc.
float3 cabecaDeforma(Quem q, const Pose& p, float3 mm); // ponto preso a pele (repouso) -> ponto deformado pela expressao, ainda no espaco da cabeca
M4 cabecaMatriz(Quem q, const Pose& p);               // espaco da cabeca (mm) -> espaco da pessoa (m), com giro/inclina/tomba e respiracao
struct Rosto { void init(Scene& s, Quem q); void emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb); int id = -1; }; // a = obturador abre, b = fecha
// ---- corpo.cpp (torso, bracos, maos, pernas, roupas, sapatos, colar, cinto, relogio)
struct Corpo { void init(Scene& s, Quem q); void emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb); int id = -1; };
// ---- cabelo.cpp (cabelo, sobrancelhas, cilios, barba, lacos, oculos, brincos)
struct Cabelo { void init(Scene& s, Quem q); void emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb); int id = -1; };
