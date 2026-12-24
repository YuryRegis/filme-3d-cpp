#!/usr/bin/env python3
"""Ficha (prancha com 5 vistas) -> personagem 3D em estilo anime, nivel baixo (uma rodada).
  ficha.py doctor                                        o que falta nesta maquina
  ficha.py instalar                                      cria o ambiente Python do modulo (peca OK antes: baixa ~1 GB)
  ficha.py novo PASTA --prancha IMG --nome NOME          cria o projeto e recorta as 5 vistas
  ficha.py recortar PASTA [--ordem v1,v2,v3,v4,v5]       refaz o recorte (depois de editar recorte.json)
  ficha.py grade PASTA VISTA [x0 y0 x1 y1] [--zoom N]    vista ampliada com coordenadas, para ler os pontos (VISTA = prancha: coordenadas da prancha)
  ficha.py conferir PASTA                                valida leitura.json e desenha o mapa de pecas, antes de gastar calculo
  ficha.py tudo PASTA [--refazer]                        forma -> oculos/maos -> pintura -> notas -> giro -> entrega (retomavel)
  ficha.py estado PASTA                                  etapas prontas e tempos
  ficha.py limpar PASTA                                  apaga so o cache de calculo (~1,4 GB); mantem modelo, pintura e resultados"""
import argparse, json, os, re, shutil, subprocess, sys, time
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MOTOR = os.path.join(SK, "assets", "ficha", "motor")
VENV = os.path.expanduser("~/.local/share/filme-3d-cpp/ficha-venv"); PY = os.environ.get("FICHA_PY") or os.path.join(VENV, "bin", "python")
LIBS = ["numpy", "scipy", "pillow", "scikit-image", "torch"]; V = ["34frente", "frente", "perfil", "34costas", "costas"]
def morre(m): sys.exit("ERRO: " + m)
def j(*p): return os.path.join(*p)
def ler(d):
    f = j(d, "ficha.json")
    if not os.path.exists(f): morre(f"{f} nao existe. Comece com: ficha.py novo PASTA --prancha IMG --nome NOME")
    return json.load(open(f))
def env(**k): return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONWARNINGS": "ignore", **k}
def roda(c, cwd, log=None, **e):
    c = [str(x) for x in c]
    if log:
        with open(log, "a") as f: f.write("\n$ " + " ".join(c) + "\n"); f.flush(); r = subprocess.run(c, cwd=cwd, env=env(**e), stdout=f, stderr=subprocess.STDOUT)
        if r.returncode: print("".join(open(log).readlines()[-12:])); morre(f"parou em: {' '.join(c[1:4])}. Registro completo: {log}")
    elif subprocess.run(c, cwd=cwd, env=env(**e)).returncode: morre("parou em: " + " ".join(c[1:4]))
def faltas():
    if not os.path.exists(PY): return LIBS
    r = subprocess.run([PY, "-c", "import importlib.util as u;print(' '.join(n for n,m in (('numpy','numpy'),('scipy','scipy'),('pillow','PIL'),('scikit-image','skimage'),('torch','torch')) if not u.find_spec(m)))"], capture_output=True, text=True); return r.stdout.split() if not r.returncode else LIBS
def doctor(a=None):
    f = faltas(); L = shutil.disk_usage(os.getcwd()).free / 1e9; ok = True
    for n, b, m in (("clang", shutil.which("clang"), "xcode-select --install"), ("ffmpeg", shutil.which("ffmpeg"), "necessario para o video do giro"), ("bibliotecas Python", not f, "faltam " + ", ".join(f) + f" em {PY}. Com o OK do autor: ficha.py instalar"), ("25 GB livres no disco", L >= 25, f"ha {L:.0f} GB; a pintura usa ate 8 GB de temporarios e para se o disco apertar")): print(("ok     " if b else "FALTA  ") + n + ("" if b else ": " + m)); ok &= bool(b)
    return ok
def instalar(a):
    b = next((x for x in ("python3.13", "python3.12", "python3.14", "python3.11", "python3") if shutil.which(x)), None); print("ambiente em", VENV, "com", b)
    roda([b, "-m", "venv", VENV], "/"); roda([j(VENV, "bin", "python"), "-m", "pip", "install", "-q", *LIBS], "/"); doctor()
def novo(a):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9]*", a.nome): morre("--nome so com letras e numeros, sem espaco, hifen ou sublinhado")
    if a.nome == "estilo": morre("'estilo' e um nome reservado")
    if os.path.exists(a.pasta) and os.listdir(a.pasta): morre(f"{a.pasta} ja existe e nao esta vazia")
    if not os.path.isfile(a.prancha): morre("prancha nao encontrada: " + a.prancha)
    if faltas(): morre("faltam bibliotecas. Rode: ficha.py doctor")
    os.makedirs(j(a.pasta, "saida")); shutil.copytree(MOTOR, j(a.pasta, "motor"))
    for p in ("piloto/geometria/config/auto", "piloto/geometria/saida", "piloto/geometria/estado", "piloto/geometria/conf", "piloto/geometria/tmp", "piloto/aparencia/tex/dados", "piloto/aparencia/saida/tex", "piloto/aparencia/tmp/cache", "piloto/aparencia/congelado", "fundacao/pranchas"): os.makedirs(j(a.pasta, "motor", p), exist_ok=True)
    x = os.path.splitext(a.prancha)[1]; shutil.copy(a.prancha, j(a.pasta, "prancha" + x)); json.dump(dict(nome=a.nome, prancha="prancha" + x, ordem=V, nivel="baixo", tempos={}), open(j(a.pasta, "ficha.json"), "w"), indent=1)
    json.dump({"tira": [], "poe": []}, open(j(a.pasta, "recorte.json"), "w")); a.ordem = None; recortar(a); print("Agora abra saida/recorte.png e siga references/ficha-para-3d.md")
def recortar(a):
    p = ler(a.pasta); d = os.path.abspath(a.pasta)
    if a.ordem: p["ordem"] = a.ordem.split(","); json.dump(p, open(j(d, "ficha.json"), "w"), indent=1)
    shutil.copy(j(d, "recorte.json"), j(d, "motor/fundacao/pranchas", p["nome"] + "_ajuste.json")); roda([PY, "recortar.py", j(d, p["prancha"]), p["nome"], ",".join(p["ordem"])], j(d, "motor/fundacao")); roda([PY, j(SK, "scripts/ficha_ver.py"), "recorte", d, p["nome"]], d)
def grade(a):
    p = ler(a.pasta); d = os.path.abspath(a.pasta)
    if a.vista not in V + ["prancha"]: morre("vista: " + ", ".join(V) + " ou prancha")
    roda([PY, j(SK, "scripts/ficha_ver.py"), "grade", d, p["nome"], a.vista, *a.caixa, "--zoom", a.zoom], d)
def aplica(d, p):
    """leitura.json (um arquivo so, em px das vistas) -> os arquivos que o motor le"""
    f = j(d, "leitura.json")
    if not os.path.exists(f): morre("falta leitura.json. Veja references/ficha-para-3d.md")
    try: L = json.load(open(f))
    except ValueError as e: morre(f"leitura.json invalido: {e}")
    n = p["nome"]; g = j(d, "motor/piloto/geometria"); json.dump(dict(prancha=n, pecas=L["pecas"], sementes=L["sementes"], **({"guinada": L["guinada"]} if L.get("guinada") else {})), open(j(g, "config/auto", n + ".json"), "w"))
    json.dump({n: L["oculos"]} if L.get("oculos") else {}, open(j(g, "oculos_maos/medidas_oculos.json"), "w")); json.dump({n: L["maos"]} if L.get("maos") else {}, open(j(g, "oculos_maos/medidas_maos.json"), "w"))
    r = L["rosto"]; m = {}                                      # caixa sobrancelha-olho-boca de cada vista, para a nota do rosto
    for v in ("frente", "34frente", "perfil"):
        X, Y = [], []
        for k, q in r["olho"].items(): (k == v or k.rsplit("_", 1)[0] == v) and (X.extend(q[:2]), Y.extend(q[2:]))
        for q in [q for k, q in r["sobr"].items() if k == v or k.rsplit("_", 1)[0] == v] + [r["boca"][v]]: X += [z[0] for z in q]; Y += [z[1] for z in q]
        m[v] = [max(0, int(min(X)) - 3), max(0, int(min(Y)) - 3), int(max(X)) + 4, int(max(Y)) + 4]
    json.dump({"queixo": {n: {v: int(round(r["queixo"][v])) for v in V}}, "miolo": {n: m}}, open(j(d, "motor/agentes/regua/cabecas.json"), "w")); return L
def conferir(a):
    p = ler(a.pasta); d = os.path.abspath(a.pasta); roda([PY, j(SK, "scripts/ficha_ver.py"), "conferir", d, p["nome"]], d); aplica(d, p); print("conferindo os moldes...", flush=True)
    g = j(d, "motor/piloto/geometria"); log = j(d, "saida/conferir.log"); open(log, "w").close(); roda([PY, "automolde.py", p["nome"]], g, log); roda([PY, "regras.py", p["nome"], f"config/{p['nome']}.json"], g, log); print("moldes montados. Abra saida/mapa.png antes de seguir.")
def rosto(L, F=14):
    """palpite do rosto: px da vista -> px do recorte com folga F"""
    r = L["rosto"]; pt = lambda q: [round(q[0] + F, 2), round(q[1] + F, 2)]; s = lambda k: -1 if k.endswith("_e") or k == "perfil" else 1; vi = lambda k: k.rsplit("_", 1)[0] if k[-2:] in ("_e", "_d") else k
    o = {k: [vi(k), s(k), q[0] + F, q[1] + F, q[2] + F, q[3] + F] for k, q in r["olho"].items()}; so = {k: [vi(k), s(k), [pt(z) for z in q]] for k, q in r["sobr"].items()}
    c = dict(rosto=dict(palpite=dict(olho=o, sobr=so, boca={k: [pt(z) for z in q] for k, q in r["boca"].items()}, nariz1={k: pt(q) for k, q in r["nariz1"].items()}, nariz2={k: pt(q) for k, q in r.get("nariz2", r["nariz1"]).items()}, apaga=r.get("apaga", {"nariz1": ["perfil"], "nariz2": ["perfil"]}))))
    if r.get("olho_forma"): c["rosto"]["olho_forma"] = r["olho_forma"]
    if L.get("oculos"): c.update(oculos=dict(peca="oculos"), buraco_px2=8)
    if L.get("maos"): c["anel_folga"] = dict(braco=0.0)
    return c
def tudo(a):
    p = ler(a.pasta); d = os.path.abspath(a.pasta); n = p["nome"]; L = aplica(d, p); g, t = j(d, "motor/piloto/geometria"), j(d, "motor/piloto/aparencia"); log = j(d, "saida/registro.log")
    if not doctor(): morre("resolva o que falta antes")
    if rodando(d): morre("ja ha um calculo rodando neste projeto")
    import atexit; k = j(d, "saida/rodando.pid"); open(k, "w").write(str(os.getpid())); atexit.register(lambda: os.path.exists(k) and os.remove(k))
    if a.refazer: p["tempos"] = {}
    marca = subprocess.run(["shasum", j(d, "leitura.json"), j(d, "motor/fundacao/vistas", n, "info.json")], capture_output=True, text=True).stdout
    if p.get("entrada") != marca: p.update(entrada=marca, tempos={})           # mudou a leitura ou o recorte: refaz tudo
    json.dump(p, open(j(d, "ficha.json"), "w"), indent=1)
    def etapa(nome, f):
        if nome in p["tempos"]: print(f"{nome}: ja feita ({p['tempos'][nome]:.0f} s)", flush=True); return
        print(f"{nome}...", flush=True); t0 = time.time(); f(); p["tempos"][nome] = round(time.time() - t0, 1); json.dump(p, open(j(d, "ficha.json"), "w"), indent=1); print(f"{nome}: {p['tempos'][nome]:.0f} s", flush=True)
    G = lambda *c: roda([PY, *c], g, log); M = "congelado/baixo"; T = lambda *c: roda([PY, "-m", "tex." + c[0], *c[1:]], t, log, MALHA=M, SEM_FORA="1")
    def forma():
        r0 = j(g, "config", n + "_regioes_0.npz"); os.path.exists(r0) and os.remove(r0); G("automolde.py", n); G("regras.py", n, f"config/{n}.json")
        G("ajuste_m.py", n, "--saida", n + "_a", "--n", 100, "--sig", "2.5,8"); G("refina.py", n, n + "_a"); G("ajuste_m.py", n, "--de", n + "_a", "--saida", n + "_b", "--n", 100, "--sig", "1.5,5", "--lr", .8); G("refina.py", n, n + "_b"); G("ajuste_m.py", n, "--de", n + "_b", "--saida", n + "_b", "--n", 150, "--sig", "1.,3", "--lr", .7)
    def deforma(): G("deforma_m.py", n, "--de", n + "_b", "--saida", n + "_r", "--comum", "--n", 320, "--ellx", .66); G("deforma_m.py", n, "--de", n + "_r", "--saida", n + "_d", "--n", 150, "--max", 1.0); G("deforma_m.py", n, "--de", n + "_d", "--exporta", f"saida/{n}"); G("avalia.py", n, "giro")
    def acessorios():
        s = n
        if L.get("oculos"): G("oculos_maos/monta.py", n, *(["maos"] if L.get("maos") else [])); s = n + "_v2"
        o = j(t, M, "saida", n); shutil.rmtree(j(t, M), ignore_errors=True); shutil.copytree(j(g, "saida", s), o); os.makedirs(j(t, M, "config")); [shutil.copy(j(g, "config", x), j(t, M, "config")) for x in os.listdir(j(g, "config")) if x.startswith(n) and x[len(n)] in "._" and os.path.isfile(j(g, "config", x))]
    def cores():
        c = j(t, "config", n + ".json"); json.dump({"tex": {**rosto(L), **L.get("tex", {})}}, open(c, "w")); T("inicia", n); T("ajusta_rosto", n); T("testa", n)
    R = j(t, "saida/tex/baixo"); os.makedirs(R, exist_ok=True)
    def giro(m): shutil.rmtree(j(R, "giro_" + m), ignore_errors=True); T("giro", n, m, f"saida/tex/baixo/giro_{m}", 5)
    def juntos():                                                # nao dependem um do outro
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex: [x.result() for x in [ex.submit(giro, "chaves"), ex.submit(giro, "unica"), ex.submit(T, "entrega", n, "saida/tex/baixo")]]
    etapa("forma", forma); etapa("ajuste fino", deforma); etapa("oculos e maos", acessorios); etapa("rosto e cores", cores); etapa("notas", lambda: T("avalia", n, "baixo")); etapa("giros e folha", juntos)
    def entrega():
        roda([PY, j(SK, "scripts/ficha_ver.py"), "entrega", d, n], d); q = j(d, "saida/tmp_giro"); f = j(d, "saida", f"{n}_giro.mp4"); roda(["ffmpeg", "-v", "error", "-y", "-framerate", "15", "-i", j(q, "%03d.png"), "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", f], d, log); shutil.rmtree(q)
    etapa("entrega", entrega); estado(a)
def rodando(d):
    try: os.kill(int(open(j(d, "saida/rodando.pid")).read()), 0); return True
    except (OSError, ValueError): return False
def limpar(a):
    """so o cache: tudo aqui se refaz sozinho no proximo calculo. Nao toca em saida/, na malha, na pintura nem na leitura"""
    ler(a.pasta); d = os.path.realpath(a.pasta)
    if rodando(d): morre("ha um calculo rodando neste projeto; espere terminar")
    t = j(d, "motor/piloto/aparencia/tmp"); b = 0
    if os.path.islink(t) or not os.path.isdir(t): print("nada para limpar"); return
    for r, _, F in os.walk(t): b += sum(os.lstat(j(r, f)).st_size for f in F)
    for x in os.listdir(t): q = j(t, x); shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
    os.makedirs(j(t, "cache"))                                    # como o projeto nasce
    print(f"cache apagado: {b / 1e9:.2f} GB. Modelo, pintura e resultados continuam em {d}")
def estado(a):
    p = ler(a.pasta); T = p["tempos"]; [print(f"  {k:<20}{v / 60:6.1f} min") for k, v in T.items()]; print(f"  {'total':<20}{sum(T.values()) / 60:6.1f} min"); f = j(a.pasta, "saida/notas.txt"); os.path.exists(f) and print(open(f).read())
P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = P.add_subparsers(dest="c", required=True); s.add_parser("doctor"); s.add_parser("instalar")
for c in ("novo", "recortar", "grade", "conferir", "tudo", "estado", "limpar"):
    q = s.add_parser(c); q.add_argument("pasta")
    if c == "novo": q.add_argument("--prancha", required=True); q.add_argument("--nome", required=True)
    if c == "recortar": q.add_argument("--ordem")
    if c == "grade": q.add_argument("vista"); q.add_argument("caixa", nargs="*", type=int); q.add_argument("--zoom", type=int, default=0)
    if c == "tudo": q.add_argument("--refazer", action="store_true")
if __name__ == "__main__":
    a = P.parse_args(); r = globals()[a.c](a)
    if a.c == "doctor": sys.exit(0 if r else 1)
