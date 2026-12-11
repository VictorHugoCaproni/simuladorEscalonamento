"""Gera apresentacao/Apresentacao_TP_SO1.pptx a partir dos resultados reais.
Uso: python3 tools/gerar_slides.py
"""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(RAIZ, "benchmark", "resultados")
G = os.path.join(RES, "graficos")
bench = json.load(open(os.path.join(RES, "resultados.json"), encoding="utf-8"))


def get(c, e, i):
    return next(r for r in bench["cargas"][c]["combinacoes"] if r["externo"] == e and r["interno"] == i)


def sw(c, tipo, q):
    k = "qProc" if tipo == "QProc" else "qThread"
    return next(r for r in bench["cargas"][c]["varredura" + tipo] if r[k] == q)


def f(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


VERDE = RGBColor(0x14, 0x6B, 0x2C)
VERDE2 = RGBColor(0x1F, 0x8A, 0x3B)
CLARO = RGBColor(0xE7, 0xF4, 0xEA)
TEXTO = RGBColor(0x1D, 0x2A, 0x22)
SUAVE = RGBColor(0x5B, 0x6B, 0x61)
BRANCO = RGBColor(255, 255, 255)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VAZIO = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def caixa(sl, x, y, w, h, texto="", tam=18, cor=TEXTO, neg=False, alinh=PP_ALIGN.LEFT, anc=MSO_ANCHOR.TOP):
    tb = sl.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anc
    tf.margin_left = tf.margin_right = Inches(0.05)
    p = tf.paragraphs[0]
    p.alignment = alinh
    r = p.add_run()
    r.text = texto
    r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(tam), neg, cor, "Calibri"
    return tb


def retang(sl, x, y, w, h, cor, borda=None):
    s = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = cor
    if borda:
        s.line.color.rgb = borda
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def slide(titulo, n):
    sl = prs.slides.add_slide(VAZIO)
    barra = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(1.05))
    barra.fill.solid()
    barra.fill.fore_color.rgb = VERDE
    barra.line.fill.background()
    barra.shadow.inherit = False
    caixa(sl, Inches(0.6), Inches(0.14), Inches(12), Inches(0.8), titulo, 30, BRANCO, True, anc=MSO_ANCHOR.MIDDLE)
    caixa(sl, Inches(0.6), Inches(7.05), Inches(9), Inches(0.35), "SO1 · IFSULDEMINAS Machado · Simulador de escalonamento em dois níveis", 11, SUAVE)
    caixa(sl, Inches(12.0), Inches(7.05), Inches(0.8), Inches(0.35), str(n), 11, SUAVE, alinh=PP_ALIGN.RIGHT)
    return sl


def bullets(sl, itens, x=Inches(0.7), y=Inches(1.4), w=Inches(11.9), h=Inches(5.3), tam=22, esp=10):
    tb = sl.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(itens):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(esp)
        if isinstance(it, tuple):
            a, b = it
            r1 = p.add_run()
            r1.text = "• " + a
            r1.font.bold, r1.font.size, r1.font.color.rgb, r1.font.name = True, Pt(tam), VERDE, "Calibri"
            r2 = p.add_run()
            r2.text = " " + b
            r2.font.size, r2.font.color.rgb, r2.font.name = Pt(tam), TEXTO, "Calibri"
        else:
            r = p.add_run()
            r.text = "• " + it
            r.font.size, r.font.color.rgb, r.font.name = Pt(tam), TEXTO, "Calibri"
    return tb


def imagem(sl, arq, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = w
    if h:
        kw["height"] = h
    return sl.shapes.add_picture(os.path.join(G, arq), x, y, **kw)


def nota(sl, texto):
    sl.notes_slide.notes_text_frame.text = texto


def tabela(sl, cab, linhas, x, y, w, h, tam=16, larg=None):
    gt = sl.shapes.add_table(len(linhas) + 1, len(cab), x, y, w, h)
    t = gt.table
    for j, c in enumerate(cab):
        cel = t.cell(0, j)
        cel.text = c
        cel.fill.solid()
        cel.fill.fore_color.rgb = VERDE2
        p = cel.text_frame.paragraphs[0]
        p.font.size, p.font.bold, p.font.color.rgb = Pt(tam), True, BRANCO
        p.alignment = PP_ALIGN.CENTER
    for i, lin in enumerate(linhas, 1):
        for j, v in enumerate(lin):
            cel = t.cell(i, j)
            cel.text = str(v)
            cel.fill.solid()
            cel.fill.fore_color.rgb = CLARO if i % 2 == 0 else BRANCO
            p = cel.text_frame.paragraphs[0]
            p.font.size, p.font.color.rgb = Pt(tam), TEXTO
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
    if larg:
        for j, lw in enumerate(larg):
            t.columns[j].width = Inches(lw)
    return t


# ---------------------------------------------------------------- 1 capa
sl = prs.slides.add_slide(VAZIO)
fundo = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fundo.fill.solid()
fundo.fill.fore_color.rgb = VERDE
fundo.line.fill.background()
caixa(sl, Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.5), "IFSULDEMINAS · Campus Machado · Sistemas Operacionais 1 · Prof. Renan", 18, RGBColor(0xCF, 0xE8, 0xD5))
caixa(sl, Inches(0.8), Inches(2.0), Inches(11.8), Inches(1.6), "Benchmark de Gerência de Processos e Threads", 44, BRANCO, True)
caixa(sl, Inches(0.8), Inches(3.7), Inches(11.5), Inches(0.7), "Simulador de escalonamento em dois níveis", 26, RGBColor(0xCF, 0xE8, 0xD5))
caixa(sl, Inches(0.8), Inches(5.3), Inches(11.5), Inches(0.9), "Tobias Silva · Victor Hugo · Hallison · João Eduardo", 24, BRANCO, True)
nota(sl, "Apresentação do trabalho prático. Os quatro integrantes participam da apresentação.")

# ---------------------------------------------------------------- 2 objetivo
sl = slide("Objetivo", 2)
bullets(sl, [
    ("O que foi feito:", "um simulador em HTML, CSS e JavaScript que escalona processos e threads em dois níveis."),
    ("Nível externo:", "escolhe qual processo usa a CPU."),
    ("Nível interno:", "escolhe qual thread desse processo executa."),
    ("Algoritmos nos dois níveis:", "FCFS, SJF, Prioridade, Round Robin e Múltiplas Filas, o que dá 25 combinações."),
    ("Para quê:", "comparar as políticas com métricas de resposta, espera, retorno, utilização, vazão, trocas e tempo real."),
], tam=24, esp=16)
nota(sl, "Uma CPU, tempo em u.t. inteiras, sem E/S e troca de contexto sem custo.")

# ---------------------------------------------------------------- 3 funcionamento
sl = slide("Como o simulador funciona", 3)
caixas = [("1. Carga", "processos e threads: chegada, prioridade, demanda de CPU"),
          ("2. Fila externa", "processos prontos; a política escolhe o processo"),
          ("3. Fila interna", "threads prontas do processo; a política escolhe a thread"),
          ("4. CPU", "executa 1 u.t. por vez, registra PID/TID e ociosidade"),
          ("5. Métricas", "calculadas a partir da linha do tempo e dos PCBs/TCBs")]
cw = Inches(2.3)
for i, (a, b) in enumerate(caixas):
    x = Inches(0.55) + i * Inches(2.5)
    retang(sl, x, Inches(1.6), cw, Inches(2.3), CLARO, VERDE2)
    caixa(sl, x + Inches(0.1), Inches(1.7), cw - Inches(0.2), Inches(0.5), a, 20, VERDE, True)
    caixa(sl, x + Inches(0.1), Inches(2.3), cw - Inches(0.2), Inches(1.6), b, 16)
bullets(sl, [
    ("PCB e TCB:", "guardam estado, chegada, prioridade, demanda restante, 1ª execução, conclusão, espera e saldo de quantum."),
    ("Chegadas:", "o relógio salta para a próxima chegada quando nada está pronto; o intervalo vira CPU ociosa."),
    ("Fim de intervalo:", "primeiro conclusões, depois chegadas, depois reinserção de quem esgotou o quantum."),
], y=Inches(4.3), tam=20, esp=10)
nota(sl, "Explicar a ordem dos eventos no fim de cada u.t.: é ela que decide quem entra na fila primeiro.")

# ---------------------------------------------------------------- 4 quanta
sl = slide("Quantum de processos e de threads", 4)
bullets(sl, [
    ("Dois quanta independentes:", "um para processos e outro para threads (só valem para RR e fila alta do Múltiplas Filas)."),
    ("Quantum do processo acaba antes do da thread:", "a thread é suspensa e guarda o saldo; ao voltar, continua dele."),
    ("Quantum da thread acaba primeiro:", "ela vai ao fim da fila interna e o processo segue na CPU."),
    ("Os dois acabam juntos:", "a thread vai ao fim da fila interna e o processo ao fim da fila externa."),
    ("Se é a única thread pronta:", "ela continua, com um novo despacho."),
], tam=22, esp=12)
nota(sl, "Esse é o ponto mais delicado do trabalho. Mostrar o exemplo do próximo slide.")

# ---------------------------------------------------------------- 5 algoritmos
sl = slide("Os cinco algoritmos", 5)
tabela(sl, ["Algoritmo", "Escolhe", "Preempção"], [
    ["FCFS", "quem entrou primeiro na fila", "não"],
    ["SJF", "menor demanda restante (processo: soma de todas as threads, inclusive futuras)", "não"],
    ["Prioridade", "menor valor numérico de prioridade", "não"],
    ["Round Robin", "cabeça da fila, com quantum", "por quantum"],
    ["Múltiplas Filas", "fila alta (prioridade 1, RR) antes da normal (FCFS)", "só na fila alta"],
], Inches(0.7), Inches(1.5), Inches(11.9), Inches(4.4), tam=18, larg=[2.6, 6.8, 2.5])
caixa(sl, Inches(0.7), Inches(6.2), Inches(11.9), Inches(0.7), "Empates: vale a ordem de entrada na fila de prontos. Os mesmos algoritmos são usados nos dois níveis.", 18, SUAVE)

# ---------------------------------------------------------------- 6 validação
sl = slide("Validação manual", 6)
bullets(sl, [
    ("Caso do professor (FCFS):", "P1 com T1 (3) e T2 (2); P2 chega em 1 com T1 (1). Sequência P1/T1, P1/T2, P2/T1, duração 6, trocas 1 e 2. Confere."),
    ("Exemplo da seção 3.1 (RR, q=2 e q=3):", "tabela 4.1 reproduzida: 2 trocas de processo, 4 de thread, duração 8. Confere."),
    ("12 testes adicionais:", "chegada durante FCFS, SJF e Prioridade, empates, chegada no fim do quantum, fim simultâneo dos quanta, thread futura com ociosidade e Múltiplas Filas."),
    ("Resultado:", "14 de 14 casos conferem com o resultado calculado à mão, e as 25 combinações passam na checagem de consistência."),
], tam=21, esp=14)

# ---------------------------------------------------------------- 7 exemplo
sl = slide("Exemplo: interação entre os quanta (RR q=2 + RR q=3)", 7)
imagem(sl, "linha_tempo_exemplo_rr.png", Inches(0.7), Inches(1.4), w=Inches(11.9))
bullets(sl, [
    "t=2: acaba o quantum de P1; T1 guarda 1 u.t. do quantum interno.",
    "t=4: P2 termina; P1 volta e T1 retoma com o saldo.",
    "t=5: acaba o quantum de T1; T2 executa. t=6: acaba o de P1 e T2 é suspensa; t=7: T2 termina.",
], y=Inches(5.0), tam=20, esp=8)

# ---------------------------------------------------------------- 8 cargas
sl = slide("Cargas e metodologia", 8)
bullets(sl, [
    ("Carga A:", "6 processos chegando entre 0 e 3, muita concorrência, CPU 100% ocupada (66 u.t.)."),
    ("Carga B:", "5 processos com chegadas espalhadas e 3 intervalos ociosos (37 u.t.)."),
    ("25 combinações por carga", f"com quantum de processos {bench['qProcPadrao']} e de threads {bench['qThreadPadrao']}; teste de quantum de 1 a 10 em RR + RR."),
    ("Tempo real:", f"mediana de {bench['ambiente']['repeticoes']} medições (lotes de {bench['ambiente']['lote']} simulações), relógio monotônico, Node.js."),
    ("Reprodução:", "cargas fixas em JSON; as métricas saem iguais em qualquer máquina."),
], tam=22, esp=14)

# ---------------------------------------------------------------- 9 comparação resumo
sl = slide("Resultados: FCFS, SJF e Round Robin", 9)
linhas = []
for c, nome in (("carga_A", "A"), ("carga_B", "B")):
    for e in ("FCFS", "SJF", "RR"):
        r = get(c, e, e)
        linhas.append([nome, e + " + " + e, f(r["respProc"]), f(r["respThread"]), f(r["esperaProc"]), r["trocasProc"], r["trocasThread"]])
tabela(sl, ["Carga", "Combinação", "Resp. proc.", "Resp. thr.", "Espera proc.", "Trocas proc.", "Trocas thr."], linhas,
       Inches(0.7), Inches(1.5), Inches(11.9), Inches(3.6), tam=17, larg=[1.2, 2.6, 1.7, 1.6, 1.8, 1.6, 1.4])
bullets(sl, [
    "RR responde muito mais rápido, mas troca bem mais (processos A: 18 contra 5).",
    "A espera média é maior no RR (A: 43,00 contra 28,33 no FCFS), pois ninguém termina cedo.",
], y=Inches(5.4), tam=20, esp=8)
nota(sl, "Tabela completa com as 25 combinações está no relatório.")

# ---------------------------------------------------------------- 10-12 mapas
for n, arq, tit, txt in (
    (10, "mapa_resposta_processos.png", "Resposta média dos processos (25 combinações)",
     "Só a política de processos muda a resposta dos processos: as linhas são iguais. RR externo é o menor nas duas cargas."),
    (11, "mapa_resposta_threads.png", "Resposta média das threads (25 combinações)",
     "Aqui a política interna também pesa: só RR + RR tem o menor valor nas duas cargas."),
    (12, "mapa_trocas_thread.png", "Trocas de thread (25 combinações)",
     "RR interno é o que mais troca. As políticas sem quantum empatam no mínimo (A: 11, B: 5)."),
):
    sl = slide(tit, n)
    imagem(sl, arq, Inches(0.8), Inches(1.3), h=Inches(4.75))
    caixa(sl, Inches(0.7), Inches(6.2), Inches(11.9), Inches(0.8), txt, 20)

# ---------------------------------------------------------------- 13 quantum
sl = slide("Efeito do quantum (RR + RR)", 13)
imagem(sl, "quantum_processos.png", Inches(0.35), Inches(1.4), w=Inches(6.3))
a2, a8 = sw("carga_A", "QProc", 2), sw("carga_A", "QProc", 8)
imagem(sl, "quantum_threads.png", Inches(6.7), Inches(1.4), w=Inches(6.3))
caixa(sl, Inches(0.7), Inches(5.9), Inches(11.9), Inches(1.1),
      f"Carga A, quantum de processos 2 para 8: resposta dos processos de {f(a2['respProc'])} para {f(a8['respProc'])} u.t. e trocas de processo de {a2['trocasProc']} para {a8['trocasProc']}. "
      "Quanto maior o quantum, maior a resposta e menos trocas.", 18)

# ---------------------------------------------------------------- 14 linha do tempo B
sl = slide("Linha do tempo com CPU ociosa (Carga B)", 14)
imagem(sl, "linha_tempo_cargaB_RR_RR.png", Inches(0.7), Inches(1.4), w=Inches(11.9))
bullets(sl, [
    "Os intervalos ociosos ([5,8), [28,30) e [32,34)) aparecem nos mesmos instantes em todas as combinações.",
    "Entram no retorno, mas ficam fora da espera.",
], y=Inches(4.7), tam=21, esp=10)

# ---------------------------------------------------------------- 15 perguntas
sl = slide("Respostas às perguntas do item 6.2", 15)
bullets(sl, [
    ("Menor resposta:", "RR no nível de processos nas duas cargas; para as threads, só RR + RR."),
    ("Variar só processos ou só threads:", "processos mudam resposta, espera e trocas de processo; threads mudam só as métricas das threads."),
    ("Quantum maior:", "resposta maior e menos trocas; a espera quase não muda na Carga A."),
    ("Mesma utilização:", "a espera é distribuída de formas diferentes; a linha do tempo mostra isso."),
    ("Escolha:", "RR + RR para resposta; SJF + SJF para poucas trocas, com resposta melhor que FCFS."),
], tam=21, esp=12)

# ---------------------------------------------------------------- 16 demonstração
sl = slide("Roteiro da demonstração do simulador", 16)
bullets(sl, [
    ("1. Carga:", "abrir a Carga A e mostrar os processos, as threads e as prioridades."),
    ("2. Configurar:", "RR nos dois níveis, quantum de processos 4 e de threads 2; executar."),
    ("3. Linha do tempo:", "mostrar PID/TID, os fins de quantum e o slider de estados."),
    ("4. Uma métrica:", "escolher uma entidade em “Como as métricas foram calculadas” e explicar resposta, espera e retorno."),
    ("5. Comparar:", "trocar para FCFS + FCFS e comparar resposta e trocas; depois abrir a aba das 25 combinações."),
    ("6. Quantum:", "aba de teste de quantum, de 1 a 10."),
], tam=22, esp=12)

# ---------------------------------------------------------------- 17 conclusão
sl = slide("Conclusão", 17)
bullets(sl, [
    "Simulador completo com os cinco algoritmos, dois níveis, quanta separados e 14 testes conferidos à mão.",
    "O nível externo define o comportamento dos processos; o interno só afeta as threads.",
    "RR é o melhor para resposta, ao custo de mais trocas; sem quantum, as trocas são mínimas.",
    "Utilização e vazão foram iguais em todas as combinações e não diferenciam as políticas.",
    "Limitação: duas cargas pequenas e fixas; tempo real medido em uma máquina virtual.",
], tam=23, esp=14)
caixa(sl, Inches(0.7), Inches(6.1), Inches(11.9), Inches(0.8), "Tobias Silva · Victor Hugo · Hallison · João Eduardo", 22, VERDE, True, alinh=PP_ALIGN.CENTER)

os.makedirs(os.path.join(RAIZ, "apresentacao"), exist_ok=True)
saida = os.path.join(RAIZ, "apresentacao", "Apresentacao_TP_SO1.pptx")
prs.save(saida)
print("salvo", saida, len(prs.slides.__iter__.__self__._sldIdLst), "slides")
