"""Poe o apresentador por cima de outro video que ja contem a mesma fala. Nao altera os originais.
  sobrepor.py sincronia PASTA            acha o quadro em que a fala entra no alvo e mede deriva (Python com numpy)
  sobrepor.py linha PASTA                opacidade por quadro, a partir dos eventos -> trab/linha.json, trab/opacidade.json
  sobrepor.py montar PASTA [ini fim]     video inteiro, ou so o trecho em segundos (previa) (Python com PIL)
  sobrepor.py leve PASTA                 MP4 H.264 menor, para chat
PASTA/montagem.json: {"alvo": video, "quadros": pasta dos PNG do render final, "fala": audio, "caixa": [x, y, lado],
  "eventos": [[ini_s, fim_s, "motivo"], ...], "entrada_extra": 15}   (eventos = quando ele NAO pode aparecer)"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
FPS, FADE, FOLGA, MIN = 30, 15, 4, 45     # fade de 0,5 s; quadros livres em volta do evento; menos de 1,5 s inteiro na tela = nao reaparece
def ler(f): return json.load(open(f))
def cfg(d):
    m = ler(f"{d}/montagem.json"); os.makedirs(f"{d}/trab", exist_ok=True); os.makedirs(f"{d}/render", exist_ok=True); return m
def quadros(m): return sorted(f for f in os.listdir(m["quadros"]) if f.startswith("q") and f.endswith(".png"))
def total(v):
    r = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_packets","-show_entries","stream=r_frame_rate,nb_read_packets","-of","json",v])
    s = json.loads(r)["streams"][0]
    if s["r_frame_rate"] != f"{FPS}/1": sys.exit(f"alvo a {s['r_frame_rate']} fps; o apresentador e {FPS}. Converta uma copia do alvo antes.")
    return int(s["nb_read_packets"])
def saida(d, m, fim): return f"{d}/render/{os.path.splitext(os.path.basename(m['alvo']))[0]}_com_apresentador{fim}"

def sincronia(d):
    import numpy as np
    m, R = cfg(d), 16000
    rd = lambda f: np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-map","0:a:0","-ac","1","-ar",str(R),"-f","s16le","-"]),np.int16).astype(np.float32)
    a, v = rd(m["fala"]), rd(m["alvo"]); L = min(8*R, len(a)); n = 1 << int(np.ceil(np.log2(len(v)+L))); V = np.fft.rfft(v, n)
    s2 = np.concatenate([[0], np.cumsum(v.astype(np.float64)**2)]); e = np.sqrt(np.maximum(s2[L:]-s2[:-L], 1)); O = []
    for i in np.linspace(0, len(a)-L, max(3, min(26, len(a)//(20*R)))).astype(int):
        q = a[i:i+L]; q = q-q.mean(); c = np.fft.irfft(V*np.conj(np.fft.rfft(q, n)), n)[:len(e)]/(e*max(np.linalg.norm(q), 1)); k = int(c.argmax()); O.append(((k-int(i))/R, float(c[k])))
        print(f"fala {i/R:8.1f} s -> entra em {O[-1][0]:.4f} s  corr {O[-1][1]:.3f}")
    b = [o for o, r in O if r > .8]
    if len(b) < 3: sys.exit("ERRO: a fala nao foi encontrada no alvo com seguranca")
    med, der = float(np.median(b)), max(b)-min(b); f = med*FPS
    if der > 1/FPS: sys.exit(f"ERRO: deriva de {der*1000:.0f} ms: o alvo cortou ou mudou o ritmo da fala; monte por trechos")
    json.dump({"quadro": round(f), "segundos": med, "deriva_ms": der*1000}, open(f"{d}/trab/sincronia.json", "w"))
    print(f"entra no quadro {round(f)} ({med:.4f} s); resto {abs(f-round(f))/FPS*1000:.1f} ms; deriva {der*1000:.2f} ms")

def linha(d):
    m = cfg(d); N = total(m["alvo"]); off = ler(f"{d}/trab/sincronia.json")["quadro"]; fim = min(N, off+len(quadros(m)))
    E = [(round(a*FPS), round(b*FPS)-1, t) for a, b, t in m["eventos"]] + [(0, off+m.get("entrada_extra", 15), "introducao")]
    if fim < N: E.append((fim, N-1, "fim da fala"))
    H = []
    for a, b, t in sorted(E):
        if H and a-H[-1][1]-1 < 2*FADE+2*FOLGA+MIN: H[-1][1] = max(b, H[-1][1]); H[-1][2].append(t)
        else: H.append([a, b, [t]])
    s = lambda x: x*x*(3-2*x); o = [1.0]*N
    def poe(i, v):
        if 0 <= i < N: o[i] = min(o[i], v)
    for a, b, _ in H + ([] if fim < N else [[N-5+FOLGA, N-1, []]]):
        for i in range(a-FOLGA, b+FOLGA+1): poe(i, 0.0)
        for i in range(FADE):
            v = s((i+1)/(FADE+1)); poe(b+1+FOLGA+i, v)
            if a > 0: poe(a-FOLGA-1-i, v)
    json.dump([round(v, 4) for v in o], open(f"{d}/trab/opacidade.json", "w"))
    json.dump([{"de": a, "ate": b, "de_s": round(a/FPS, 2), "ate_s": round((b+1)/FPS, 2), "motivo": t} for a, b, t in H], open(f"{d}/trab/linha.json", "w"), indent=1)
    for a, b, t in H: print(f"escondido {a/FPS:8.2f} a {(b+1)/FPS:8.2f} s  {', '.join(t)}")
    print(f"inteiro na tela {sum(v == 1 for v in o)/FPS:.0f} s de {N/FPS:.0f} s")

def parte(d, a, b, sai):
    from PIL import Image
    m = cfg(d); O = ler(f"{d}/trab/opacidade.json"); off = ler(f"{d}/trab/sincronia.json")["quadro"]; nome = quadros(m); X, Y, L = m["caixa"]; vazio = bytes(L*L*4)
    def q(n):
        o = O[n]
        if o <= 0 or not 0 <= n-off < len(nome): return vazio
        # reduz com alfa premultiplicado: sem halo escuro na borda
        i = Image.open(os.path.join(m["quadros"], nome[n-off])).convert("RGBA").convert("RGBa").resize((L, L), Image.LANCZOS).convert("RGBA")
        if o < 1: i.putalpha(i.getchannel("A").point([round(v*o) for v in range(256)]))
        return i.tobytes()
    p = subprocess.Popen(["ffmpeg","-v","error","-y","-ss",f"{max(a-.5,0)/FPS:.6f}","-i",m["alvo"],"-f","rawvideo","-pix_fmt","rgba","-s",f"{L}x{L}","-r",str(FPS),"-i","-",
        "-filter_complex",f"[0:v]setpts=N/{FPS}/TB[v];[1:v]setpts=N/{FPS}/TB,scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuva420p[p];[v][p]overlay={X}:{Y}:format=yuv420:eof_action=pass[o]",
        "-map","[o]","-frames:v",str(b-a),"-r",str(FPS),"-c:v","libvpx-vp9","-crf","20","-b:v","0","-deadline","good","-cpu-used","2","-row-mt","1","-tile-columns","2","-threads","4","-g","150","-pix_fmt","yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-f","ivf",sai], stdin=subprocess.PIPE)
    with ThreadPoolExecutor(3) as ex:
        for i in range(a, b, 60):
            for x in ex.map(q, range(i, min(i+60, b))): p.stdin.write(x)
    p.stdin.close(); sys.exit(p.wait())

def montar(d, ini=None, fim=None):
    m = cfg(d); N = len(ler(f"{d}/trab/opacidade.json")); A = 0 if ini is None else round(float(ini)*FPS); B = N if fim is None else min(N, round(float(fim)*FPS)); K = 4
    X, Y, L = m["caixa"]
    if X % 2 or Y % 2 or L % 2: sys.exit("ERRO: caixa com numeros pares, senao a cor desalinha meio pixel")
    sai = saida(d, m, ".webm" if ini is None else f"_previa_{A//FPS}s.webm"); c = [A+(B-A)*i//K for i in range(K+1)]; P = [f"{d}/trab/parte_{A}_{i}.ivf" for i in range(K)]
    r = [p.wait() for p in [subprocess.Popen(["nice","-n","5",sys.executable,__file__,"parte",d,str(c[i]),str(c[i+1]),P[i]]) for i in range(K)]]
    if any(r): sys.exit("ERRO: uma das partes falhou")
    l = f"{d}/trab/partes_{A}.txt"; open(l, "w").write("".join(f"file '{os.path.basename(p)}'\n" for p in P))
    subprocess.check_call(["ffmpeg","-v","error","-y","-r",str(FPS),"-f","concat","-safe","0","-i",l,"-ss",f"{A/FPS:.6f}","-i",m["alvo"],"-map","0:v","-map","1:a:0","-c:v","copy",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-c:a","libopus","-b:a","192k","-t",f"{(B-A)/FPS:.6f}",sai])
    n = total(sai); [os.remove(x) for x in P+[l]]; print("ok" if n == B-A else "ERRO", f"{n} quadros de {B-A}:", sai)

def leve(d):
    m = cfg(d); e, sai = saida(d, m, ".webm"), saida(d, m, "_teams.mp4")
    subprocess.check_call(["ffmpeg","-v","error","-y","-i",e,"-i",m["alvo"],"-map","0:v","-map","1:a:0","-c:v","libx264","-preset","slow","-crf","27","-tune","animation","-profile:v","high","-pix_fmt","yuv420p","-r",str(FPS),"-g","150",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-c:a","aac","-b:a","128k","-movflags","+faststart",sai])
    print("ok" if total(sai) == total(e) else "ERRO: quadros diferentes", f"{os.path.getsize(sai)/1e6:.0f} MB:", sai)

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    c, d, r = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3:]
    if c == "parte": parte(d, int(r[0]), int(r[1]), r[2])
    elif c in ("sincronia", "linha", "montar", "leve"): globals()[c](d, *r)
    else: sys.exit(__doc__)
