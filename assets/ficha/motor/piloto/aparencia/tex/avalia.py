"""uso: avalia.py girl <rodada> [unica,chaves] [--sem linha]  -> nota da regua nas 5 vistas (sempre UNICA e CHAVES juntas)."""
from tex.pinta import *; import renderizar as Rz; from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(RAIZ / "agentes/regua")); import comparar as C, avaliar as Av
def quadro_sub(nome, v, S=4):
    """mesmo quadro do render, com o centro na FRACAO de pixel da camera ajustada (cx, cy de cameras.json). Nada e buscado pela nota."""
    c = Gb.cameras(nome)[v]; E = int(round(c["escala_px"])); H, L = int(np.ceil(1.08 * E)) * S, int(np.ceil(.56 * E)) * S; fr = lambda x: (x % 1.) * S
    return dict(W=L, H=H, cx=(L // 2 // S) * S + fr(c["cx"]), cy=((H - .05 * E * S) // S) * S + fr(c["cy"]), escala=E * S, pitch=c["pitch"])
def um(q):
    nome, v, modo, pasta, kw = q; c = Gb.cameras(nome)[v]; im = Rz.png(render(nome, c["yaw"], int(round(c["escala_px"])), 4, modo, **({"enq": quadro_sub(nome, v)} if config(nome)["tex"].get("subpixel") else {}), **kw)); Path(pasta).mkdir(parents=True, exist_ok=True); im.save(f"{pasta}/{modo}_{v}.png"); (Path(pasta) / modo).mkdir(exist_ok=True); return modo, v, Av.resumo(C.comparar(im, f"{nome}/{v}", saida=f"{pasta}/{modo}"))
def roda(nome, rodada, modos=("unica", "chaves"), kw={}, mostra=True):
    p = str(AQ / "saida" / "tex" / rodada); R = {}
    cartas(nome)
    with ProcessPoolExecutor(2) as ex:
        for m, v, r in ex.map(um, [(nome, v, m, p, kw) for m in modos for v in V]): R.setdefault(m, {})[v] = r
    for m in modos:
        if mostra: print(m.upper()); Av.tabela(R[m])
        print(m.upper(), "media visual %.1f estrita %.1f" % (np.mean([r["visual"] for r in R[m].values()]), np.mean([r["estrita"] for r in R[m].values()])))
    json.dump(R, open(f"{p}/notas.json", "w"), indent=1); return R
if __name__ == "__main__":
    mo = sys.argv[3].split(",") if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else ["unica", "chaves"]; roda(sys.argv[1], sys.argv[2], mo, {"sem": sys.argv[-1].split(",")} if "--sem" in sys.argv else {})
