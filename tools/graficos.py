"""Gera os gráficos do relatório/apresentação a partir de benchmark/resultados/*.json.
Uso: python3 tools/graficos.py
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(RAIZ, "benchmark", "resultados")
OUT = os.path.join(RES, "graficos")
os.makedirs(OUT, exist_ok=True)
d = json.load(open(os.path.join(RES, "resultados.json"), encoding="utf-8"))
lt = json.load(open(os.path.join(RES, "linhas_do_tempo.json"), encoding="utf-8"))

NOME = {"FCFS": "FCFS", "SJF": "SJF", "PRIO": "Prioridade", "RR": "RR", "MQ": "Múlt. Filas"}
ORD = ["FCFS", "SJF", "PRIO", "RR", "MQ"]
AZUL, VERM, VERDE = "#1565c0", "#c62828", "#1f8a3b"
CORES = ["#2e7d32", "#1565c0", "#ef6c00", "#6a1b9a", "#c62828", "#00838f", "#9e9d24", "#ad1457", "#4e342e", "#546e7a"]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
CARGAS = [("carga_A", "Carga A"), ("carga_B", "Carga B")]


def linhas_quantum(chave_var, chave_q, arq, xrot, titulo):
    fig, ax = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True)
    for j, (c, nome) in enumerate(CARGAS):
        v = d["cargas"][c][chave_var]
        xs = [r[chave_q] for r in v]
        ax[0][j].plot(xs, [r["respProc"] for r in v], "o-", color=AZUL, label="Processos")
        ax[0][j].plot(xs, [r["respThread"] for r in v], "s-", color=VERM, label="Threads")
        ax[0][j].set_title(nome + " · resposta média")
        ax[0][j].set_ylabel("u.t.")
        ax[0][j].legend(frameon=False)
        ax[1][j].plot(xs, [r["trocasProc"] for r in v], "o-", color=AZUL, label="Trocas de processo")
        ax[1][j].plot(xs, [r["trocasThread"] for r in v], "s-", color=VERM, label="Trocas de thread")
        ax[1][j].set_title(nome + " · trocas")
        ax[1][j].set_ylabel("contagem")
        ax[1][j].set_xlabel(xrot)
        ax[1][j].legend(frameon=False)
        for a in (ax[0][j], ax[1][j]):
            a.grid(alpha=.3)
            a.set_xticks(xs)
    fig.suptitle(titulo, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, arq), dpi=170)
    plt.close(fig)


linhas_quantum("varreduraQProc", "qProc", "quantum_processos.png", "Quantum de processos (u.t.)",
               "RR + RR: variando o quantum de processos (quantum de threads fixo em 2)")
linhas_quantum("varreduraQThread", "qThread", "quantum_threads.png", "Quantum de threads (u.t.)",
               "RR + RR: variando o quantum de threads (quantum de processos fixo em 4)")


def mapa(chave, titulo, arq, fmt="{:.2f}"):
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, (c, nome) in zip(axs, CARGAS):
        L = d["cargas"][c]["combinacoes"]
        M = [[next(r[chave] for r in L if r["externo"] == e and r["interno"] == i) for i in ORD] for e in ORD]
        im = ax.imshow(M, cmap="RdYlGn_r", aspect="auto")
        ax.set_xticks(range(5)); ax.set_xticklabels([NOME[x] for x in ORD], rotation=25)
        ax.set_yticks(range(5)); ax.set_yticklabels([NOME[x] for x in ORD])
        ax.set_xlabel("Política de threads (interna)"); ax.set_ylabel("Política de processos (externa)")
        ax.set_title(nome)
        lo, hi = min(map(min, M)), max(map(max, M))
        for a in range(5):
            for b in range(5):
                f = (M[a][b] - lo) / (hi - lo) if hi > lo else 0
                ax.text(b, a, fmt.format(M[a][b]), ha="center", va="center", fontsize=9, color="white" if f > .8 or f < .1 else "black")
        for s in ax.spines.values():
            s.set_visible(False)
    fig.suptitle(titulo, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, arq), dpi=170)
    plt.close(fig)


mapa("respProc", "Resposta média dos processos (u.t.) nas 25 combinações", "mapa_resposta_processos.png")
mapa("respThread", "Resposta média das threads (u.t.) nas 25 combinações", "mapa_resposta_threads.png")
mapa("trocasThread", "Trocas de thread nas 25 combinações", "mapa_trocas_thread.png", "{:.0f}")
mapa("esperaProc", "Espera média dos processos (u.t.) nas 25 combinações", "mapa_espera_processos.png")


def gantt(chave, arq, titulo):
    t = lt[chave]
    pids = [p["pid"] for p in t["processos"]]
    cor = {p: CORES[i % len(CORES)] for i, p in enumerate(pids)}
    D = t["duracao"]
    fig, ax = plt.subplots(figsize=(11, 3.1 + 0.0 * len(pids)))
    for s in t["segs"]:
        if s.get("ocioso"):
            ax.barh(0, s["fim"] - s["ini"], left=s["ini"], height=.6, color="#eeeeee", edgecolor="#999", hatch="///")
            ax.text((s["ini"] + s["fim"]) / 2, 0, "ocioso", ha="center", va="center", fontsize=8, color="#555")
        else:
            ax.barh(0, s["fim"] - s["ini"], left=s["ini"], height=.6, color=cor[s["pid"]], edgecolor="white")
            w = s["fim"] - s["ini"]
            if w * 11 / D > 0.5:
                lab = "P%d/T%d" % (s["pid"], s["tid"])
            elif w * 11 / D > 0.28:
                lab = "%d.%d" % (s["pid"], s["tid"])
            else:
                lab = ""
            ax.text((s["ini"] + s["fim"]) / 2, 0, lab, ha="center", va="center", fontsize=8, color="white", fontweight="bold")
    for e in t["eventosQuantum"]:
        if e["tipo"] == "fim_quantum_proc":
            ax.plot(e["t"], .42, "v", color="#b71c1c", markersize=6)
        else:
            ax.plot(e["t"], .42, "o", color="#f9a825", markeredgecolor="#8a5a00", markersize=5)
    ax.set_yticks([])
    ax.set_xlim(0, D); ax.set_ylim(-.5, .65)
    ax.set_xticks(range(0, D + 1, 1 if D <= 20 else 2))
    ax.tick_params(axis="x", labelsize=8)
    ax.set_xlabel("tempo (u.t.)")
    ax.set_title(titulo, fontweight="bold")
    h = [plt.Rectangle((0, 0), 1, 1, color=cor[p]) for p in pids] + [plt.Rectangle((0, 0), 1, 1, facecolor="#eee", edgecolor="#999", hatch="///")]
    ax.legend(h, ["P%d" % p for p in pids] + ["CPU ociosa"], ncol=len(pids) + 1, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.35), fontsize=8)
    ax.plot([], [], "v", color="#b71c1c", label="fim de quantum do processo")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, arq), dpi=170)
    plt.close(fig)


gantt("cargaB_RR_RR", "linha_tempo_cargaB_RR_RR.png", "Linha do tempo · Carga B · RR (processos, q=4) + RR (threads, q=2)")
gantt("exemplo_rr", "linha_tempo_exemplo_rr.png", "Linha do tempo · exemplo da seção 3.1 · RR (q=2) + RR (q=3)")
gantt("cargaA_RR_RR", "linha_tempo_cargaA_RR_RR.png", "Linha do tempo · Carga A · RR (processos, q=4) + RR (threads, q=2)")
print("gráficos em", OUT, sorted(os.listdir(OUT)))
