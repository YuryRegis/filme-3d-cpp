// CONTRATO do apresentador. Congele antes de dividir o trabalho entre agentes.
// Corpo: metros, +Y para cima, olha para +Z, a ESQUERDA dele e +X (na tela, a direita de quem ve). Origem no chao; altura de uma pessoa de 1,78 m.
// Cabeca: milimetros, mesmos eixos, origem entre as orelhas na altura dos olhos.
#pragma once
#include "engine/scene.h"
// ---- medidas em repouso (corpo, m)
static const float3 CABECA_O = {0, 1.665f, .012f};   // origem da cabeca em repouso
static const float3 OMBRO = {.196f, 1.395f, -.012f}; // articulacao do ombro esquerdo; direito = x negativo
static const float BRACO = .285f, ANTEBRACO = .255f; // ombro-cotovelo, cotovelo-punho
static const float UMBIGO_Y = 1.05f, BARRA_Y = .90f; // o video corta perto do umbigo; modele o tronco ate BARRA_Y
// ---- pose
struct Expressao { // 0..1 salvo indicado; somam-se
  float sorriso = 0, dentes = 0;                      // cantos sobem; labios separam e mostram os dentes de cima
  float mandibula = 0;                                // queixo desce: 0 fechado, 1 = "A" bem aberto
  float bico = 0, larga = 0;                          // labios em circulo e para frente (U, O); boca esticada para os lados (I, E)
  float fecha = 0;                                    // labios apertados um no outro (M, B, P); vence mandibula
  float morde = 0;                                    // labio de baixo encosta nos dentes de cima (F, V)
  float lingua = 0;                                   // ponta da lingua sobe atras dos dentes (L, N, D, T)
  float cantoDesce = 0;
  float sobeSobrE = 0, sobeSobrD = 0, franze = 0;     // sobrancelhas sobem (cada lado); descem e juntam
  float piscaE = 0, piscaD = 0, arregala = 0, aperta = 0; // palpebras; olhos arregalados; bochecha sobe e aperta o olho por baixo
  float olharX = 0, olharY = 0;                       // rad, + = esquerda dele, + = para cima
};
struct Mao { // dedos: polegar, indicador, medio, anelar, minimo. 0 = esticado, 1 = fechado no punho
  float dobra[5] = {.25f, .25f, .30f, .36f, .42f}; float abre = .3f; }; // abre = leque entre os dedos 0..1
struct Braco { // alvo do punho e orientacao da mao, em metros, no espaco do TRONCO (acompanha o tronco). Lado esquerdo; no direito tudo e espelhado em X por quem monta
  float3 punho = {.262f, .905f, .035f};               // repouso: braco solto ao lado do corpo
  float3 dedos = {.05f, -1, .10f}, palma = {-1, 0, .15f}; // para onde apontam os dedos; para onde olha a palma
  float cotovelo = .15f;                              // giro do cotovelo em volta da linha ombro-punho, rad: 0 = para tras e para baixo, + = para fora
  Mao mao; };
struct Pose { Expressao e; float giro = 0, inclina = 0, tomba = 0; // cabeca em relacao ao tronco, rad: + = para a esquerda dele / para cima / orelha esquerda ao ombro
  float tGiro = 0, tInclina = 0, tTomba = 0;          // tronco, rad, em volta do umbigo: + = esquerda / para frente / para o lado esquerdo
  float ombroE = 0, ombroD = 0, respira = 0;          // ombros sobem 0..1 (25 mm); respiracao 0..1
  Braco be, bd;                                       // esquerdo, direito (o direito tambem e descrito como se fosse esquerdo)
  float t = 0; };                                     // segundos: so para balanco do cabelo
// ---- avatar.cpp: o personagem. Para trocar, reescreva avatar.cpp e mat_avatar.h e mantenha este contrato; boca, gestos, camera e luz continuam valendo.
// Personagem humano: vale separar em rosto, corpo e cabelo, um .cpp e um mat_ por modulo, e listar os modulos em filme.cpp.
M4 troncoMatriz(const Pose& p);                       // tronco em repouso -> mundo do personagem
M4 cabecaMatriz(const Pose& p);                       // cabeca (mm) -> personagem (m); inclui troncoMatriz
struct Avatar { void init(Scene& s); void emit(Scene& s, const Pose& a, const Pose& b, const M4& xa, const M4& xb); }; // a = obturador abre, b = fecha; xa/xb = personagem -> mundo
