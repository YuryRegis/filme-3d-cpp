"""Coreografia para falas longas: le trab/alinhado.json e src/film/voz.h (de boca.py) e grava src/film/coreografia.h.
uso: python3 coreografia.py PASTA      opcionais em PASTA/trab: tons.json [[s, "warmly"]] e gestos_fixos.json [[s, "ACENO"]] (gesto que chega nesse segundo)"""
import json, os, random, re, sys
TOM = {"relaxed": (.34, .06, 0), "conversational": (.36, .10, 0), "confident": (.27, .12, 0), "warmly": (.50, .20, 0), "curious": (.24, .42, 0), "chuckling": (.62, .30, 0), "serious": (.12, .05, .10)}  # sorriso, sobrancelha, franze
RUIM = re.compile(r"^(erro|falh\w*|problema\w*|incomoda|confuso|cuidado|risco)$")
def main():
    d = os.path.abspath(sys.argv[1]); w = d + "/trab/"; P = json.load(open(w + "alinhado.json"))["palavras"]; R = random.Random(11); le = lambda f: json.load(open(w + f)) if os.path.exists(w + f) else []
    A = [tuple(map(float, x)) for x in re.findall(r"\{([\d.]+)f, ([\d.]+)f\}", open(d + "/src/film/voz.h").read())]; fr = [[]]
    for p in P:
        if fr[-1] and p[0] - fr[-1][-1][1] > .9: fr.append([])
        fr[-1].append(p)
        if re.search(r"[.?!…]$", p[2]): fr.append([])
    fr = [f for f in fr if f]; fixos = [(t, g) for t, g in le("gestos_fixos.json")]; G = [(t, t + (.75 if g == "ACENO" else 1.4), g) for t, g in fixos]; livre = 0; ant = ""; roda = ["CONV_D", "ABRE", "LEVE_E", "CONV_E", "ABRE", "LEVE_D", "CONV_D", "LEVE_E", "ABRE", "CONV_E"]; k = 0
    for f in fr:
        a, b = f[0][0], f[-1][1]; perg = f[-1][2].endswith("?"); c = a + .25
        while c < b - .5:
            if c < livre: c = livre
            ac = [x for x in A if c <= x[0] <= min(b - .25, c + 3.2)]
            if not ac: break
            t = max(ac, key=lambda x: x[1] - .06 * (x[0] - c))[0]
            if any(abs(t - q) < 2.9 for q, _ in fixos): c = t + 1.5; continue
            if perg: g = "OMBROS" if R.random() < .45 and ant != "OMBROS" else "ABRE"
            else: g = roda[k % len(roda)]; k += 1
            if g == ant: g = roda[k % len(roda)]; k += 1
            solta = min(max(t + R.uniform(1.1, 2.6), min(b - .1, t + 1.2)), t + 3); solta = max(min(solta, b + .25), t + .9); G.append((t, solta, g)); ant = g; livre = solta + R.choice([1.9, 2.4, 3.2, 4.6]); c = livre  # as vezes os bracos descansam
    G.sort(); tons = le("tons.json"); H = []; i = 0; tom = (.32, .10, 0); base = {}
    for t, n in tons: base[t] = TOM.get(n, tom)
    for f in fr:
        a, b = f[0][0], f[-1][1]
        while i < len(tons) and tons[i][0] <= a + .15: tom = base[tons[i][0]]; i += 1
        s, so, fz = tom; s += R.uniform(-.06, .06)
        if f[-1][2].endswith("?"): so += .30
        if f[-1][2].endswith("!"): s += .12; so += .15
        if any(RUIM.match(re.sub(r"\W", "", p[2].lower())) for p in f): fz += .12; s *= .45
        pausa = a - H[-1][6] if H else 9
        if pausa > .55 and R.random() < .30: x = R.choice([-1, 1]) * R.uniform(.07, .11); H.append((a - pausa + .10, s, so, fz, x, R.uniform(.02, .06), a - .05))  # olha para o lado enquanto pensa
        H.append((max(a, .01), max(s, .05), min(so, .9), fz, 0, 0, b))
    L = [(0.0, *H[0][1:6])] + [x[:6] for x in H]; L.append((99999.0, *L[-1][1:])); n = lambda v: f"{v:.2f}f"; Lf = [L[0]]
    for x in L[1:]:
        if x[0] - Lf[-1][0] >= .3: Lf.append(x)
    with open(d + "/src/film/coreografia.h", "w") as o:
        o.write("// GERADO por coreografia.py. Gestos: {chega, solta, tipo}. Humor: {s, sorriso, sobrancelha, franze, olhar x, y}.\n#pragma once\nenum { ACENO, ABRE, CONV_D, CONV_E, LEVE_D, LEVE_E, OMBROS };\nstruct Gesto { float chega, solta; int tipo; };\nstatic const Gesto GESTOS[] = {" + ", ".join(f"{{{n(a)}, {n(b)}, {g}}}" for a, b, g in G) + "};\nstruct Humor { float t, sorriso, sobe, franze, olX, olY; };\nstatic const Humor HUMOR[] = {" + ", ".join("{" + ", ".join(map(n, x)) + "}" for x in Lf) + "};\n")
    ma = sum(b - a for a, b, _ in G); print(f"{len(fr)} frases, {len(G)} gestos (um a cada {P[-1][1] / len(G):.1f} s, maos no ar {100 * ma / P[-1][1]:.0f}% do tempo), {len(Lf)} humores"); import collections; print(dict(collections.Counter(g for *_, g in G))); print("menor intervalo entre gestos:", round(min(q[0] - p[1] for p, q in zip(G, G[1:])), 2))
if __name__ == "__main__": main()
