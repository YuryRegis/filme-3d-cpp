// Sintetizador de musica e efeitos em C++17, sem samples nem dependencias. A partitura fica em trilha.cpp.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace std;

#include "film/tempo.h"
static const double SR = 48000, DUR = FILME_DUR, PI2 = 6.283185307179586;
static const int N = int(SR * DUR);
static inline double db(double x) { return pow(10.0, x / 20.0); }
static inline double mtof(double m) { return 440.0 * pow(2.0, (m - 69) / 12.0); }
static inline double clampd(double x, double a, double b) { return x < a ? a : x > b ? b : x; }
static inline double smooth01(double x) { x = clampd(x, 0, 1); return x * x * (3 - 2 * x); }

struct Rng {
  uint64_t s;
  explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ull + 0x1234567) { for (int i = 0; i < 8; i++) next(); }
  uint64_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }
  double u() { return (next() >> 11) * (1.0 / 9007199254740992.0); }
  double b() { return 2 * u() - 1; }
  double g() { return (b() + b() + b() + b()) * 0.866; }
};

struct Stereo {
  vector<float> l, r;
  Stereo() : l(N, 0.f), r(N, 0.f) {}
  void add(int i, double a, double b) { if (i >= 0 && i < N) { l[i] += float(a); r[i] += float(b); } }
  void mix(const Stereo& o, double g = 1) { for (int i = 0; i < N; i++) { l[i] += float(o.l[i] * g); r[i] += float(o.r[i] * g); } }
};
static void panGains(double p, double& l, double& r) { double a = (clampd(p, -1, 1) + 1) * PI2 / 8; l = cos(a) * 1.414; r = sin(a) * 1.414; }

// ---------- filtros ----------
struct SVF { // TPT, seguro sob modulacao
  double g = 0, k = 1, a1 = 0, a2 = 0, a3 = 0, s1 = 0, s2 = 0, lp = 0, bp = 0, hp = 0;
  void set(double f, double q) {
    g = tan(M_PI * clampd(f, 8, 21000) / SR); k = 1 / q;
    a1 = 1 / (1 + g * (g + k)); a2 = g * a1; a3 = g * a2;
  }
  void run(double x) {
    double v3 = x - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3;
    s1 = 2 * v1 - s1; s2 = 2 * v2 - s2; lp = v2; bp = v1 * k; hp = x - k * v1 - v2;
  }
  double L(double x) { run(x); return lp; }
  double B(double x) { run(x); return bp; } // ganho 1 no centro
  double H(double x) { run(x); return hp; }
};
struct Biquad {
  double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
  double run(double x) { double y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; }
  static Biquad mk(double b0, double b1, double b2, double a0, double a1, double a2) {
    Biquad q; q.b0 = b0 / a0; q.b1 = b1 / a0; q.b2 = b2 / a0; q.a1 = a1 / a0; q.a2 = a2 / a0; return q;
  }
  static Biquad peak(double f, double q, double g) {
    double A = pow(10, g / 40), w = PI2 * f / SR, al = sin(w) / (2 * q), c = cos(w);
    return mk(1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A);
  }
  static Biquad hshelf(double f, double g) {
    double A = pow(10, g / 40), w = PI2 * f / SR, c = cos(w), al = sin(w) / 2 * sqrt(2.0), s = 2 * sqrt(A) * al;
    return mk(A * ((A + 1) + (A - 1) * c + s), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - s),
              (A + 1) - (A - 1) * c + s, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - s);
  }
  static Biquad hp(double f, double q = 0.7071) {
    double w = PI2 * f / SR, c = cos(w), al = sin(w) / (2 * q);
    return mk((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + al, -2 * c, 1 - al);
  }
};
static void eqBus(Stereo& s, const vector<array<double, 3>>& peaks, double shelfF, double shelfG, double hpF, double spread = 0.0) {
  for (int ch = 0; ch < 2; ch++) {
    vector<Biquad> f; double m = ch ? 1 + spread : 1 - spread;
    f.push_back(Biquad::hp(hpF));
    for (auto& p : peaks) f.push_back(Biquad::peak(p[0] * m, p[1], p[2]));
    if (shelfG != 0) f.push_back(Biquad::hshelf(shelfF, shelfG));
    auto& v = ch ? s.r : s.l;
    for (int i = 0; i < N; i++) { double x = v[i]; for (auto& q : f) x = q.run(x); v[i] = float(x); }
  }
}

// ---------- automacao ----------
struct Curve {
  vector<pair<double, double>> k; mutable size_t c = 0;
  Curve(initializer_list<pair<double, double>> l) : k(l) {}
  double operator()(double t) const {
    if (t <= k.front().first) return k.front().second;
    if (t >= k.back().first) return k.back().second;
    if (c >= k.size() - 1 || k[c].first > t) c = 0;
    while (k[c + 1].first < t) c++;
    double d = k[c + 1].first - k[c].first;
    return d <= 0 ? k[c + 1].second : k[c].second + (k[c + 1].second - k[c].second) * smooth01((t - k[c].first) / d);
  }
};
// ---------- partitura ----------
struct Note { double t, d; int m; double v; };
typedef vector<Note> Line;
struct Inst {
  int voices; double detune, vibD, vibR, atk, rel, glide, cutBase, cutTrack, cutExp, pan, width, noise, comb, lateMs, gain;
  int shape = 0; double trem = 0; // shape: 0 arco/metal (serra), 1 flauta, 2 clarinete
};
static inline double blep(double p, double dp) {
  if (p < dp) { p /= dp; return p + p - p * p - 1; }
  if (p > 1 - dp) { p = (p - 1) / dp; return p * p + p + p + 1; }
  return 0;
}
static inline double saw(double p, double dp) { if (p >= 1) p -= 1; return 2 * p - 1 - blep(p, dp); }

static void renderLine(Stereo& out, const Line& L, const Inst& I, const Curve& X0, uint64_t seed) {
  if (L.empty()) return;
  for (int v = 0; v < I.voices; v++) {
    Curve X = X0;
    Rng R(seed * 1000 + v);
    double det = R.g() * I.detune, late = (R.u() - .3) * I.lateMs * .001;
    double vr = I.vibR * (1 + .12 * R.b()), vd = I.vibD * (1 + .3 * R.b()), vp = R.u() * PI2;
    double beta = .10 + .05 * R.u(), ph = R.u(), pl, pr;
    double pos = I.voices > 1 ? 2.0 * v / (I.voices - 1) - 1 : 0;
    panGains(I.pan + I.width * pos + .05 * R.b(), pl, pr);
    double drift = 0, driftT = 0, trem = 0, tremT = 0, env = 0, cutS = 500, f = mtof(L[0].m), dyn = 0;
    double tremPh = R.u() * PI2, tremR = I.trem * (1 + .12 * R.b());
    SVF lp1, lp2, nb; size_t ni = 0; int cur = -1; double onset = -9, noteStart = -9, curV = 1;
    int i0 = max(0, int((L[0].t - .1) * SR)), i1 = min(N, int((L.back().t + L.back().d + I.rel * 7) * SR));
    double g = I.gain / sqrt(double(I.voices));
    vector<double> hum(L.size()); for (auto& h : hum) h = R.b() * .005;
    double legDip = 1, aCoef = 1 - exp(-1 / (I.atk * SR)), rCoef = 1 - exp(-1 / (I.rel * SR));
    double glC = 1 - exp(-1 / (I.glide * SR)), inc = f / SR, vibNow = 0, vibAmt = 0, cn = 0;
    for (int i = i0; i < i1; i++) {
      double t = i / SR - late;
      while (ni < L.size() && t >= L[ni].t + hum[ni]) {
        bool legato = cur >= 0 && L[cur].t + L[cur].d > L[ni].t - .03 && env > .2;
        if (!legato) { onset = t; f = mtof(L[ni].m); }
        noteStart = t; cur = int(ni); ni++;
      }
      bool on = cur >= 0 && t < L[cur].t + L[cur].d + .02;
      if ((i & 15) == 0) {
        if ((i & 2047) == 0) { driftT = R.g() * 3.5; tremT = R.g() * .10; }
        drift += (driftT - drift) * .0025; trem += (tremT - trem) * .004;
        double x = X(t); dyn = pow(x, 1.3);
        vibAmt = smooth01((t - onset - .15) / .7) * (.55 + .6 * x);
        vp += PI2 * vr * 16 / SR; vibNow = sin(vp) * vd * vibAmt;
        if (cur >= 0) curV += (L[cur].v - curV) * .02;
        // arcada: leve crescendo-decrescendo dentro da nota
        double nd = cur >= 0 ? L[cur].d : 1, nx = clampd((t - noteStart) / nd, 0, 1);
        double shape = .86 + .14 * sin(M_PI * pow(nx, .7));
        double dip = t - noteStart; legDip = shape * (1 - .28 * exp(-dip * dip / (.055 * .055)));
        double c = (I.cutBase + I.cutTrack * f + I.cutExp * x * x) * (.6 + .4 * env);
        cutS += (c - cutS) * .05; lp1.set(cutS, .62); lp2.set(cutS * 1.8, .6);
        nb.set(I.shape ? clampd(f * 2.2, 500, 5000) : 2300, I.shape ? .8 : .7);
        if (tremR > 0) { tremPh += PI2 * tremR * 16 / SR; legDip *= .62 + .38 * sin(tremPh); }
        inc = f * pow(2, (det + drift + vibNow) / 1200) / SR;
      }
      double ft = cur >= 0 ? mtof(L[cur].m) : f; if (cur != int(cn) || fabs(f - ft) > .001) f += (ft - f) * glC; cn = cur;
      env += ((on ? 1 : 0) - env) * (on ? aCoef : rCoef);
      if (env < 1e-6 && !on) { continue; }
      ph += inc; if (ph >= 1) ph -= 1;
      double nz = R.b(), y;
      if (I.shape == 0) {
        y = (saw(ph, inc) - I.comb * saw(ph + beta, inc)) * .5;
        y = lp2.L(lp1.L(y));
        y += nb.B(nz) * I.noise * (.35 + .65 * ph) * (.4 + dyn); // ruido de arco preso ao periodo
      } else if (I.shape == 1) {
        double w = PI2 * ph; y = .5 * (sin(w) + (.16 + .2 * dyn) * sin(2 * w) + (.05 + .10 * dyn) * sin(3 * w) + .04 * dyn * sin(4 * w));
        y *= 1 + .10 * vibNow / (vd + 1e-9); y += nb.B(nz) * I.noise;
      } else {
        double w = PI2 * ph; y = .5 * (sin(w) + .03 * sin(2 * w) + (.18 + .25 * dyn) * sin(3 * w) + .02 * sin(4 * w) + (.05 + .14 * dyn) * sin(5 * w) + .05 * dyn * sin(7 * w));
        y += nb.B(nz) * I.noise;
      }
      double a = env * dyn * legDip * curV * (1 + trem) * g * y;
      out.add(i, a * pl, a * pr);
    }
  }
}

// ---------- modais: piano de feltro, harpa, celesta, sino, corpos ----------
struct Partial { double f, a, tau, a2 = 0, tau2 = 1; };
static void modal(Stereo& o, double t0, const vector<Partial>& P, double gain, double pan, double atkMs, double dur, double relTau, Rng& R, double width = .25) {
  int i0 = int(t0 * SR);
  double pl, pr; panGains(pan, pl, pr);
  for (auto& p : P) {
    if (p.f > 16000 || p.f < 15) continue;
    double w = PI2 * p.f / SR, c = 2 * cos(w), s1 = -sin(w), s2 = -sin(2 * w); // y[-1], y[-2] => fase 0
    double e1 = exp(-1 / (p.tau * SR)), e2 = exp(-1 / (p.tau2 * SR)), A = p.a * gain, B = p.a2 * gain, er = exp(-1 / (relTau * SR)), rel = 1;
    double gl = pl * (1 + width * R.b()), gr = pr * (1 + width * R.b());
    int atk = max(1, int(atkMs * .001 * SR)), nd = int(dur * SR);
    for (int n = 0; i0 + n < N; n++) {
      double y = c * s1 - s2; s2 = s1; s1 = y;
      A *= e1; B *= e2; if (n > nd) rel *= er;
      double e = (A + B) * rel; if ((n & 255) == 0 && n > atk && fabs(e) < 1e-7) break;
      if (n < atk) e *= .5 - .5 * cos(M_PI * n / atk);
      o.add(i0 + n, y * e * gl, y * e * gr);
    }
  }
}
static void noiseHit(Stereo& o, double t0, double f0, double f1, double q, double atk, double dec, double gain, double pan, Rng& R, int mode = 1, double width = .4) {
  SVF a, b, a2, b2; int i0 = int(t0 * SR), n1 = int((atk + dec * 8) * SR); double pl, pr; panGains(pan, pl, pr);
  for (int n = 0; n < n1; n++) {
    double t = n / SR;
    if ((n & 15) == 0) { double f = f1 + (f0 - f1) * exp(-t / (atk + dec)); a.set(f, q); b.set(f, q); a2.set(f * 2.6, .7); b2.set(f * 2.6, .7); }
    double e = t < atk ? smooth01(t / atk) : exp(-(t - atk) / dec); e *= smooth01((n1 / SR - t) / (dec));
    double m = R.b(), x = m + width * R.b(), y = m + width * R.b(); a.run(x); b.run(y);
    double u = mode == 0 ? a.lp : mode == 1 ? a.bp : a.hp, v = mode == 0 ? b.lp : mode == 1 ? b.bp : b.hp;
    if (mode != 2) { u = a2.L(u) * 1.1; v = b2.L(v) * 1.1; } // segunda inclinacao: sem chiado no topo
    o.add(i0 + n, u * e * gain * pl, v * e * gain * pr);
  }
}
static void pianoNote(Stereo& o, double t, double d, int m, double vel, Rng& R) {
  double f0 = mtof(m), B = 7e-5 * pow(2, (m - 45) / 9.0), fc = 480 + 1500 * vel * vel + f0 * .9;
  double T = 5.2 * pow(2, -(m - 45) / 17.0); vector<Partial> P;
  double norm = pow(f0 / 220, -.12);
  for (int n = 1; n <= 36; n++) {
    double f = n * f0 * sqrt(1 + B * n * n); if (f > 9000) break;
    double a = (fabs(sin(n * M_PI / 7.6)) + .04) / pow(n, .75) * exp(-f / fc) * (1 + .25 * R.b());
    double tau = T / (1 + pow(f / 1300, 1.15));
    for (int s = 0; s < 2; s++) { double de = pow(2, (s ? 1 : -1) * (.35 + .3 * R.u()) / 1200); P.push_back({f * de, a * .36, tau * .3, a * .15, tau * 1.1}); }
  }
  double g = .30 * pow(vel, 1.3) * norm, pan = clampd((m - 60) / 95.0, -.18, .25);
  modal(o, t, P, g, pan, 3.5 + 3 * (1 - vel), d, .16, R, .22);
  noiseHit(o, t, 420, 260, .7, .004, .016, .055 * vel, pan, R, 0);                                             // martelo com feltro
  modal(o, t, {{92, .5, .05}, {147, .4, .04}, {218, .25, .03}}, .05 * vel, pan, 3, 1, .1, R);                  // tampo
  if (R.u() < .5) noiseHit(o, t + d, 900, 600, .6, .012, .03, .005, pan, R, 1);                                 // abafador
}
static void harpNote(Stereo& o, double t, int m, double vel, Rng& R, double d = 6) {
  double f0 = mtof(m), T = 1.7 * pow(2, -(m - 60) / 20.0), pp = .32 + .1 * R.u(); vector<Partial> P;
  for (int n = 1; n <= 26; n++) {
    double f = n * f0 * sqrt(1 + 2.5e-5 * n * n); if (f > 10000) break;
    double a = fabs(sin(n * M_PI * pp)) / pow(n, 1.15) * exp(-f / (1200 + 2600 * vel));
    P.push_back({f, a * .75, T / (1 + pow(f / 1500, 1.1)) * .45, a * .3, T / (1 + pow(f / 1500, 1.1)) * 1.3});
  }
  double pan = clampd((m - 66) / 50.0 - .25, -.6, .4);
  modal(o, t, P, .20 * pow(vel, 1.2), pan, 1.6, d, .25, R);
  noiseHit(o, t, 1500, 900, .8, .002, .008, .012 * vel, pan, R, 1);
}
static void celestaNote(Stereo& o, double t, int m, double vel, Rng& R) {
  double f = mtof(m), T = 1.5 * pow(2, -(m - 72) / 22.0);
  modal(o, t, {{f, 1, T * .5, .5, T * 1.4}, {f * 2.004, .10, T * .5}, {f * 3.01, .05, T * .3}, {f * 4.02, .09, T * .22}, {f * 6.7, .018, .06}},
        .13 * pow(vel, 1.1), clampd((m - 80) / 40.0 + .15, -.5, .5), 2.2, 9, .3, R, .10);
  noiseHit(o, t, 1100, 700, .8, .002, .010, .010 * vel, .15, R, 1);
}
static void bellNote(Stereo& o, double t, double f, double g, Rng& R) {
  modal(o, t, {{f * .5, .30, 2.6}, {f, 1, 2.2}, {f * 1.0025, .5, 2.4}, {f * 1.5, .16, 1.4}, {f * 2.0, .28, 1.2}, {f * 2.997, .10, .7}, {f * 4.16, .05, .35}, {f * 5.43, .02, .2}},
        g, 0, 5, 9, .5, R, .10);
}
static void pizzNote(Stereo& o, double t, int m, double vel, double pan, Rng& R) { // naipe pequeno: tres ataques quase juntos
  double f0 = mtof(m), T = .42 * pow(2, -(m - 55) / 22.0);
  for (int k = 0; k < 3; k++) {
    vector<Partial> P; double de = pow(2, 5 * R.b() / 1200), pp = .17 + .06 * R.u();
    for (int n = 1; n <= 16; n++) { double f = n * f0 * de; if (f > 7000) break; double a = (fabs(sin(n * M_PI * pp)) + .03) / pow(n, 1.0) * exp(-f / (900 + 1500 * vel)); P.push_back({f, a, T / (1 + pow(f / 700, .9)) * .6, a * .25, T / (1 + pow(f / 700, .9)) * 1.6}); }
    modal(o, t + (k ? .003 + .005 * R.u() : 0), P, .16 * pow(vel, 1.1), pan + .15 * (k - 1), 2.0, 3, .1, R, .15);
  }
  modal(o, t, {{180, .5, .03}, {290, .4, .022}, {430, .2, .015}}, .04 * vel, pan, 1.5, .5, .05, R);
}

// ---------- reverb: difusores + FDN 16x16 (Hadamard), linhas moduladas e amortecidas ----------
static void fdn(const Stereo& in, Stereo& out, double rt, double pre, double damp, double size, double lowCut) {
  static const int base[16] = {1433, 1601, 1787, 1949, 2129, 2333, 2521, 2749, 2963, 3181, 3407, 3637, 3863, 4127, 4397, 4691};
  struct AP { vector<double> b; int p = 0; AP(int n) : b(n, 0.) {} double run(double x) { double d = b[p], y = d - .62 * x; b[p] = x + .62 * y; p = (p + 1) % b.size(); return y; } };
  vector<AP> al = {AP(229), AP(353), AP(557), AP(811)}, ar = {AP(241), AP(379), AP(523), AP(839)};
  const int M = 8192; vector<vector<double>> d(16, vector<double>(M, 0.)); double lp[16] = {0}, g[16], len[16], ph[16], rate[16], c[16], s[16];
  for (int k = 0; k < 16; k++) { len[k] = base[k] * size; g[k] = pow(10, -3 * len[k] / (rt * SR)); ph[k] = k * 2.399; rate[k] = .18 + .045 * k; c[k] = s[k] = 0; }
  int P = int(pre * SR); Biquad hl = Biquad::hp(lowCut), hr = hl;
  static const double et[2][7] = {{.0091, .0163, .0247, .0338, .0451, .0587, .0719}, {.0107, .0181, .0229, .0367, .0433, .0613, .0751}};
  for (int i = 0; i < N; i++) {
    double xl = i >= P ? in.l[i - P] : 0, xr = i >= P ? in.r[i - P] : 0, el = 0, er = 0;
    for (int k = 0; k < 7; k++) {
      int a = i - int((et[0][k] * size) * SR), b = i - int((et[1][k] * size) * SR); double q = .32 * pow(.82, k) * (k & 1 ? -1 : 1);
      if (a >= 0) el += q * (.75 * in.l[a] + .25 * in.r[a]); if (b >= 0) er += q * (.75 * in.r[b] + .25 * in.l[b]);
    }
    xl = hl.run(xl); xr = hr.run(xr); for (auto& a : al) xl = a.run(xl); for (auto& a : ar) xr = a.run(xr);
    double v[16];
    for (int k = 0; k < 16; k++) {
      if ((i & 63) == 0) { ph[k] += PI2 * rate[k] * 64 / SR; s[k] = (sin(ph[k]) * 7 - c[k]) / 64; }
      c[k] += s[k];
      double rp = i - len[k] - c[k] - 8; if (rp < 0) { v[k] = 0; continue; }
      int ip = int(rp); double fr = rp - ip, y = d[k][ip & (M - 1)] * (1 - fr) + d[k][(ip + 1) & (M - 1)] * fr;
      lp[k] += (y - lp[k]) * damp; v[k] = lp[k] * g[k];
    }
    double ol = 0, orr = 0; for (int k = 0; k < 16; k++) { (k & 1 ? orr : ol) += v[k] * ((k >> 1) & 1 ? -1 : 1); }
    for (int h = 1; h < 16; h <<= 1) for (int a = 0; a < 16; a++) if (!(a & h)) { double p = v[a], q = v[a | h]; v[a] = p + q; v[a | h] = p - q; }
    for (int k = 0; k < 16; k++) d[k][i & (M - 1)] = v[k] * .25 + (k & 1 ? xr : xl) * .35 * ((k >> 2) & 1 ? -1 : 1);
    out.l[i] += float(el + ol * .5); out.r[i] += float(er + orr * .5);
  }
}
// ---------- efeitos ----------
struct Pink { double b0 = 0, b1 = 0, b2 = 0; double run(double w) { b0 = .99765 * b0 + w * .0990460; b1 = .963 * b1 + w * .2965164; b2 = .57 * b2 + w * 1.0526913; return (b0 + b1 + b2 + w * .1848) * .25; } };
struct Wander { // passeio lento em ~[-1,1]
  Rng R; double y = 0, tgt = 0, z = 0; int n = 0; double per; Wander(uint64_t s, double p) : R(s), per(p) {}
  double step(int blk) { n -= blk; if (n <= 0) { tgt = R.b(); n = int(per * (.5 + R.u()) * SR); } double k = 1 - exp(-blk / (per * .35 * SR)); y += (tgt - y) * k; z += (y - z) * k; return z; }
};
static void wingBeat(Stereo& o, double t, double g, double pan, double size, Rng& R) {
  t -= .061; // centro de energia no tempo do roteiro
  noiseHit(o, t, 170 * size, 85 * size, .75, .050, .060, 1.15 * g, pan, R, 1, .3);            // ar deslocado
  noiseHit(o, t + .012, 520 * size, 240 * size, .7, .045, .050, .40 * g, pan, R, 1, .7);        // corpo da asa
  // penas: ruido agudo com tremulacao irregular
  SVF a, b, la, lb; a.set(1500, .8); b.set(1750, .8); la.set(3800, .6); lb.set(4000, .6); int i0 = int((t + .02) * SR), n1 = int(.20 * SR); double pl, pr; panGains(pan, pl, pr); double ph = 0, fl = 48 + 14 * R.u(), am = 0;
  for (int n = 0; n < n1; n++) {
    double x = double(n) / n1, e = pow(sin(M_PI * pow(x, .7)), 2); ph += PI2 * fl * (1.15 - .4 * x) / SR;
    if ((n & 63) == 0) am = .7 + .6 * R.u();
    double m = (.35 + .65 * pow(.5 + .5 * sin(ph), 2)) * am * e * .17 * g, w = R.b();
    o.add(i0 + n, la.L(a.B(w + .5 * R.b())) * m * 1.15 * pl, lb.L(b.B(w + .5 * R.b())) * m * 1.15 * pr);
  }
  noiseHit(o, t + .15, 380, 300, .8, .05, .05, .18 * g, pan, R, 1);                             // retorno
}
static void rustle(Stereo& o, double t0, double t1, double dens, double f, double g, double pan, Rng& R, double minMs = 5, double maxMs = 22) {
  for (double t = t0; t < t1; t += -log(R.u() + 1e-9) / dens) {
    double x = (t - t0) / (t1 - t0), e = sin(M_PI * clampd(x, 0, 1));
    noiseHit(o, t, f * (.6 + .9 * R.u()), f * .8, 1.1, .002 + .004 * R.u(), (minMs + (maxMs - minMs) * R.u()) * .001, g * e * (.2 + .8 * R.u() * R.u()), pan + .35 * R.b(), R, 1, .3);
  }
}
// servo desenhado: tom curto entre duas alturas, dentes da engrenagem em AM, passa do ponto, acomoda e trava
static void servo(Stereo& o, double t0, double dur, double m0, double m1, double g, double pan, Rng& R, bool lock) {
  double pl, pr, p = 0, q = 0; panGains(pan, pl, pr); SVF lp, nb; lp.set(3200, .7); nb.set(2400, 2); int n1 = int(dur * SR), i0 = int(t0 * SR);
  for (int n = 0; n < n1; n++) {
    double x = double(n) / n1, e = smooth01(n / (.005 * SR)) * smooth01((1 - x) / .22);
    double pos = smooth01(x / .72) * 1.10 - .10 * smooth01((x - .72) / .28), f = mtof(m0 + (m1 - m0) * pos);
    p += f / SR; q += (46 + 40 * sin(M_PI * x)) / SR; p -= floor(p); q -= floor(q);
    double y = .55 * sin(PI2 * p) + .30 * (2 * fabs(2 * p - 1) - 1) + .12 * sin(PI2 * 2 * p) + .06 * sin(PI2 * 5 * p), am = .72 + .28 * sin(PI2 * q);
    y = lp.L(y * am) + nb.B(R.b()) * .10 * am; o.add(i0 + n, y * e * g * pl, y * e * g * pr);
  }
  if (lock) { double t = t0 + dur * .92; modal(o, t, {{620, .8, .020}, {1240, .5, .014}, {2210, .35, .010}, {3900, .15, .006}}, g * .9, pan, .8, .3, .05, R); noiseHit(o, t, 260, 160, .7, .002, .018, g * .8, pan, R, 0); }
}
// ---------- medicao BS.1770 e limitador ----------
static double lufs(const Stereo& s, double a = 0, double b = DUR, bool gate = true) {
  vector<double> pw(N);
  for (int ch = 0; ch < 2; ch++) {
    Biquad p = Biquad::mk(1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585), q = Biquad::mk(1, -2, 1, 1, -1.99004745483398, .99007225036621);
    auto& v = ch ? s.r : s.l; for (int i = 0; i < N; i++) { double y = q.run(p.run(v[i])); pw[i] += y * y; }
  }
  vector<double> bl; int w = int(.4 * SR), h = int(.1 * SR);
  for (int i = int(a * SR); i + w <= int(b * SR); i += h) { double e = 0; for (int k = 0; k < w; k++) e += pw[i + k]; bl.push_back(e / w); }
  auto L = [](double e) { return -.691 + 10 * log10(e + 1e-20); }; auto mean = [&](double th) { double e = 0; int n = 0; for (double x : bl) if (L(x) > th) { e += x; n++; } return n ? e / n : 1e-12; };
  if (!gate) return L(mean(-200));
  return L(mean(max(-70., L(mean(-70)) - 10)));
}
static double tpAt(const vector<float>& v, int i, const vector<array<double, 24>>& fir) {
  double m = fabs(v[i]); if (i < 12 || i > N - 14) return m;
  for (auto& f : fir) { double y = 0; for (int k = 0; k < 24; k++) y += v[i - 11 + k] * f[k]; m = max(m, fabs(y)); } return m;
}
static vector<array<double, 24>> tpFir() {
  vector<array<double, 24>> F; for (int p = 1; p < 4; p++) { array<double, 24> f; double s = 0; for (int k = 0; k < 24; k++) { double x = (k - 11) - p / 4.0, w = .5 + .5 * cos(M_PI * x / 12.5); f[k] = (fabs(x) < 1e-9 ? 1 : sin(M_PI * x) / (M_PI * x)) * w; s += f[k]; } for (auto& x : f) x /= s; F.push_back(f); } return F;
}
static double limiter(Stereo& s, double ceilDb) {
  auto F = tpFir(); double c = db(ceilDb); int LA = int(.006 * SR); vector<double> g(N), h(N); double red = 1;
  for (int i = 0; i < N; i++) g[i] = min(1., c / max(1e-9, max(tpAt(s.l, i, F), tpAt(s.r, i, F))));
  // minimo deslizante centrado e depois media: ganho suave que nunca chega atrasado
  vector<int> dq(N + 1); int a = 0, b = 0;
  for (int i = 0; i < N + LA; i++) { if (i < N) { while (b > a && g[dq[b - 1]] >= g[i]) b--; dq[b++] = i; } while (dq[a] < i - 2 * LA) a++; if (i >= LA) h[i - LA] = g[dq[a]]; }
  double rel = 1 - exp(-1 / (.18 * SR)), y = 1; for (int i = 0; i < N; i++) { y = min(h[i], y + (1 - y) * rel); h[i] = y; }
  vector<double> cs(N + 1, 0.); for (int i = 0; i < N; i++) cs[i + 1] = cs[i] + h[i];
  for (int i = 0; i < N; i++) { int p = max(0, i - LA), q = min(N - 1, i + LA); double k = (cs[q + 1] - cs[p]) / (q + 1 - p); red = min(red, k); s.l[i] *= float(k); s.r[i] *= float(k); }
  return 20 * log10(red);
}
static void writeWav(const string& path, const Stereo& s) {
  FILE* f = fopen(path.c_str(), "wb"); if (!f) { perror(path.c_str()); exit(1); }
  uint32_t dl = uint32_t(N) * 6, r; uint16_t h; auto w4 = [&](uint32_t x) { r = x; fwrite(&r, 4, 1, f); }; auto w2 = [&](uint16_t x) { h = x; fwrite(&h, 2, 1, f); };
  fwrite("RIFF", 1, 4, f); w4(36 + dl); fwrite("WAVEfmt ", 1, 8, f); w4(16); w2(1); w2(2); w4(48000); w4(288000); w2(6); w2(24); fwrite("data", 1, 4, f); w4(dl);
  vector<uint8_t> o(dl); size_t p = 0;
  for (int i = 0; i < N; i++) for (int c = 0; c < 2; c++) { int32_t v = int32_t(lrint(clampd(c ? s.r[i] : s.l[i], -1, 1) * 8388607)); o[p++] = v & 255; o[p++] = (v >> 8) & 255; o[p++] = (v >> 16) & 255; }
  fwrite(o.data(), 1, dl, f); fclose(f);
}
