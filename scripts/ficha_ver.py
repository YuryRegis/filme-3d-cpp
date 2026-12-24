"""Imagens e conferencias do modulo ficha. Chamado por ficha.py, com o Python do modulo."""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
V = ["34frente", "frente", "perfil", "34costas", "costas"]; B = (24, 24, 30); j = os.path.join
def fonte(t):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, t)
    return ImageFont.load_default()
def vista(d, n, v, fundo=(200, 60, 160)):
    i = Image.open(j(d, "motor/fundacao/vistas", n, v + ".png")).convert("RGBA"); b = Image.new("RGBA", i.size, (*fundo, 255)); b.alpha_composite(i); return b.convert("RGB")
def lado(I, g=16):
    o = Image.new("RGB", (sum(i.width for i in I) + g * (len(I) + 1), max(i.height for i in I) + 40), B); x = g
    for i in I: o.paste(i, (x, 30)); x += i.width + g
    return o
def recorte(d, n):
    I = [vista(d, n, v) for v in V]; o = lado([i.resize((i.width * 3, i.height * 3), Image.LANCZOS) for i in I]); D = ImageDraw.Draw(o); x = 16
    for v, i in zip(V, I): D.text((x, 6), v, fill="white", font=fonte(18)); x += i.width * 3 + 16
    f = j(d, "saida/recorte.png"); o.save(f); print("abra", f, "- magenta e fundo: nenhum buraco na figura, nenhuma sobra fora dela")
def grade(d, n, v, *r):
    r = list(r); k = r.index("--zoom"); z = int(r[k + 1]); q = [int(x) for x in r[:k]]
    im = Image.open(j(d, "motor/fundacao/pranchas", n + "RefAnime.png")).convert("RGB") if v == "prancha" else vista(d, n, v, (90, 90, 130)); x0, y0, x1, y1 = q if len(q) == 4 else (0, 0, *im.size); x1, y1 = min(x1, im.width), min(y1, im.height)
    z = z or max(1, min(16, int(1500 / max(x1 - x0, y1 - y0)))); p = 5 if z >= 8 else 10 if z >= 4 else 50; c = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * z, (y1 - y0) * z), Image.LANCZOS); o = Image.new("RGB", (c.width + 40, c.height + 22), B); o.paste(c, (40, 22)); D = ImageDraw.Draw(o, "RGBA"); f = fonte(13)
    for x in range(-(-x0 // p) * p, x1 + 1, p): X = 40 + (x - x0) * z; D.line([(X, 22), (X, o.height)], fill=(0, 255, 255, 150 if x % (2 * p) == 0 else 70)); (x % (2 * p) == 0 or z >= 8) and D.text((X - 8, 4), str(x), fill="yellow", font=f)
    for y in range(-(-y0 // p) * p, y1 + 1, p): Y = 22 + (y - y0) * z; D.line([(40, Y), (o.width, Y)], fill=(0, 255, 255, 150 if y % (2 * p) == 0 else 70)); (y % (2 * p) == 0 or z >= 8) and D.text((6, Y - 7), str(y), fill="yellow", font=f)
    f = j(d, "saida", f"grade_{v}" + ("_" + "_".join(map(str, q)) if q else "") + ".png"); o.save(f); print("abra", f, f"({im.width}x{im.height} px, ampliada {z}x)")
TIPOS = "cabeca orelha cabelo_curto cabelo_longo cabelo_preso tranca laco_tranca laco_topo pescoco tronco casaco por_dentro faixa saia calca bolso botoes manga braco perna meia tenis boneca".split()
def conferir(d, n):
    L = json.load(open(j(d, "leitura.json"))); E, A = [], []; P = [p[0] for p in L["pecas"]]; T = {p[0]: p[1] for p in L["pecas"]}
    for p in L["pecas"]:
        if p[1] not in TIPOS: E.append(f"{p[0]}: tipo '{p[1]}' nao existe. Tipos: {' '.join(TIPOS)}")
        if p[1] in ("faixa", "bolso", "por_dentro", "botoes") and (len(p) < 3 or p[2] not in P): E.append(f"{p[0]}: tipo {p[1]} precisa da peca de base como terceiro item")
    for p in P:
        if p[-2:] == "_e" and p[:-2] + "_d" not in P or p[-2:] == "_d" and p[:-2] + "_e" not in P: E.append(f"{p}: falta o par do outro lado")
        w = [v for v in V if p in L["sementes"].get(v, {})]
        if not w: E.append(f"{p}: sem ponto em nenhuma vista")
        elif len(w) < 2: A.append(f"{p}: so marcada em {w[0]}; a profundidade vira chute")
    for q, m in (("pele_cabeca", "cabeca"), ("pescoco", "pescoco")):
        if T.get(q) != m: E.append(f"falta a peca '{q}' do tipo {m}")
    for q in ("orelha_e", "orelha_d", "braco_e", "braco_d"):
        if q not in P: E.append(f"falta a peca '{q}'")
    if not any(t in ("tronco", "casaco") for t in T.values()): E.append("falta uma peca do tipo tronco ou casaco")
    if not any(t in ("tenis", "boneca") for t in T.values()): E.append("falta o calcado (tenis ou boneca)")
    if not any(t.startswith("cabelo") for t in T.values()): E.append("falta o cabelo: careca ou cabeca coberta ainda nao tem molde")
    S = {}; tam = {}
    for v in V:
        a = np.asarray(Image.open(j(d, "motor/fundacao/vistas", n, v + ".png")))[..., 3] > 0; H, W = a.shape; tam[v] = (W, H); S[v] = a
        for p, tr in L["sementes"].get(v, {}).items():
            if p not in P: E.append(f"sementes de {v}: '{p}' nao esta em pecas"); continue
            for t in tr:
                for q in t:
                    x, y = int(q[0]), int(q[1])
                    if not (0 <= x < W and 0 <= y < H): E.append(f"{v}/{p}: ponto {q} fora da vista ({W}x{H})")
                    elif not a[y, x]: A.append(f"{v}/{p}: ponto {q} cai no fundo")
    R = L.get("rosto") or {}
    for k in ("olho", "sobr", "boca", "nariz1"):
        if k not in R: E.append(f"rosto.{k} nao foi lido")
    for k in ("frente_e", "frente_d", "34frente_e", "34frente_d", "perfil"):
        for c in ("olho", "sobr"):
            if c in R and k not in R[c]: E.append(f"rosto.{c}.{k} nao foi lido")
        q = R.get("olho", {}).get(k)
        if q and (len(q) != 4 or q[0] >= q[1] or q[2] >= q[3]): E.append(f"rosto.olho.{k}: use [x esquerda, x direita, y topo, y base]")
        if len(R.get("sobr", {}).get(k, [0] * 5)) != 5: E.append(f"rosto.sobr.{k}: sao 5 pontos, da ponta de dentro para a de fora")
    for v in V:
        if v not in R.get("queixo", {}): E.append(f"rosto.queixo.{v} nao foi lido")
    for v in ("frente", "34frente", "perfil"):
        if "boca" in R and len(R["boca"].get(v, [])) != 5: E.append(f"rosto.boca.{v}: sao 5 pontos, da esquerda para a direita")
        if "nariz1" in R and v not in R["nariz1"]: E.append(f"rosto.nariz1.{v} nao foi lido")
    mc = [t for t in P if T[t] == "manga"]
    if L.get("maos") and not mc: E.append("maos exige manga comprida; com braco a mostra, use null (a mao sai do molde do braco)")
    if L.get("oculos"):
        for k in ("traco", "aro", "ponte", "haste", "saliente"):
            if k not in L["oculos"]: E.append(f"oculos.{k} nao foi lido")
    if L.get("maos") and not L.get("oculos"): E.append("maos com molde proprio ainda depende dos oculos; sem oculos, use null")
    for m in L.get("sem_molde", []): A.append(f"sem molde: {m} (vai so pintado; diga isso ao autor)")
    print("pontos marcados:", " ".join(f"{v} {sum(len(t) for tr in L['sementes'].get(v, {}).values() for t in tr)}" for v in V))
    for m in dict.fromkeys(A): print("aviso ", m)
    if E: print("\n".join("ERRO   " + m for m in dict.fromkeys(E))); sys.exit(1)
    sys.path.insert(0, j(d, "motor/piloto/geometria")); import semeia as sm; r = np.random.default_rng(5); C = (r.random((len(P), 3)) * 190 + 60).astype(np.uint8); I = []; z = 4; f = fonte(13)
    for v in V:
        a = sm.prepara(n, v); M = sm.segmenta(a, L["sementes"][v], P); o = np.where((M >= 0)[..., None], C[M], 30).astype(np.uint8); m = Image.fromarray(o).resize((tam[v][0] * z, tam[v][1] * z), 0); e = vista(d, n, v, (60, 60, 80)).resize(m.size, Image.LANCZOS); X = ImageDraw.Draw(e)
        for p, tr in L["sementes"][v].items():
            c = tuple(int(x) for x in C[P.index(p)])
            for t in tr: q = [(x * z, y * z) for x, y in t]; len(q) > 1 and X.line(q, fill=c, width=3); [X.ellipse([x - 4, y - 4, x + 4, y + 4], fill=c, outline="white") for x, y in q]
        def risca(q, cor, fecha=False): q = [(x * z, y * z) for x, y in q]; X.line(q + (q[:1] if fecha else []), fill=cor, width=2)
        for k, q in R["olho"].items():
            if k.rsplit("_", 1)[0] == v or k == v: risca([(q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3])], "cyan", True)
        for k, q in R["sobr"].items():
            if k.rsplit("_", 1)[0] == v or k == v: risca(q, "lime")
        if v in R["boca"]: risca(R["boca"][v], "red")
        for x, y, w, h in (L["oculos"]["aro"].get(v, {}).values() if L.get("oculos") else []): X.ellipse([(x - w) * z, (y - h) * z, (x + w) * z, (y + h) * z], outline="yellow", width=2)
        D = ImageDraw.Draw(m)
        for i, p in enumerate(P):
            y, x = np.where(M == i)
            if len(y) > 25: D.text((np.median(x) * z, np.median(y) * z), p, fill="white", font=f, anchor="mm", stroke_width=2, stroke_fill="black")
        I += [e, m]
    o = Image.new("RGB", (max(lado(I[a:b]).width for a, b in ((0, 6), (6, 10))), 2 * (300 * z + 40)), B); o.paste(lado(I[:6]), (0, 0)); o.paste(lado(I[6:]), (0, 300 * z + 40)); f = j(d, "saida/mapa.png"); o.save(f); print("abra", f, "- marcas sobre a ficha e, ao lado, a peca que cada pixel ganhou")
def entrega(d, n):
    t = j(d, "motor/piloto/aparencia/saida/tex/baixo"); s = j(d, "saida"); N = json.load(open(j(t, "notas.json"))); T = []
    for m, r in (("chaves", "pintura por angulo"), ("unica", "pintura unica")): q = {v: N[m][v]["visual"] for v in V}; T.append(f"{r:<20}" + "".join(f"{v} {x:5.1f}  " for v, x in q.items()) + f"| media {np.mean(list(q.values())):.1f}  pior {min(q.values()):.1f}")
    open(j(s, "notas.txt"), "w").write("Semelhanca com a ficha, 0 a 100 (as duas linhas valem juntas: a primeira tem uma pintura por vista)\n" + "\n".join(T) + "\n")
    Image.open(j(t, "folha.png")).save(j(s, n + "_vistas.png")); Image.open(j(t, "close960_chaves.png")).save(j(s, n + "_rosto.png")); q = j(s, "tmp_giro"); os.makedirs(q, exist_ok=True)
    for i in range(72): a = Image.open(j(t, f"giro_chaves/yaw_{i * 5:03d}.png")).convert("RGBA"); a = a.resize((a.width * 2 // 2 * 2, a.height * 2 // 2 * 2), Image.LANCZOS); b = Image.new("RGBA", a.size, (*B, 255)); b.alpha_composite(a); b.convert("RGB").save(j(q, f"{i:03d}.png"))
    print("\n".join(T))
if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
