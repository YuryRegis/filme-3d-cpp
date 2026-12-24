#include "assets/cena.h"
std::vector<std::string> cenaModulos() { return {"rosto", "corpo", "cabelo"}; } // ESTA ordem: os tres usam kinds 100, 200 e 300. Modulos do filme entram depois (400...)
static const Quem ELENCO[] = {MENINA, VELHO}; // so quem aparece: cada pessoa custa 1 a 2,5 s de init e uns 100 a 150 MB de cabelo
void Cena::init(Scene& s) { for (Quem q : ELENCO) { Um& x = u[q]; x.r.init(s, q); x.c.init(s, q); x.h.init(s, q); x.ok = true; } }
void Cena::emit(Scene& s, const Estado& a, const Estado& b, float) { Um& x = u[a.q]; if (!x.ok) return; M4 A = mRy(a.ang), B = mRy(b.ang); // posicao no mundo: simd_mul(mT(p), mRy(ang))
  float h = medidas(a.q).altura; luzesEstudio(s, v3(0, a.rosto ? h * .92f : h * .52f, 0), a.rosto ? h * .32f : h * .95f);
  x.r.emit(s, a.p, b.p, A, B); x.c.emit(s, a.p, b.p, A, B); x.h.emit(s, a.p, b.p, A, B); }
