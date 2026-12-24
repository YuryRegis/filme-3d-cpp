#!/usr/bin/env python3
"""Linha de comando da skill filme-3d-cpp. Rode sem argumentos para ver os comandos."""
import argparse, glob, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MOTOR = os.path.join(SK, "assets", "motor")
LADO = {"480": 480, "720": 720, "1080": 1080, "2k": 1440, "4k": 2160}
FORMATOS = ("16:9", "2.39:1", "9:16", "1:1")
def morre(m): sys.exit("ERRO: " + m)
def ap(p): return p["estilo"] == "apresentador"
def fala(d):
    f = [x for x in sorted(glob.glob(os.path.join(d, "audio/fala.*"))) if x.rsplit(".", 1)[1] in ("mp3", "wav", "m4a", "aac", "ogg", "flac")]
    if len(f) != 1: morre("o estilo apresentador precisa de um unico audio/fala.mp3 (ou .wav, .m4a) no projeto")
    return f[0]
def impressao(f): return hashlib.sha256(open(f, "rb").read()).hexdigest()[:16]
def confere_fala(d):
    m = re.search(r"AUDIO: (\w+)", open(os.path.join(d, "src/film/fala.h")).read()); v = impressao(fala(d))
    if not m or m[1] != v: morre(f"src/film/fala.h foi escrita para outro audio. Refaca a tabela da boca e os gestos para este (veja 'filme.py fala') e ponha na primeira linha: // AUDIO: {v}")
def par(x): return int(x / 2 + .5) * 2
def res_norm(r):
    r = str(r).lower().strip().rstrip("p")
    if r not in LADO: morre(f"resolucao '{r}' desconhecida. Use 480, 720, 1080, 2K ou 4K.")
    return r
def dims(res, fmt):
    s = LADO[res_norm(res)]
    if fmt == "1:1": return s, s
    w = par(s * 16 / 9)
    return {"16:9": (w, s), "9:16": (s, w), "2.39:1": (w, par(w * 804 / 1920))}[fmt]
def cabe(p, lado_maior):
    w, h = dims(p["resolucao"] or "720", p["formato"]); k = lado_maior / max(w, h); return par(w * k), par(h * k)
def ler(d):
    f = os.path.join(d, "plano.json")
    if not os.path.exists(f): morre(f"{f} nao existe. Crie o projeto com: filme.py novo PASTA --estilo ...")
    try: p = json.load(open(f))
    except ValueError as e: morre(f"plano.json invalido: {e}")
    ps = p["planos"]
    if not ps or ps[0]["ini"] != 0: morre("o primeiro plano precisa comecar em 0")
    for a, b in zip(ps, ps[1:]):
        if abs(a["fim"] - b["ini"]) > 1e-6: morre(f"buraco ou sobreposicao entre os planos {a['n']} e {b['n']}")
    for a in ps:
        if a["fim"] <= a["ini"]: morre(f"plano {a['n']} com duracao zero ou negativa")
        for k in ("ini", "fim"):
            if abs(a[k] * p["fps"] - round(a[k] * p["fps"])) > 1e-3: morre(f"plano {a['n']}: {k}={a[k]} nao cai num quadro inteiro a {p['fps']} fps")
    return p
def salvar(d, p): json.dump(p, open(os.path.join(d, "plano.json"), "w"), ensure_ascii=False, indent=2)
def faixa(p, a): return round(a["ini"] * p["fps"]), round(a["fim"] * p["fps"]) - 1
def total(p): return round(p["planos"][-1]["fim"] * p["fps"])
def versao(d, p):
    """Impressao digital de tudo que muda a imagem. Resolucao e amostras ficam de fora: nao mudam o que foi aprovado."""
    h = hashlib.sha256(json.dumps([p["fps"], p["formato"], [[a["n"], a["ini"], a["fim"]] for a in p["planos"]]]).encode())
    for r in ("src/engine", "src/assets", "src/film") + (("assets", "audio") if ap(p) else ()):
        for f in sorted(glob.glob(os.path.join(d, r, "*"))):
            if os.path.isfile(f) and not f.endswith("tempo.h"): h.update(os.path.basename(f).encode()); h.update(open(f, "rb").read())
    return h.hexdigest()[:16]
def roda(c, **k):
    r = subprocess.run(c, **k)
    if r.returncode: morre("falhou: " + " ".join(map(str, c))[:200])
    return r
def compilar(d, p, alvo=None):
    w, h = dims("1080", p["formato"]); ini = [a["ini"] for a in p["planos"]] + [p["planos"][-1]["fim"]]; f = os.path.join(d, "src/film/tempo.h")
    t = ("// GERADO de plano.json. Nao editar.\n#pragma once\n" f"static const float FILME_FPS = {p['fps']}, FILME_DUR = {ini[-1]}, FILME_ASP = {w}.f / {h}.f;\n" f"static const int PLANO_N = {len(p['planos'])};\nstatic const float PLANO_INI[PLANO_N + 1] = {{{', '.join(map(str, ini))}}};\n")
    if not os.path.exists(f) or open(f).read() != t: open(f, "w").write(t)
    roda(["./compilar.sh"] + ([alvo] if alvo else []), cwd=d)
def render(d, args, w, h, spp, out, log=None):
    c = ["caffeinate", "-i", os.path.join(d, "build/filme")] + args + ["--w", str(w), "--h", str(h), "--spp", str(spp), "--out", out]
    r = subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); tempos = []; resto = []
    for l in r.stdout:
        m = re.match(r"q(\d+) t \S+ s (\S+)", l)
        if m: tempos.append(float(m[2]))
        else: resto.append(l)
        if log: log.write(l); log.flush()
    if r.wait(): morre("render parou:\n" + "".join(resto)[-3000:])
    return tempos
def folha(fs, out, col, lado=640):
    n = len(fs); lst = out + ".txt"; open(lst, "w").write("".join(f"file '{f}'\nduration 1\n" for f in fs))
    roda(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"scale={lado}:-2,tile={col}x{-(-n // col)}:padding=6", "-frames:v", "1", "-update", "1", out]); os.remove(lst)
# ---------------------------------------------------------------- comandos
def c_doctor(a):
    ok = True
    def v(nome, bom, ajuda):
        nonlocal ok; ok &= bool(bom); print(("ok     " if bom else "FALTA  ") + nome + ("" if bom else " -> " + ajuda))
    v("macOS com Apple Silicon", sys.platform == "darwin" and os.uname().machine == "arm64", "o motor usa Metal; nao roda em Linux ou Windows")
    v("clang++", shutil.which("clang++"), "ferramentas de linha de comando do Xcode (peca OK antes de instalar)")
    v("ffmpeg", shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg (peca OK antes de instalar)")
    try: import PIL; pil = True
    except ImportError: pil = False
    v("Pillow", pil, "biblioteca Python Pillow (peca OK antes de instalar)")
    def op(nome, mod, uso):  # opcional: avisa, sem reprovar a maquina
        tem = importlib.util.find_spec(mod) is not None; print(("ok     " if tem else "aviso  ") + nome + ("" if tem else f" ausente neste Python ({sys.executable}) -> so faz falta para {uso} (peca OK antes de instalar)"))
    op("numpy", "numpy", "fala longa (boca.py) e apresentador sobre outro video (sobrepor.py sincronia)")
    op("mlx_whisper", "mlx_whisper", "transcrever a fala longa (boca.py)")
    g = shutil.disk_usage(os.getcwd()).free / 1e9; v(f"disco livre: {g:.0f} GB", g > 10, "menos de 10 GB livres"); sys.exit(not ok)
def c_novo(a):
    d = a.dir
    if os.path.exists(d) and os.listdir(d): morre(f"{d} ja existe e nao esta vazia")
    if a.resolucao is None and a.auto: a.resolucao = "720"; print("--auto sem resolucao: assumi 720p")
    if a.resolucao is None: morre("falta a resolucao final. Pergunte ao autor (480, 720, 1080, 2K ou 4K) ou use --auto.")
    if a.estilo == "apresentador": return novo_ap(a, res_norm(a.resolucao))
    if a.audio: morre("--audio so vale no estilo apresentador")
    a.formato = a.formato or "16:9"; r = res_norm(a.resolucao); shutil.copytree(os.path.join(MOTOR, "comum"), d); shutil.copytree(os.path.join(MOTOR, a.estilo, "engine"), os.path.join(d, "src/engine")); shutil.copytree(os.path.join(MOTOR, a.estilo, "assets"), os.path.join(d, "src/assets"), dirs_exist_ok=True)
    for x in ("referencias", "audio", "render"): os.makedirs(os.path.join(d, x), exist_ok=True)
    shutil.copy(os.path.join(SK, "assets/ROTEIRO.modelo.md"), os.path.join(d, "ROTEIRO.md")); am = 32 if a.estilo == "desenho" else 48
    salvar(d, {"titulo": a.titulo or os.path.basename(os.path.abspath(d)), "estilo": a.estilo, "resolucao": r, "formato": a.formato, "fps": 24, "auto": a.auto,
      "planos": [{"n": "1", "ini": 0, "fim": 2, "amostras": am}, {"n": "2", "ini": 2, "fim": 4, "amostras": am}],
      "storyboard": [{"t": .5, "plano": "1", "titulo": "Exemplo", "acao": "Troque pelos momentos do roteiro.", "som": "Piano"}, {"t": 1.4, "plano": "1", "titulo": "Pulo", "acao": "O personagem salta.", "som": "Piano"}, {"t": 3.1, "plano": "2", "titulo": "Piscada", "acao": "Close no rosto.", "som": "Sino"}],
      "elementos": [], "paleta": []})
    w, h = dims(r, a.formato); print(f"projeto criado em {os.path.abspath(d)} · {a.estilo} · {w}x{h}" + (" · auto" if a.auto else ""))
def novo_ap(a, r):
    d = a.dir
    if not a.audio or not os.path.isfile(a.audio): morre("o estilo apresentador precisa de --audio com a fala gravada")
    if a.formato not in (None, "1:1"): morre("o apresentador sai em 1:1: a camera e os gestos foram feitos para o quadrado")
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.audio], text=True)); n = int(-(-dur * 30 // 1)); shutil.copytree(os.path.join(MOTOR, "apresentador"), d)
    for x in ("audio", "render"): os.makedirs(os.path.join(d, x), exist_ok=True)
    shutil.copy(a.audio, os.path.join(d, "audio/fala" + os.path.splitext(a.audio)[1].lower())); m = os.path.join(d, "plano.modelo.json"); extra = json.load(open(m)); os.remove(m); fim = round(n / 30, 6)
    if impressao(a.audio) not in open(os.path.join(d, "src/film/fala.h")).readline(): extra["storyboard"] = []; extra["bocas"] = []  # os momentos do modelo sao do audio de exemplo
    salvar(d, {"titulo": a.titulo or "Apresentador", "estilo": "apresentador", "resolucao": r, "formato": "1:1", "fps": 30, "auto": a.auto, "planos": [{"n": "1", "ini": 0, "fim": fim, "amostras": 256}], **extra}); print(f"projeto criado em {os.path.abspath(d)} · apresentador · {dims(r, '1:1')[0]}x{dims(r, '1:1')[1]} · {dur:.2f} s de fala" + (" · auto" if a.auto else ""))
def c_fala(a):
    """Folha para marcar os sons: espectro e onda, 1 s por linha, e o volume a cada 20 ms."""
    p = ler(a.dir); f = fala(a.dir); n = int(-(-p["planos"][-1]["fim"] // 1)); o = os.path.join(a.dir, "render/fala"); os.makedirs(o, exist_ok=True); ls = []
    for i in range(n):
        s = f"{o}/{i:03d}.png"; ls.append(s); roda(["ffmpeg", "-v", "error", "-y", "-i", f, "-filter_complex", f"[0]aresample=16000,aformat=channel_layouts=mono,atrim={i}:{i + 1},asetpts=PTS-STARTPTS,apad=whole_dur=1,asplit[a][b];[a]showspectrumpic=s=1600x220:legend=0:scale=log:stop=6000[e];[b]showwavespic=s=1600x70[w];[e][w]vstack", "-frames:v", "1", s])
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1680, 330 * n), "#12141a"); d = ImageDraw.Draw(im); F = ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", 20)
    for i, s in enumerate(ls):
        im.paste(Image.open(s).convert("RGB"), (40, 330 * i + 30))
        for k in range(21): x = 40 + k * 80; d.line((x, 330 * i + 26, x, 330 * i + 320), fill="#ff8a1f" if k % 2 == 0 else "#5a4630"); k % 2 == 0 and d.text((x - 16, 330 * i + 2), f"{i + k / 20:.1f}", font=F, fill="#f2f0ec")
    im.save(o + ".png"); print(f"{o}.png · 1 s por linha, risco forte a cada 0,1 s\nimpressao do audio para fala.h: {impressao(f)}")
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]); import array, math; v = array.array("h", raw); e = [math.sqrt(sum(x * x for x in v[i:i + 160]) / 160) for i in range(0, len(v) - 159, 160)]; pico = max(e) or 1; lig = None
    for i, x in enumerate(e + [0]):
        on = x > pico * .04
        if on and lig is None: lig = i
        if not on and lig is not None and all(y <= pico * .04 for y in (e + [0] * 9)[i:i + 8]): print(f"  voz de {lig * .02:.2f} a {i * .02:.2f} s"); lig = None
def c_quadros(a):
    p = ler(a.dir); compilar(a.dir, p); o = os.path.join(a.dir, "render", a.nome); shutil.rmtree(o, ignore_errors=True); w, h = cabe(p, a.lado); t = render(a.dir, ["--t", a.t], w, h, a.amostras, o)
    fs = sorted(glob.glob(o + "/q*.png")); s = os.path.join(a.dir, "render", a.nome + ".png"); folha(fs, s, a.colunas or min(4, len(fs)), 960 if len(fs) < 3 else 640); print(f"{s} · {len(fs)} quadros {w}x{h} · {sum(t):.1f} s")
def c_storyboard(a):
    p = ler(a.dir)
    if ap(p):
        if any(not 0 <= x["t"] < p["planos"][-1]["fim"] for x in p["storyboard"] + p["bocas"]) or not p["storyboard"]: morre("plano.json: 'storyboard' vazio ou com momento fora da fala")
        confere_fala(a.dir); compilar(a.dir, p); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import prancha_apresentador; v = versao(a.dir, p); print(prancha_apresentador.monta(a.dir, p, _resolucao(p)[0]))
        json.dump({"versao": v, "quando": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(a.dir, "render/storyboard.json"), "w")); print("Modo auto: revise a prancha voce mesmo antes do final." if p["auto"] else "PARE AQUI: mostre a prancha ao autor e espere o OK no chat antes de 'aprovar'."); return
    from PIL import Image, ImageDraw, ImageFont
    sb = sorted(p["storyboard"], key=lambda x: x["t"]); fim = p["planos"][-1]["fim"]
    if not sb: morre("plano.json sem momentos em 'storyboard'")
    for x in sb:
        if not 0 <= x["t"] < fim: morre(f"momento {x['t']} s fora do filme (0 a {fim} s)")
        if any(a_["n"] == str(x["plano"]).rstrip("ABCDEFGH") and not a_["ini"] <= x["t"] < a_["fim"] for a_ in p["planos"]): morre(f"o momento {x['t']} s nao pertence ao plano {x['plano']}")
    faltam = [q["n"] for q in p["planos"] if not any(q["ini"] <= x["t"] < q["fim"] for x in sb)]
    if faltam: morre("planos sem nenhum momento no storyboard: " + ", ".join(faltam))
    compilar(a.dir, p); v = versao(a.dir, p); o = os.path.join(a.dir, "render/storyboard_q"); shutil.rmtree(o, ignore_errors=True); w, h = cabe(p, 960); render(a.dir, ["--t", ",".join(str(x["t"]) for x in sb)], w, h, 32 if p["estilo"] == "desenho" else 48, o)
    fs = [os.path.join(o, "q%05d.png" % int(x["t"] * p["fps"] + .5)) for x in sb]; AV = "/System/Library/Fonts/Avenir Next.ttc"; F = lambda s, b=False: ImageFont.truetype(AV, s, index=0 if b else 5)
    BG, INK, SUB, OR = "#FBF3E6", "#2B2330", "#6B5D68", "#C8501A"; C = 3 if w >= h else 4; CW = w if w >= h else 540; CH = round(CW * h / w); G, M = 40, 60; W = 2 * M + C * CW + (C - 1) * G; tmp = ImageDraw.Draw(Image.new("RGB", (9, 9)))
    def quebra(t, f, larg):
        L, l = [], ""
        for x in str(t).split():
            if l and tmp.textlength(l + " " + x, font=f) > larg: L.append(l); l = x
            else: l = (l + " " + x).strip()
        return L + ([l] if l else [])
    cards = [(f, x, quebra(x["titulo"], F(30, True), CW - 230), quebra(x["acao"], F(26), CW), quebra("Som: " + x["som"], F(24), CW) if x.get("som") else []) for f, x in zip(fs, sb)]
    alt = lambda k: CH + 22 + 40 * max(1, len(k[2])) + 35 * len(k[3]) + 32 * len(k[4]) + 34; linhas = [cards[i:i + C] for i in range(0, len(cards), C)]; el = p.get("elementos") or []; pal = p.get("paleta") or []
    H = 210 + sum(max(map(alt, l)) for l in linhas) + (90 + -(-len(el) // C) * (CH + 60) if el else 0) + (260 if pal else 0) + 20; im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); rw, rh = dims(p["resolucao"], p["formato"])
    d.text((M, 40), p["titulo"] + " · storyboard", font=F(54, True), fill=INK); d.text((M, 114), f"{p['estilo'].capitalize()} · {fim:g} s · {len(p['planos'])} planos · final em {rw}x{rh} · quadros reais do motor", font=F(28), fill=SUB); d.rectangle((M, 168, W - M, 171), fill=OR); y = 200
    for l in linhas:
        for i, (f, x, ti, ac, so) in enumerate(l):
            X, Y = M + i * (CW + G), y; im.paste(Image.open(f).convert("RGB").resize((CW, CH), Image.LANCZOS), (X, Y)); d.rectangle((X, Y, X + CW - 1, Y + CH - 1), outline=INK, width=2); Y += CH + 12; n = str(x["plano"]); lw = d.textlength(n, font=F(28, True)) + 26
            d.rounded_rectangle((X, Y, X + lw, Y + 40), 8, fill=OR); d.text((X + 13, Y), n, font=F(28, True), fill="white"); ts = f"{x['t']:g} s".replace(".", ","); d.text((X + CW - d.textlength(ts, font=F(26)), Y + 2), ts, font=F(26), fill=SUB)
            for q in ti: d.text((X + lw + 14, Y - 1), q, font=F(30, True), fill=INK); Y += 40
            Y += 8
            for q in ac: d.text((X, Y), q, font=F(26), fill=INK); Y += 35
            for q in so: d.text((X, Y), q, font=F(24), fill=SUB); Y += 32
        y += max(map(alt, l))
    if el:
        d.text((M, y), "Personagens, objetos e cenário", font=F(40, True), fill=OR); y += 70
        for i, e in enumerate(el):
            X, Y = M + i % C * (CW + G), y + i // C * (CH + 60); q = Image.open(os.path.join(a.dir, e["imagem"])).convert("RGB"); q.thumbnail((CW, CH), Image.LANCZOS); im.paste(q, (X + (CW - q.width) // 2, Y + (CH - q.height) // 2)); d.rectangle((X, Y, X + CW - 1, Y + CH - 1), outline=INK, width=2); d.text((X, Y + CH + 8), e["legenda"], font=F(26), fill=INK)
        y += -(-len(el) // C) * (CH + 60) + 20
    if pal:
        d.text((M, y), "Paleta", font=F(40, True), fill=OR); y += 64; pw = min(260, (W - 2 * M) // len(pal) - 20)
        for i, e in enumerate(pal): X = M + i * (pw + 20); d.rounded_rectangle((X, y, X + pw, y + 86), 10, fill=e["cor"], outline=INK, width=2); d.text((X, y + 94), e["nome"], font=F(22), fill=INK)
    s = os.path.join(a.dir, "render/storyboard.png"); im.save(s); json.dump({"versao": v, "quando": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(a.dir, "render/storyboard.json"), "w")); print(s)
    print("Modo auto: revise a prancha voce mesmo antes do final." if p["auto"] else "PARE AQUI: mostre a prancha ao autor e espere o OK no chat antes de 'aprovar'.")
def _sb(d):
    f = os.path.join(d, "render/storyboard.json"); return json.load(open(f)) if os.path.exists(f) else None
def c_aprovar(a):
    p = ler(a.dir); sb = _sb(a.dir); v = versao(a.dir, p)
    if not sb: morre("nao ha storyboard. Gere com 'storyboard' e mostre ao autor.")
    if len(a.palavras.strip()) < 2: morre("--palavras precisa ser o que o autor escreveu no chat")
    if sb["versao"] != v and not a.ajustes: morre("a cena mudou depois do storyboard. Gere um novo e mostre, ou, se as mudancas sao so as que o autor pediu ao aprovar, liste em --ajustes.")
    json.dump({"modo": "humano", "palavras": a.palavras, "ajustes": a.ajustes, "versao": v, "quando": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(a.dir, "aprovacao.json"), "w"), ensure_ascii=False, indent=2); print("aprovacao registrada")
def portao(d, p):
    v = versao(d, p); sb = _sb(d); f = os.path.join(d, "aprovacao.json")
    if p["auto"]:
        if not sb or sb["versao"] != v: morre("mesmo no modo auto, gere o storyboard da versao atual e revise antes do final.")
        json.dump({"modo": "auto", "versao": v, "quando": time.strftime("%Y-%m-%d %H:%M")}, open(f, "w"), indent=2); return v
    if not os.path.exists(f): morre("storyboard ainda nao aprovado pelo autor. Mostre render/storyboard.png, espere o OK e rode 'aprovar'.")
    ap = json.load(open(f))
    if ap.get("modo") != "humano": morre("a aprovacao registrada e do modo auto, que foi desligado. Peca o OK do autor.")
    if ap["versao"] != v: morre("a cena mudou depois da aprovacao. Mostre um storyboard novo, ou rode 'aprovar' com --ajustes se o autor ja autorizou essas mudancas.")
    return v
def _resolucao(p):
    if not p.get("resolucao"): morre("falta 'resolucao' em plano.json. Pergunte ao autor.")
    return dims(p["resolucao"], p["formato"])
def c_estimar(a):
    p = ler(a.dir); w, h = _resolucao(p); compilar(a.dir, p); o = os.path.join(a.dir, "render/_medida"); tot = 0; print(f"{w}x{h}, um quadro no meio de cada plano:")
    for q in p["planos"]:
        shutil.rmtree(o, ignore_errors=True); m = (q["ini"] + q["fim"]) / 2; t = render(a.dir, ["--t", f"{m},{m + 1 / p['fps']}"], w, h, q["amostras"], o)[-1]; n = faixa(p, q)[1] - faixa(p, q)[0] + 1; tot += t * n; print(f"  plano {q['n']}: {t:.2f} s x {n} quadros = {t * n / 60:.1f} min ({q['amostras']} amostras)")
    shutil.rmtree(o, ignore_errors=True); print(f"TOTAL: cerca de {tot / 60:.0f} min ({tot / 3600:.1f} h) para {total(p)} quadros" if tot > 90 else f"TOTAL: cerca de {tot:.0f} s para {total(p)} quadros")
def trilha(d, p):
    compilar(d, p, "trilha"); s = os.path.join(d, "audio/trilha.wav"); roda([os.path.join(d, "build/trilha"), s]); return s
def montar(d, p, pasta, out, crf):
    fs = glob.glob(pasta + "/q*.png")
    if len(fs) != total(p): morre(f"{len(fs)} quadros em {pasta}, esperava {total(p)}")
    if ap(p): roda(["ffmpeg", "-v", "error", "-y", "-framerate", str(p["fps"]), "-i", pasta + "/q%05d.png", "-i", fala(d), "-map", "0:v", "-map", "1:a", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(crf), "-b:v", "0", "-auto-alt-ref", "0", "-row-mt", "1", "-cpu-used", "2", "-c:a", "libopus", "-b:a", "160k", out]); print(out); return
    roda(["ffmpeg", "-v", "error", "-y", "-framerate", str(p["fps"]), "-i", pasta + "/q%05d.png", "-i", trilha(d, p), "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-t", str(p["planos"][-1]["fim"]), "-movflags", "+faststart", out]); print(out)
def ext(p): return "webm" if ap(p) else "mp4"
def conferir_ap(p, s):
    """Decodifica com libvpx-vp9: o decodificador padrao do ffmpeg ignora o alfa."""
    ok = True; w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", s], text=True).strip().split("x")); L = 64
    def v(b, m, grave=True): nonlocal ok; ok &= b or not grave; print(("ok     " if b else "ERRO   " if grave else "OLHAR  ") + m)
    from PIL import Image, ImageChops, ImageStat
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", s, "-vf", f"scale={L}:{L},format=rgba", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); T = L * L * 4; nq = 0; df = []; ant = None; borda = base = 0; corpo = 255; preto = Image.new("RGBA", (L, L), "black")
    while len(x := pr.stdout.read(T)) == T:  # um quadro por vez: video longo nao cabe na memoria
        nq += 1; A = x[3::4]; borda = max(borda, max(A[:L]), max(A[::L]), max(A[L - 1::L])); base = max(base, max(A[-L:])); corpo = min(corpo, max(A)); y = Image.alpha_composite(preto, Image.frombytes("RGBA", (L, L), x)).convert("L")
        if ant: df.append(ImageStat.Stat(ImageChops.difference(ant, y)).mean[0])
        ant = y
    v(nq == total(p), f"{w}x{h}, {nq} quadros"); v(borda < 8, "topo e laterais transparentes, nada cortado na borda"); v(base < 24, "degrade some antes da base"); v(corpo > 250, "corpo opaco em todos os quadros")
    som = subprocess.check_output(["ffmpeg", "-v", "error", "-i", s, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]); fim = p["planos"][-1]["fim"]; v(abs(len(som) / 16000 - fim) < .06, f"som: {len(som) / 16000:.2f} s, imagem {nq / p['fps']:.2f} s")
    pul = [round((i + 1) / p["fps"], 2) for i in range(1, len(df) - 1) if df[i] > .6 and df[i] > 1.7 * (df[i - 1] + df[i + 1]) / 2]; v(not pul, "nenhum salto" if not pul else f"mudanca brusca em {pul[:12]} s: olhe", False); return ok
def c_trilha(a): p = ler(a.dir); print("apresentador usa a propria fala: " + fala(a.dir) if ap(p) else trilha(a.dir, p))
def c_previa(a):
    p = ler(a.dir); compilar(a.dir, p); o = os.path.join(a.dir, "render/previa"); shutil.rmtree(o, ignore_errors=True); w, h = cabe(p, a.lado); t = render(a.dir, ["--range", "0", str(total(p) - 1)], w, h, a.amostras, o); print(f"{len(t)} quadros {w}x{h} em {sum(t):.0f} s"); s = os.path.join(a.dir, "render/previa." + ext(p)); montar(a.dir, p, o, s, 24 if ap(p) else 20); (conferir_ap if ap(p) else conferir)(p, s)
def c_final(a):
    p = ler(a.dir); w, h = _resolucao(p); ap(p) and confere_fala(a.dir); v = portao(a.dir, p); compilar(a.dir, p); o = os.path.join(a.dir, "render", f"final_{w}x{h}"); os.makedirs(o, exist_ok=True); mv = os.path.join(o, "versao.txt"); ant = open(mv).read() if os.path.exists(mv) else None
    ns = [q["n"] for q in p["planos"]]; ref = ns if a.refazer == "tudo" else [x for x in (a.refazer or "").split(",") if x]
    if set(ref) - set(ns): morre("plano inexistente em --refazer: " + ", ".join(set(ref) - set(ns)))
    if ant and ant != v and not ref: morre("ha quadros prontos de uma versao anterior da cena. Diga quais planos mudaram com --refazer 2,3 (ou --refazer tudo).")
    for q in p["planos"]:
        if q["n"] in ref:
            for f in range(faixa(p, q)[0], faixa(p, q)[1] + 1):
                x = os.path.join(o, f"q{f:05d}.png"); os.path.exists(x) and os.remove(x)
    open(mv, "w").write(v); T = time.time()
    with open(os.path.join(a.dir, "render/final.log"), "a") as log:
        for q in p["planos"]: i, j = faixa(p, q); t = render(a.dir, ["--range", str(i), str(j)], w, h, q["amostras"], o, log); print(f"plano {q['n']}: {len(t)} quadros novos, {sum(t) / 60:.1f} min", flush=True)
    print(f"render: {(time.time() - T) / 60:.1f} min"); nome = re.sub(r"[^\w-]+", "_", p["titulo"]).strip("_") or "filme"; s = os.path.join(a.dir, "render", f"{nome}_{p['resolucao']}.{ext(p)}"); montar(a.dir, p, o, s, 18 if ap(p) else 16); sys.exit(not (conferir_ap if ap(p) else conferir)(p, s))
def conferir(p, s):
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", s], text=True).strip().split("x")); inf = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", s])); dur = {x["codec_type"]: float(x["duration"]) for x in inf["streams"]}; fim = p["planos"][-1]["fim"]; ok = True
    def v(b, m, grave=True): nonlocal ok; ok &= b or not grave; print(("ok     " if b else "ERRO   " if grave else "OLHAR  ") + m)
    v(abs(dur["video"] - fim) < .05 and abs(dur.get("audio", 0) - fim) < .05, f"duracao: imagem {dur['video']:.2f} s, som {dur.get('audio', 0):.2f} s, roteiro {fim:g} s"); raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", s, "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"]); q = [raw[i:i + 2304] for i in range(0, len(raw), 2304)]
    v(len(q) == total(p), f"{w}x{h}, {len(q)} quadros"); md = [sum(x) / 2304 for x in q]; claro = sorted(md)[len(md) // 2] * .75; df = [0 if min(m, n) < claro else sum(abs(x * 100 / m - y * 100 / n) for x, y in zip(a, b)) / 2304 for a, b, m, n in zip(q, q[1:], md, md[1:])]  # brilho normalizado e fade de fora: escurecer nao e salto
    cortes = {faixa(p, x)[0] for x in p["planos"]}; pulos = []
    for i, x in enumerate(df):
        viz = sorted(df[max(0, i - 6):i] + df[i + 1:i + 7]); med = viz[len(viz) // 2] if viz else 0
        if x > max(2.5 * med, 1.2) and i + 1 not in cortes: pulos.append(round((i + 1) / p["fps"], 2))
    v(not pulos, "nenhum salto fora dos cortes" if not pulos else f"mudanca brusca fora dos cortes em {pulos[:12]} s: veja se e intencional", False); pretos = [i for i, x in enumerate(q) if max(x) < 24 and p["fps"] * 1.0 < i < len(q) - p["fps"] * 1.0]; v(not pretos, "sem quadro preto no meio" if not pretos else f"{len(pretos)} quadros pretos no meio, a partir de {pretos[0] / p['fps']:.2f} s")
    l = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", s, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]; I = float(re.search(r"I:\s+(-?[\d.]+|-inf)", l)[1]); P = float(re.search(r"Peak:\s+(-?[\d.]+|-inf)", l)[1]); v(-17 < I < -13 and P < -1, f"som: {I} LUFS, pico {P} dBFS", False); return ok
def c_conferir(a):
    p = ler(a.dir); sys.exit(not (conferir_ap if ap(p) else conferir)(p, a.video))
if __name__ == "__main__":
    A = argparse.ArgumentParser(prog="filme.py", description="Filme 3D em C++/Metal: do roteiro ao video"); S = A.add_subparsers(dest="cmd", required=True)
    def cmd(n, f, aj, dir=True):
        x = S.add_parser(n, help=aj); x.set_defaults(f=f)
        if dir: x.add_argument("dir", help="pasta do projeto", type=os.path.abspath)
        return x
    cmd("doctor", c_doctor, "confere a maquina", False)
    x = cmd("novo", c_novo, "cria o projeto"); x.add_argument("--estilo", required=True, choices=("desenho", "realista", "apresentador")); x.add_argument("--audio", help="fala gravada (so apresentador)"); x.add_argument("--resolucao"); x.add_argument("--formato", choices=FORMATOS, help="padrao 16:9; apresentador e sempre 1:1"); x.add_argument("--titulo"); x.add_argument("--auto", action="store_true")
    x = cmd("quadros", c_quadros, "renderiza instantes soltos e monta uma folha"); x.add_argument("--t", required=True, help="segundos: 0.5,2,3.1"); x.add_argument("--lado", type=int, default=960); x.add_argument("--amostras", type=int, default=12); x.add_argument("--nome", default="teste"); x.add_argument("--colunas", type=int)
    cmd("fala", c_fala, "apresentador: espectro do audio para marcar cada som"); cmd("storyboard", c_storyboard, "monta a prancha para aprovacao"); x = cmd("aprovar", c_aprovar, "registra o OK dado pelo autor no chat"); x.add_argument("--palavras", required=True); x.add_argument("--ajustes")
    cmd("estimar", c_estimar, "mede um quadro por plano e projeta o tempo"); cmd("trilha", c_trilha, "gera audio/trilha.wav"); x = cmd("previa", c_previa, "filme inteiro em baixa, com som"); x.add_argument("--lado", type=int, default=640); x.add_argument("--amostras", type=int, default=8)
    x = cmd("final", c_final, "render final; exige storyboard aprovado"); x.add_argument("--refazer", help="planos que mudaram: 2,3 ou 'tudo'"); x = cmd("conferir", c_conferir, "checa o video pronto"); x.add_argument("video"); a = A.parse_args(); a.f(a)
