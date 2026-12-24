"""uso: avaliar.py --nome girl [--rodada R] [--sem ...] [--rigido] [--vistas a,b]  -> renderiza as 5 vistas (2 processos), chama a regua e monta a folha ficha x render."""
import argparse
from base import *
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(RAIZ / "agentes/regua"))
def uma(q):
    nome, v, pasta, sem, rig = q; import renderizar as Rz, comparar as C; c = camera(nome, v); a = Rz.renderizar(nome, c["yaw"], c["escala_px"], c.get("pitch", 0), S=4, sem=sem, deformado=not rig); im = Rz.png(a); Path(pasta).mkdir(parents=True, exist_ok=True); im.save(f"{pasta}/{v}.png"); return v, resumo(C.comparar(im, f"{nome}/{v}", saida=pasta))
def resumo(j):
    m = j["medidas"]; r = m["rosto"]; return dict(visual=j["nota_visual"], estrita=j["nota"], **{"v_" + k: x for k, x in j["notas_visual"].items()}, iou=round(m["silhueta"]["iou"], 3), cont=round(m["silhueta"]["contorno_media_px"], 2), dE=round(m["visual"]["de2000_media"], 2), ssim=round(m["visual"]["ssim"], 3), escala=j["ajuste"]["escala_ficha_por_render"], rosto_det={k: round(x) for k, x in r["visual"]["notas"].items()}, estr={k: x for k, x in j["notas"].items()})
def avaliar(nome, rodada="teste", sem=(), rigido=False, vistas=V, n=2):
    p = str(AQ / "saida" / rodada); R = {}
    with ProcessPoolExecutor(n) as ex:
        for v, r in ex.map(uma, [(nome, v, p, sem, rigido) for v in vistas]): R[v] = r
    json.dump(R, open(f"{p}/notas.json", "w"), indent=1); return R
def tabela(R):
    for v, r in R.items(): print(f"{v:9s} visual {r['visual']:5.1f} estrita {r['estrita']:5.1f} | sil {r['v_silhueta']:.0f} cor {r['v_cor']:.0f} est {r['v_estrutura']:.0f} tra {r['v_traco']:.0f} ros {r['v_rosto']:.0f} | iou {r['iou']} cont {r['cont']} dE {r['dE']} ssim {r['ssim']} esc {r['escala']} | rosto {r['rosto_det']}")
def folha(nome, rodada, z=3, faixa=None, vistas=V, arq=None):
    from PIL import Image; cs = []
    for v in vistas:
        a = Image.open(RAIZ / f"fundacao/vistas/{nome}/{v}.png").convert("RGBA"); b = Image.open(AQ / f"saida/{rodada}/{v}.png").convert("RGBA"); c = camera(nome, v); bb = b.getbbox(); w = a.width + 6; h = a.height + 6; o = Image.new("RGB", (w * 2, h), (24, 24, 30)); o.paste(a, (3, 3), a); r = json.load(open(AQ / f"saida/{rodada}/{nome}_{v}.json" if (AQ / f"saida/{rodada}/{nome}_{v}.json").exists() else next((AQ / f"saida/{rodada}").glob(f"{nome}_{v}*.json"))))["ajuste"]; s = r["escala_ficha_por_render"]
        b2 = b.resize((round(b.width * s), round(b.height * s)), 3); o.paste(b2, (w + 3 + round(r["tx_px"]), 3 + round(r["ty_px"])), b2)
        if faixa: o = o.crop((0, int(faixa[0] * h), w * 2, int(faixa[1] * h)))
        cs.append(o.resize((o.width * z, o.height * z), 3))
    W = Image.new("RGB", (sum(c.width for c in cs), max(c.height for c in cs)), (24, 24, 30)); x = 0
    for c in cs: W.paste(c, (x, 0)); x += c.width
    W.save(arq or AQ / f"saida/{rodada}/folha.png")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--nome", default="girl"); ap.add_argument("--rodada", default="teste"); ap.add_argument("--sem", default=""); ap.add_argument("--rigido", action="store_true"); ap.add_argument("--vistas"); a = ap.parse_args(); vs = a.vistas.split(",") if a.vistas else V
    R = avaliar(a.nome, a.rodada, tuple(a.sem.split(",")), a.rigido, vs); tabela(R); folha(a.nome, a.rodada, 3, vistas=vs)
