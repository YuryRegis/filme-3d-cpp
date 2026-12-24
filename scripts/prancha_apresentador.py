"""Prancha do estilo apresentador, chamada por filme.py storyboard: ficha ao lado do 3D, momentos, boca por som e transparencia."""
import glob, os, shutil, subprocess
from PIL import Image, ImageDraw, ImageFont
AVANCO = .035  # o mesmo de fala.h: a boca chega antes do som
def monta(R, p, lado):
    def F(s, b=False): return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", s, index=0 if b else 7)
    def rend(ts, nome, *x):
        o = f"{R}/render/sb_{nome}"; shutil.rmtree(o, ignore_errors=True); ts = [round(max(t, 0), 3) for t in ts]
        subprocess.run([f"{R}/build/filme", "--t", ",".join(map(str, ts)), "--out", o, *map(str, x)], check=True, stdout=subprocess.DEVNULL)
        return [Image.open(f"{o}/q{int(t * 1000 + .5):05d}.png").convert("RGBA") for t in ts]
    def sobre(q, f): b = Image.new("RGBA", q.size, f) if isinstance(f, str) else f.resize(q.size).convert("RGBA"); return Image.alpha_composite(b, q).convert("RGB")
    W, m = 2080, 40; im = Image.new("RGB", (W, 6000), "#12141a"); d = ImageDraw.Draw(im); INK, SUB, OR = "#f2f0ec", "#a5a9b3", "#ff8a1f"; fim = p["planos"][-1]["fim"]; y = 150
    d.text((m, 26), p["titulo"] + " · storyboard", font=F(50, True), fill=INK); d.text((m, 92), f"{fim:.1f} s · {lado}×{lado} · {p['fps']} quadros por segundo · WebM com fundo transparente".replace(".", ",", 1), font=F(26), fill=SUB)
    def tit(t):
        nonlocal y; d.rectangle((m, y + 4, m + 6, y + 34), fill=OR); d.text((m + 18, y), t, font=F(28, True), fill=INK); y += 52
    def linha(cel, col, gap):  # (imagem, titulo, texto, cor)
        nonlocal y; w = (W - 2 * m - (col - 1) * gap) // col; alt = w + (82 if any(c[2] for c in cel) else 48)
        for i, (q, a, b, c) in enumerate(cel): x, yy = m + i % col * (w + gap), y + i // col * alt; im.paste(q.resize((w, w), Image.LANCZOS), (x, yy)); d.text((x, yy + w + 6), a, font=F(24 if b else 21, bool(b)), fill=c); b and d.text((x, yy + w + 38), b, font=F(21), fill=SUB)
        y += -(-len(cel) // col) * alt + 14
    N = "#1b1e26"; perto = ("--size", 620, "--spp", 128, "--zoom", 2.33, "--cy", 1.65); fs = p.get("ficha") or []; arq = glob.glob(R + "/referencias/ficha.*")
    tit("Semelhança com a ficha" if arq and fs else "Personagem"); cel = []
    for f in fs if arq else []:
        a, b, c, e = f["recorte"]; l = min(c - a, e - b); a += (c - a - l) // 2; cel.append((Image.open(arq[0]).convert("RGB").crop((a, b, a + l, b + l)), "ficha · " + f["nome"], "", SUB))
    for q, n in ((rend([0], "f", "--neutro", *perto)[0], "neutro"), (rend([max(p["storyboard"], key=lambda x: "orri" in x.get("acao", "") + x["titulo"])["t"]], "h", *perto)[0], "sorriso"), (rend([0], "g", "--neutro", *perto, "--ang", -.62)[0], "3/4")): cel.append((sobre(q, N), "3D · " + n, "", OR))
    linha(cel, max(6, len(cel)), 12)
    M = p["storyboard"]; tit("Momentos e gestos"); q = rend([x["t"] for x in M], "m", "--size", 480, "--spp", 160); linha([(sobre(a, "#6d8299"), f"{x['t']:.1f} s · ".replace(".", ",") + x["titulo"], x["acao"], INK) for a, x in zip(q, M)], 4, 14)
    V = p.get("bocas") or []
    if V: tit("Boca em cada som"); q = rend([x["t"] - AVANCO for x in V], "v", "--size", 300, "--spp", 160, "--zoom", 3.6, "--cy", 1.60); linha([(sobre(a, N), x["som"], "", SUB) for a, x in zip(q, V)], 10, 8)
    tit("Transparência e degradê sobre fundos diferentes"); g = rend([M[len(M) // 2]["t"]], "t", "--size", 480, "--spp", 160)[0]; xad = Image.new("RGB", (480, 480), "#ffffff"); dx = ImageDraw.Draw(xad)
    [dx.rectangle((i * 20, j * 20, i * 20 + 19, j * 20 + 19), fill="#d4d6da") for i in range(24) for j in range(24) if (i + j) % 2]
    lar = Image.composite(Image.new("RGB", (480, 480), "#ff6a00"), Image.new("RGB", (480, 480), "#ffd9a8"), Image.linear_gradient("L").resize((480, 480)))
    linha([(sobre(g, f), t, "", SUB) for f, t in ((xad, "transparência"), ("#ffffff", "branco"), ("#0c0e13", "preto"), (lar, "laranja"))], 4, 14)
    s = R + "/render/storyboard.png"; im.crop((0, 0, W, y)).save(s); return s
