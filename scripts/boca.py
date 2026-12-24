"""Gera src/film/fala.h (boca) a partir do audio, para falas longas. Precisa de numpy e mlx_whisper (modelo ja baixado; roda sem rede).
uso: python boca.py PASTA [--so-tabela]     1a vez transcreve em PASTA/trab/palavras.json: corrija nomes ali e rode de novo com --so-tabela.
Palavra estrangeira: "pronuncia": {"labs": "l E b s"} em plano.json. Sons: a E e i O o u (vogais) ~ (nasal) p b m f v t d n l s z X J T k g R r L N
"""
import glob, hashlib, json, os, re, subprocess, sys, unicodedata
import numpy as np
VOG = "aEeiOou"
def fones(w, pron):
    w = re.sub(r"[^\w]", "", w.lower())
    if w in pron: return [(p, 0) for p in pron[w].split()]
    if not w: return []
    if w.isdigit(): w = {"1": "um", "2": "dois", "3": "três", "4": "quatro", "5": "cinco", "6": "seis", "7": "sete", "8": "oito", "9": "nove", "10": "dez"}.get(w, "número")
    out = []; i = 0; n = len(w); at = lambda k: w[k] if 0 <= k < n else ""; semac = lambda c: unicodedata.normalize("NFD", c)[0] if c else ""
    def ev(c): return semac(c) in "aeiou" if c else False
    while i < n:
        c, d = w[i], at(i + 1); b = semac(c); fr = semac(d) in ("e", "i") if d else False
        if b in "aeiouy" and c != "ç":
            ac = c != b and c not in "ãõàü"; p = {"á": "a", "é": "E", "ê": "e", "ó": "O", "ô": "o", "ã": "a", "õ": "o", "y": "i"}.get(c, b); fim = i == n - 1 or (i == n - 2 and d == "s")
            if fim and n > 1 and c == "o": p = "u"
            if fim and n > 1 and c == "e": p = "i"
            out.append([p, ac or c in "ãõ"])
            if d in "mn" and d and not ev(at(i + 2)) and at(i + 2) != "h":
                out.append(["~", 0]); i += 1
                if d == "m" and i == n - 1: out.append(["u" if b == "a" else "i", 0]) if b in "ae" else None
                if d == "m" and at(i + 1) in "pb" and at(i + 1): out[-1] = ["m", 0]
            i += 1; continue
        i2 = c + d
        if i2 == "ch": out.append(["X", 0]); i += 2
        elif i2 == "lh": out.append(["L", 0]); i += 2
        elif i2 == "nh": out.append(["N", 0]); i += 2
        elif i2 == "rr": out.append(["R", 0]); i += 2
        elif i2 == "ss": out.append(["s", 0]); i += 2
        elif c == "q": out.append(["k", 0]); i += 2 if d == "u" and semac(at(i + 2)) in ("e", "i") else 1
        elif i2 == "gu" and semac(at(i + 2)) in ("e", "i"): out.append(["g", 0]); i += 2
        elif i2 == "sc" and semac(at(i + 2)) in ("e", "i"): out.append(["s", 0]); i += 2
        elif c == "h": i += 1
        else:
            p = {"ç": "s", "c": "s" if fr else "k", "g": "J" if fr else "g", "j": "J", "x": "X", "r": "R" if i == 0 else "r", "w": "u"}.get(c, c)
            if c == "l" and not ev(d): p = "u"
            if c in "td" and (semac(d) == "i" or (d == "e" and i + 2 >= n - (at(n - 1) == "s"))): p = "T"
            out.append([p, 0]); i += 1
    v = [k for k, x in enumerate(out) if x[0] in VOG]
    if v and not any(out[k][1] for k in v): out[v[-2] if len(v) > 1 and re.search(r"([aeo]s?|am|em|ens)$", w) and w[-2:] not in ("ão",) else v[-1]][1] = 1
    return [(p, int(bool(a))) for p, a in out]
# classe acustica e duracao tipica (s)
def classe(p): return "V" if p in VOG else "S" if p in "szXJT" else "F" if p in "fv" else "Q" if p in "pbtdkg" else "M"
DUR = {"V": .085, "S": .085, "F": .07, "Q": .055, "M": .05}
def acustica(x, sr=16000, h=160, n=400):
    k = len(x) // h; x = np.pad(x, (n // 2, n)); I = np.arange(k)[:, None] * h + np.arange(n); S = np.abs(np.fft.rfft(x[I] * np.hanning(n), 512)) ** 2 + 1e-9; f = np.fft.rfftfreq(512, 1 / sr)
    db = lambda m: 10 * np.log10(S[:, m].sum(1)); E = db(f > 80); lo = db((f > 250) & (f < 2500)); hi = db(f > 3500)
    loc = np.array([np.percentile(E[max(0, i - 75):i + 75], 92) for i in range(0, k, 10)]).repeat(10)[:k]; return E - loc, lo - loc, hi - lo
def custo(c, E, lo, hf):
    pos = lambda v: np.maximum(v, 0); b = pos(-7 - lo) / 5
    if c == "V": return b + pos(hf + 6) / 8
    if c == "M": return pos(abs(E + 9) - 5) / 6 + pos(hf + 8) / 8
    if c == "S": return pos(4 - hf) / 6 + pos(-28 - E) / 6
    if c == "F": return pos(-2 - hf) / 9 + pos(E + 10) / 6
    return pos(E + 13) / 6  # oclusiva: queda de volume
def alinha(ph, E, lo, hf, i0, i1):
    """Viterbi com duracao: ph = [(som, tonica, quadro esperado, folga)], devolve (ini, fim) em quadros de 10 ms."""
    n, T, D = len(ph), i1 - i0, 40; INF = 1e9; B = np.full((n + 1, T + 1), INF); vol = np.zeros((n + 1, T + 1), int); voz = np.concatenate([[0], np.cumsum(.004 + .35 * (E[i0:i1] > -18))]); B[0] = voz  # voz sem som atribuido custa
    C = {c: np.concatenate([[0], np.cumsum(custo(c, E[i0:i1], lo[i0:i1], hf[i0:i1]))]) for c in "VMSFQ"}; t = np.arange(T + 1)
    vao = np.zeros((n + 1, T + 1), int)
    for j, (p, ton, esp, folga, ult) in enumerate(ph):
        c = classe(p); m = DUR[c] * (1.45 if ton else .8 if c == "V" else 1)
        for d in range(2, D):
            if d > T: break
            # hesitacao estica a vogal, nao a consoante
            q = B[j, :T + 1 - d] + C[c][d:] - C[c][:T + 1 - d] + (1.1 if d * .01 < m else .6 if c == "V" else 2.6) * np.log(d * .01 / m) ** 2 + np.maximum(abs(t[:T + 1 - d] + d / 2 + i0 - esp) - folga, 0) * .12
            k = q < B[j + 1, d:]; B[j + 1, d:][k] = q[k]; vol[j + 1, d:][k] = d
        if ult and j + 1 < n:  # pausa opcional entre palavras
            z = B[j + 1] - voz; m_ = np.minimum.accumulate(z); org = np.maximum.accumulate(np.where(z <= m_, t, 0)); q = m_ + voz + .5; k = q < B[j + 1]; vao[j + 1][k] = org[k]; B[j + 1][k] = q[k]
    f = int(np.argmin(B[n] + voz[-1] - voz)); r = []
    for j in range(n, 0, -1):
        if j < n and vao[j, f]: f = vao[j, f]
        d = vol[j, f]; r.append((f - d + i0, f + i0)); f -= d
    return r[::-1]
FORMA = {"a": (.72, 0, .22, 0, 0, 0, .3), "E": (.52, 0, .42, 0, 0, 0, .35), "e": (.34, 0, .45, 0, 0, 0, .35), "i": (.15, 0, .70, 0, 0, 0, .5), "O": (.60, .55, 0, 0, 0, 0, 0), "o": (.36, .75, 0, 0, 0, 0, 0), "u": (.18, .85, 0, 0, 0, 0, 0),
  "s": (.08, 0, .32, 0, 0, 0, .75), "z": (.08, 0, .32, 0, 0, 0, .75), "X": (.12, .55, 0, 0, 0, 0, .75), "J": (.12, .55, 0, 0, 0, 0, .7), "T": (.12, .15, .25, 0, 0, .6, .6), "f": (.10, 0, .1, 0, 1, 0, .5), "v": (.10, 0, .1, 0, 1, 0, .5),
  "t": (.14, 0, .15, 0, 0, 1, .4), "d": (.14, 0, .15, 0, 0, 1, .4), "n": (.16, 0, .12, 0, 0, 1, .25), "l": (.18, 0, .12, 0, 0, 1, .25), "r": (.20, 0, .12, 0, 0, .8, .25), "L": (.16, 0, .4, 0, 0, .7, .3), "N": (.16, 0, .4, 0, 0, .5, .3)}
def tabela(al, E):
    K = []; ant = 0.0; N = (0.,) * 7
    for g in al:  # um grupo entre pausas
        a, b = g[0][2], g[-1][3]
        if a - ant > .30: K.append((max(ant + .16, a - .13), N))
        for j, (p, ton, s, e) in enumerate(g):
            dur = e - s; m = (s + e) / 2 if p in VOG or dur < .10 else e - .045  # consoante longa quase sempre e pausa antes dela
            if p in "pbm": K += [(m - .022, (0, .1 * (j + 1 < len(g) and g[j + 1][0] in "Oou"), 0, 1, 0, 0, 0)), (m + .022, (0, .1 * (j + 1 < len(g) and g[j + 1][0] in "Oou"), 0, 1, 0, 0, 0))]
            elif p in FORMA:
                f = list(FORMA[p])
                if p in VOG:
                    q = E[int(s * 100):max(int(e * 100), int(s * 100) + 1)].max(); g_ = np.clip((q + 16) / 16, .35, 1) * np.clip(dur / .08, .55, 1) * (1.08 if ton else .82); f[0] *= g_; f[1] *= .6 + .4 * min(g_, 1); f[2] *= .7 + .3 * min(g_, 1)
                    if dur > .16: K.append((s + .05, tuple(f))); m = e - .06; f[0] *= .85
                elif j + 1 < len(g) and g[j + 1][0] in "Oou" and p not in "fv": f[1] = max(f[1], .4); f[2] *= .3  # o bico comeca na consoante
                K.append((m, tuple(f)))
        ant = b; K.append((b + .10, tuple(x * .25 if k < 3 else 0 for k, x in enumerate(K[-1][1]))))
        K.append((b + .26, N))
    K.sort(key=lambda x: x[0]); r = [(0., N)]
    for t, f in K:
        if t - r[-1][0] >= .018: r.append((t, f))
        elif f[3] > r[-1][1][3]: r[-1] = (max(t, r[-2][0] + .018) if len(r) > 1 else t, f)  # fechamento vence
    return [k for i, k in enumerate(r) if not (0 < i < len(r) - 1 and k[1] == N and r[i - 1][1] == N and r[i + 1][1] == N)]
def voz(d, sha, al, E):
    """voz.h: silabas fortes (acenos de cabeca, batida da mao) e piscadas, tirados do audio."""
    A = []; g_ = [(a, b, p, s, E[int(a * 100):int(b * 100) + 1].max()) for g in al for p, s, a, b in g if p in VOG and s]
    for a, b, p, s, e in sorted(g_, key=lambda x: -(x[4] + 40 * min(x[1] - x[0], .2))):
        if e > -6 and all(abs(a - q[0]) > .95 for q in A): A.append(((a + b) / 2, min(1, .45 + (e + 6) / 12 + 2 * (b - a - .08))))
    A.sort(); R = np.random.default_rng(7); fim = len(E) / 100; pa = [g[-1][3] + .06 for g in al]; B = []; t = 1.4
    while t < fim - .4:
        c = [x for x in pa if t - .5 < x < t + 1.1 and (not B or x - B[-1] > 1.1)]; x = c[0] if c else t; B.append(x); t = x + R.uniform(1.9, 4.6); 
        if R.random() < .12: B.append(x + .34)
    B = sorted(set(round(x, 3) for x in B if x < fim - .3)); L = lambda v: ", ".join(v)
    with open(d + "/src/film/voz.h", "w") as o: o.write(f"// GERADO por boca.py do audio {sha}. Silabas fortes {{s, forca 0..1}} e piscadas (s).\n#pragma once\nstruct Acento {{ float t, f; }};\nstatic const Acento ACENTOS[] = {{{L([f'{{{t:.2f}f, {max(q, .2):.2f}f}}' for t, q in A])}}};\nstatic const float PISCADAS[] = {{{L([f'{x:.2f}f' for x in B])}}};\n")
    print(f"{len(A)} silabas fortes, {len(B)} piscadas -> src/film/voz.h")
def main():
    d = os.path.abspath(sys.argv[1]); w = os.path.join(d, "trab"); os.makedirs(w, exist_ok=True); arq = [f for f in glob.glob(d + "/audio/fala.*")][0]; pj = w + "/palavras.json"; plano = json.load(open(d + "/plano.json"))
    x = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", arq, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]), np.int16).astype(np.float32) / 32768
    if "--so-tabela" not in sys.argv or not os.path.exists(pj):
        os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"; import mlx_whisper
        try: r = mlx_whisper.transcribe(x, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="pt", word_timestamps=True)
        except Exception as e:
            if "LocalEntryNotFound" not in type(e).__name__ and "offline" not in str(e).lower(): raise
            sys.exit("ERRO: o modelo mlx-community/whisper-large-v3-turbo nao esta nesta maquina e este script nao usa a rede. Com o OK do autor, baixe uma vez: hf download mlx-community/whisper-large-v3-turbo")
        with open(pj, "w") as f: f.write("[\n" + ",\n".join(json.dumps([round(float(q["start"]), 2), round(float(q["end"]), 2), q["word"].strip()], ensure_ascii=False) for s in r["segments"] for q in s["words"]) + "\n]\n")
    P = json.load(open(pj)); E, lo, hf = acustica(x); T = len(E); grupos = []
    for a, b, t in P:
        fs = fones(t, plano.get("pronuncia", {}))
        if not fs: continue
        if not grupos or a - grupos[-1][-1][1] > .14 or (a - grupos[-1][0][0] > 12 and a > grupos[-1][-1][1]): grupos.append([])
        grupos[-1].append((a, b, t, fs))
    al, pal = [], []
    for k, g in enumerate(grupos):
        ph = []
        for a, b, t, fs in g:
            W = np.array([DUR[classe(p)] * (1.45 if s else .8 if p in VOG else 1) for p, s in fs]); c = a + (np.cumsum(W) - W / 2) / W.sum() * (b - a); ph += [(p, s, q * 100, 9, u == len(fs) - 1) for u, ((p, s), q) in enumerate(zip(fs, c))]
        i0 = max(int(g[0][0] * 100) - 12, int(al[-1][-1][3] * 100) if al else 0); i1 = min(T, int(g[-1][1] * 100) + 45, int(grupos[k + 1][0][0] * 100) + 4 if k + 1 < len(grupos) else T); i1 = max(i1, i0 + 2 * len(ph) + 4)
        if i1 > T: i0, i1 = max(0, i0 - (i1 - T)), T
        r = alinha(ph, E, lo, hf, i0, i1); al.append([(p, s, a / 100, b / 100) for (p, s, *_), (a, b) in zip(ph, r)]); j = 0
        for a, b, t, fs in g: pal.append((r[j][0] / 100, r[j + len(fs) - 1][1] / 100, t)); j += len(fs)
    K = tabela(al, E); sha = hashlib.sha256(open(arq, "rb").read()).hexdigest()[:16]; f = d + "/src/film/fala.h"; s = open(f).read(); fim = s[s.index("inline void falar"):]
    num = lambda v: "0" if abs(v) < .005 else f"{v:.2f}f".replace("0.", ".", 1)
    with open(f, "w") as o: o.write(f"// AUDIO: {sha}\n// GERADO por boca.py a partir de trab/palavras.json. Cada linha e o instante em que a boca chega na forma.\n#pragma once\n#include \"assets/avatar.h\"\nstruct Boca {{ float t, mand, bico, larga, fecha, morde, lingua, dentes; }};\nstatic const Boca FALA[] = {{\n" + ",\n".join("  {" + f"{t:.3f}f, " + ", ".join(map(num, v)) + "}" for t, v in K) + ",\n  {99999, 0, 0, 0, 0, 0, 0, 0}};\n" + fim)
    voz(d, sha, al, E)
    json.dump({"palavras": pal, "sons": [list(p) for g in al for p in g]}, open(w + "/alinhado.json", "w"), ensure_ascii=False); print(f"{len(pal)} palavras, {sum(map(len, al))} sons, {len(K)} formas de boca -> {f}")
if __name__ == "__main__": main()
