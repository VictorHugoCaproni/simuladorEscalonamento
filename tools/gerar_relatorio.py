"""Gera relatorio/Relatorio_TP_SO1.docx a partir dos resultados reais (JSON) do simulador.
Uso: python3 tools/gerar_relatorio.py   (depois de rodar run_tests.js, benchmark.js, exportar_linha_tempo.js e graficos.py)
"""
import json, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(RAIZ, "benchmark", "resultados")
G = os.path.join(RES, "graficos")
bench = json.load(open(os.path.join(RES, "resultados.json"), encoding="utf-8"))
lt = json.load(open(os.path.join(RES, "linhas_do_tempo.json"), encoding="utf-8"))
tests = json.load(open(os.path.join(RAIZ, "testes", "resultado_testes.json"), encoding="utf-8"))
amb = bench["ambiente"]
ORD = ["FCFS", "SJF", "PRIO", "RR", "MQ"]
NOME = {"FCFS": "FCFS", "SJF": "SJF", "PRIO": "Prioridade", "RR": "Round Robin", "MQ": "Múltiplas Filas"}
CURTO = {"FCFS": "FCFS", "SJF": "SJF", "PRIO": "Prio.", "RR": "RR", "MQ": "MF"}
VERDE = RGBColor(0x14, 0x6B, 0x2C)


def f(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def fi(x):
    return str(int(x)) if float(x).is_integer() else f(x)


# ---------------------------------------------------------------- dados
def combos(c):
    return bench["cargas"][c]["combinacoes"]


def get(c, e, i):
    return next(r for r in combos(c) if r["externo"] == e and r["interno"] == i)


def mins(c, chave):
    v = min(r[chave] for r in combos(c))
    return v, [r for r in combos(c) if abs(r[chave] - v) < 1e-9]


def sweep(c, tipo, q):
    return next(r for r in bench["cargas"][c]["varredura" + tipo] if r["qProc" if tipo == "QProc" else "qThread"] == q)


# conferências dos fatos usados no texto
for c in ("carga_A", "carga_B"):
    for e in ORD:
        ref = {(round(get(c, e, i)["respProc"], 6), round(get(c, e, i)["esperaProc"], 6), round(get(c, e, i)["retornoProc"], 6),
                get(c, e, i)["trocasProc"]) for i in ORD}
        assert len(ref) == 1, "métricas de processo mudaram com a política interna"
    assert {r["externo"] for r in mins(c, "respProc")[1]} == {"RR"}
    assert [(r["externo"], r["interno"]) for r in mins(c, "respThread")[1]] == [("RR", "RR")]
    assert len({(r["utilizacao"], r["duracao"]) for r in combos(c)}) == 1
assert all(t["ok"] for t in tests)
for c in ("carga_A", "carga_B"):
    for e in ORD:
        assert get(c, "RR", e)["trocasProc"] > max(get(c, o, e)["trocasProc"] for o in ORD if o != "RR")
        assert get(c, e, "RR")["trocasThread"] > max(get(c, e, o)["trocasThread"] for o in ORD if o != "RR")

# ---------------------------------------------------------------- documento
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.top_margin = Cm(2.3)
sec.bottom_margin = Cm(2.2)
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for nome, tam in (("Heading 1", 15), ("Heading 2", 12.5), ("Heading 3", 11.5)):
    h = doc.styles[nome]
    h.font.name = "Calibri"
    h.font.size = Pt(tam)
    h.font.bold = True
    h.font.color.rgb = VERDE
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    h.paragraph_format.space_before = Pt(14 if nome == "Heading 1" else 10)
    h.paragraph_format.space_after = Pt(5)
    h.paragraph_format.keep_with_next = True

# rodapé com número de página
def campo(par, instr):
    r = par.add_run()
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)
    r.font.size = Pt(9)


sec.different_first_page_header_footer = True
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
campo(fp, "PAGE")


def P(texto="", negrito=False, italico=False, alinh=None, tam=None, cor=None, depois=None, antes=None, estilo=None):
    p = doc.add_paragraph(style=estilo)
    if texto:
        r = p.add_run(texto)
        r.bold, r.italic = negrito, italico
        if tam:
            r.font.size = Pt(tam)
        if cor:
            r.font.color.rgb = cor
    if alinh == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif alinh == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if depois is not None:
        p.paragraph_format.space_after = Pt(depois)
    if antes is not None:
        p.paragraph_format.space_before = Pt(antes)
    return p


def T(texto):  # parágrafo de texto corrido
    return P(texto, alinh="j")


def rich(partes, estilo=None, alinh="j"):
    """partes: lista de (texto, negrito)"""
    p = doc.add_paragraph(style=estilo)
    for tx, b in partes:
        r = p.add_run(tx)
        r.bold = b
    if alinh == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def B(texto, negrito_ini=None):
    p = doc.add_paragraph(style="List Bullet")
    if negrito_ini:
        p.add_run(negrito_ini).bold = True
    p.add_run(texto)
    p.paragraph_format.space_after = Pt(2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def H(t, n=1):
    return doc.add_heading(t, level=n)


def sombra(cel, cor):
    tcPr = cel._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), cor)
    tcPr.append(s)


def tabela(cab, linhas, larg=None, tam=9, alinh_num=True, destaque=None, cab_cor="1F8A3B"):
    t = doc.add_table(rows=1, cols=len(cab))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, c in enumerate(cab):
        cel = t.rows[0].cells[j]
        cel.text = ""
        r = cel.paragraphs[0].add_run(c)
        r.bold = True
        r.font.size = Pt(tam)
        r.font.color.rgb = RGBColor(255, 255, 255)
        cel.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        sombra(cel, cab_cor)
    # repete cabeçalho
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for i, lin in enumerate(linhas):
        cels = t.add_row().cells
        for j, v in enumerate(lin):
            cels[j].text = ""
            par = cels[j].paragraphs[0]
            r = par.add_run(str(v))
            r.font.size = Pt(tam)
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.0
            if alinh_num and j >= (len(cab) - 1 if alinh_num == "ultima" else 0) and isinstance(v, str) and v.replace(",", "").replace(".", "").replace("-", "").replace("%", "").isdigit():
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if destaque and destaque(i, j, lin):
                r.bold = True
                sombra(cels[j], "E7F4EA")
        if i % 2 == 1:
            for c in cels:
                if c._tc.tcPr is None or c._tc.tcPr.find(qn("w:shd")) is None:
                    sombra(c, "F6F8F7")
    # evita quebra de linha das linhas
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
    if larg:
        t.autofit = False
        for row in t.rows:
            for j, w in enumerate(larg):
                row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


cont = {"tab": 0, "fig": 0}


def legenda(tipo, texto):
    cont[tipo] += 1
    nome = "Tabela" if tipo == "tab" else "Figura"
    p = P(f"{nome} {cont[tipo]} - {texto}", italico=True, alinh="c", tam=9.5, depois=4)
    return p


def legenda_antes(tipo, texto):
    p = legenda(tipo, texto)
    p.paragraph_format.keep_with_next = True
    return p


def figura(arq, largura=16.2):
    doc.add_picture(os.path.join(G, arq), width=Cm(largura))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True


def mono(texto, tam=8.5):
    p = doc.add_paragraph()
    r = p.add_run(texto)
    r.font.name = "Consolas"
    r._r.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    r.font.size = Pt(tam)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Cm(0.4)
    return p


# ---------------------------------------------------------------- capa
for _ in range(2):
    P()
P("INSTITUTO FEDERAL DO SUL DE MINAS GERAIS", negrito=True, alinh="c", tam=14, depois=0)
P("IFSULDEMINAS · Campus Machado", negrito=True, alinh="c", tam=13, depois=18)
P("Disciplina: Sistemas Operacionais 1", alinh="c", tam=12, depois=2)
P("Professor: Renan", alinh="c", tam=12, depois=70)
P("Trabalho Prático (TP)", alinh="c", tam=13, depois=4)
P("Benchmark de Gerência de Processos e Threads", negrito=True, alinh="c", tam=20, cor=VERDE, depois=6)
P("Simulador de escalonamento em dois níveis", alinh="c", tam=13, depois=70)
P("Integrantes", negrito=True, alinh="c", tam=12, depois=4)
for n in ("Tobias Silva", "Victor Hugo", "Hallison", "João Eduardo"):
    P(n, alinh="c", tam=12, depois=1)
P("", depois=60)
P("Machado - MG", alinh="c", tam=11, depois=0)
P("Dezembro de 2026", alinh="c", tam=11)
doc.add_page_break()

# ---------------------------------------------------------------- 1 objetivo
H("1. Objetivo")
T("O objetivo deste trabalho é desenvolver um simulador de escalonamento em dois níveis, em que um escalonador externo escolhe o "
  "processo e um escalonador interno escolhe a thread dentro dele, e usar o simulador para comparar políticas de seleção. "
  "O simulador foi feito em HTML, CSS e JavaScript, roda direto no navegador e também em Node.js (usado nos testes e nas medições). "
  "Foram implementados os cinco algoritmos pedidos, FCFS, SJF, Prioridade, Round Robin e Múltiplas Filas, nos dois níveis.")
T("O simulador foi validado com os casos calculados à mão do enunciado e com testes adicionais. Depois, foram executadas as 25 combinações "
  "de políticas em duas cargas reproduzíveis, com cálculo de todas as métricas obrigatórias e medição do tempo real de execução. "
  "Os resultados reais são usados nas tabelas, nos gráficos e nas respostas das perguntas do item 6.2.")

# ---------------------------------------------------------------- 2 PCB/TCB
H("2. Modelo, PCBs e TCBs")
T("O modelo segue o enunciado: uma CPU, tempos inteiros em unidades de tempo simuladas (u.t.), sem E/S e com custo de troca de contexto igual a zero. "
  "Apenas uma thread executa por vez e, a cada unidade executada, o tempo de CPU restante dela e do seu processo diminui em uma unidade.")
H("2.1 PCB (bloco de controle de processo)", 2)
tabela(["Campo", "Descrição"], [
    ["pid", "Identificador do processo (único na carga)."],
    ["chegada", "Instante de chegada do processo."],
    ["prioridade", "Inteiro positivo; menor valor = maior prioridade."],
    ["estado", "Indisponível, Pronto, Em execução ou Concluído."],
    ["threads", "Lista dos TCBs do processo."],
    ["demanda", "Demanda total de CPU (soma das demandas das threads)."],
    ["restante", "CPU restante do processo (soma do restante das threads, inclusive as que ainda não chegaram)."],
    ["primeira", "Primeiro instante em que qualquer thread do processo executou."],
    ["conclusao", "Instante em que a última thread terminou."],
    ["espera", "Tempo acumulado no estado Pronto sem executar."],
    ["qSaldo", "Saldo do quantum de processo em uso."],
    ["fila", "Fila interna: threads prontas do processo, em ordem de entrada."],
    ["atual", "Thread em execução ou suspensa (que será retomada quando o processo voltar)."],
], larg=[3.2, 13.2], alinh_num=False)
legenda("tab", "Campos do PCB (os cinco últimos além do mínimo do enunciado são de controle do simulador).")
H("2.2 TCB (bloco de controle de thread)", 2)
tabela(["Campo", "Descrição"], [
    ["tid", "Identificador da thread (único dentro do processo)."],
    ["pid", "PID do processo dono da thread."],
    ["chegada", "Instante de chegada da thread (igual ou posterior ao do processo)."],
    ["prioridade", "Inteiro positivo; menor valor = maior prioridade."],
    ["estado", "Indisponível, Pronto, Em execução ou Concluído."],
    ["demanda / restante", "Demanda de CPU inicial e CPU restante."],
    ["primeira / conclusao", "Primeiro instante de execução e instante de conclusão."],
    ["espera", "Tempo acumulado no estado Pronto sem executar."],
    ["qSaldo", "Saldo do quantum de thread (preservado quando a thread é suspensa)."],
], larg=[3.8, 12.6], alinh_num=False)
legenda("tab", "Campos do TCB.")
H("2.3 Estados", 2)
T("Os estados são representados por quatro valores. Um processo está Indisponível quando ainda não chegou ou quando todas as suas threads já "
  "chegadas terminaram e ainda faltam threads futuras. Está Pronto quando tem ao menos uma thread pronta e não ocupa a CPU, e Em execução quando uma de suas threads "
  "ocupa a CPU. Uma thread pronta continua Pronta (e acumula espera) enquanto outro processo, ou outra thread do mesmo processo, usa a CPU. "
  "No site, a aba de simulação traz um controle deslizante que mostra o estado de cada processo e thread em qualquer instante t.")
doc.add_paragraph()

# ---------------------------------------------------------------- 3 estruturas e funcionamento
H("3. Estruturas de dados e funcionamento do simulador")
H("3.1 Estruturas principais", 2)
B(" vetor de threads ordenado por instante de chegada (empate: ordem do processo e depois da thread na carga) e um ponteiro para a próxima chegada. "
  "É assim que o simulador sabe qual é o próximo evento: quando nada está pronto, o relógio salta direto para a chegada da próxima thread e o intervalo é registrado como ocioso.",
  "Próximo evento:")
B(" vetor de processos prontos que não estão na CPU, em ordem de entrada. A política externa escolhe um elemento dele (cabeça da fila no FCFS e no RR, menor demanda restante no SJF, "
  "menor prioridade na Prioridade, primeiro de prioridade 1 ou cabeça no Múltiplas Filas).", "Fila de prontos externa:")
B(" cada PCB tem um vetor com suas threads prontas. A thread em execução ou suspensa continua nesse vetor, mantendo a posição. Quando o quantum da thread acaba, ela vai para o fim do vetor.",
  "Filas internas:")
B(" o PCB guarda o saldo do quantum de processo e cada TCB guarda o seu saldo. Um processo despachado recebe o quantum completo. Uma thread só recebe quantum completo "
  "quando seu saldo é zero. Se o quantum do processo acaba com a thread ainda com saldo, a thread fica guardada no campo atual do PCB com o saldo preservado e é retomada quando o processo for escolhido de novo. "
  "Se os dois quanta acabam no mesmo instante, a thread vai para o fim da fila interna.", "Saldo de quantum de uma thread suspensa:")
B(" antes de cada execução a função de reinício restaura as demandas iniciais, volta todas as entidades ao estado Indisponível, zera tempos de espera, saldos e marcas de primeira execução e conclusão, "
  "esvazia as filas e volta o ponteiro de chegadas ao início. Os PCBs e TCBs são montados uma vez (preparação da carga) e reaproveitados.", "Reinicialização da carga:")
B(" lista de intervalos [início, fim) com PID e TID (ou ocioso) e lista de eventos (chegadas, conclusões, fins de quantum). As métricas são calculadas ao final a partir desses registros e dos tempos guardados nos PCBs e TCBs.",
  "Registros:")
H("3.2 Ciclo de simulação", 2)
T("O relógio começa em zero e as chegadas do instante 0 são admitidas. Enquanto houver threads não concluídas, o simulador faz o seguinte: se nenhum processo está na CPU, escolhe um da fila externa "
  "(ou registra ociosidade até a próxima chegada); se o processo não tem thread atual, escolhe uma pela política interna; executa uma unidade de tempo, "
  "diminuindo as demandas e os saldos de quantum, e acumula uma unidade de espera para todo processo e toda thread que estavam prontos. Ao fechar o intervalo, "
  "segue a ordem do enunciado: primeiro as conclusões, depois as chegadas daquele instante e, por último, a reinserção no fim das filas das entidades cujo quantum expirou e que continuam prontas. "
  "Por isso uma entidade que chega no instante em que um quantum acaba entra na fila antes da que esgotou o quantum.")
H("3.3 Formato da carga (JSON)", 2)
T("A carga pode ser cadastrada na interface, importada ou exportada em JSON. O campo demanda do processo é opcional; se vier na entrada, o programa confere se é igual à soma das threads. "
  "O simulador também recusa PIDs ou TIDs repetidos, chegadas negativas, demandas ou prioridades que não sejam inteiros positivos e thread que chega antes do seu processo.")
mono('{ "nome": "Validação manual",\n  "processos": [\n    { "pid": 1, "chegada": 0, "prioridade": 1,\n      "threads": [ { "tid": 1, "chegada": 0, "prioridade": 1, "demanda": 3 },\n                   { "tid": 2, "chegada": 0, "prioridade": 1, "demanda": 2 } ] },\n    { "pid": 2, "chegada": 1, "prioridade": 1,\n      "threads": [ { "tid": 1, "chegada": 1, "prioridade": 1, "demanda": 1 } ] } ] }')
H("3.4 Interface", 2)
T("O site tem cinco abas: (1) cadastro da carga, (2) simulação, com escolha dos algoritmos e dos quanta de cada nível, linha do tempo, eventos de fim de quantum, "
  "dados individuais, métricas agregadas e tempo real, (3) comparação das 25 combinações com tabela e mapa de calor, (4) teste de quantum com gráfico de linhas e (5) validação, que executa os casos de teste.")

# ---------------------------------------------------------------- 4 algoritmos
H("4. Algoritmos e regras adotadas")
tabela(["Algoritmo", "Regra de seleção", "Quando cede a CPU"], [
    ["FCFS", "Entidade que entrou primeiro na fila de prontos.", "Ao terminar ou perder a condição de executar."],
    ["SJF", "Menor demanda restante na hora da seleção. Processo: soma do restante de todas as threads, inclusive as futuras. Thread: seu restante.",
     "Ao terminar ou perder a condição de executar. Chegada mais curta não interrompe."],
    ["Prioridade", "Menor valor numérico de prioridade entre as prontas (PCB para processos, TCB para threads).", "Ao terminar ou perder a condição de executar. Sem preempção."],
    ["Round Robin", "Fila FIFO com quantum configurável (>= 1 u.t.).", "Ao terminar, perder a condição de executar ou esgotar o quantum; se continua pronta, vai ao fim da fila."],
    ["Múltiplas Filas", "Duas filas fixas: prioridade 1 = fila alta (RR); demais = fila normal (FCFS). A fila alta é consultada primeiro.",
     "Fila alta: regras do RR. Fila normal: até terminar ou perder a condição de executar. Chegadas na fila alta só valem na próxima seleção."],
], larg=[2.8, 7.2, 6.4], alinh_num=False, tam=9)
legenda("tab", "Resumo das cinco políticas, usadas nos dois níveis.")
T("Nos casos de empate do SJF e da Prioridade vale a ordem de entrada na fila de prontos. Quando várias entidades entram no mesmo instante, vale a ordem em que aparecem na carga. "
  "O quantum de processo conta só o tempo executado pelas suas threads, e trocar de thread dentro do processo não reinicia esse quantum. "
  "As situações que o enunciado deixa em aberto foram resolvidas assim:")
B(" a Múltiplas Filas foi implementada como uma seleção sobre a mesma fila de prontos: escolhe-se o primeiro elemento de prioridade 1 e, se não houver, a cabeça da fila. "
  "Só quem tem prioridade 1 usa quantum, com o quantum do nível correspondente.", "Múltiplas Filas:")
B(" ao voltar a executar um processo, a thread suspensa é sempre retomada se ainda tem direito ao atendimento. Isso vale para qualquer política interna: "
  "nas políticas sem quantum ela nunca perde esse direito, e no RR só perde se o saldo acabou (aí ela já foi para o fim da fila).", "Thread suspensa:")
B(" se todas as threads já chegadas terminam e há threads futuras, o processo fica Indisponível e perde o saldo de quantum. "
  "Se uma nova thread chega no mesmo instante em que ele perdeu a CPU, ele entra no fim da fila externa como uma entrada nova (a conclusão é tratada antes da chegada).", "Processo sem thread pronta:")
B(" se for a única thread pronta, ela vai para o fim de uma fila de um elemento só e é despachada de novo, começando um novo intervalo na linha do tempo. O evento de fim de quantum é registrado mesmo assim.",
  "Fim de quantum com a mesma thread continuando:")
B(" intervalos seguidos da mesma thread só são unidos quando fazem parte do mesmo despacho. Por isso o intervalo [5,6) e o [6,7) do exemplo da seção 3.1 aparecem separados, como na tabela do enunciado.",
  "Intervalos:")
B(" trocas de processo e de thread são contadas a partir da sequência de intervalos, ignorando o primeiro despacho e as transições que envolvem ociosidade.", "Trocas:")

# ---------------------------------------------------------------- 5 validação
H("5. Validação manual e testes")
H("5.1 Caso de validação do enunciado (seção 5)", 2)
v1 = next(t for t in tests if t["id"] == "V1")
T("P1 (chegada 0) tem T1 com 3 u.t. e T2 com 2 u.t., ambas chegando em 0. P2 chega em 1 com a thread T1 de 1 u.t. Todas com prioridade 1, FCFS nos dois níveis. "
  "A tabela mostra o resultado do simulador ao lado do esperado pelo enunciado.")
esp_v1 = {"P1": (0, 0, 5), "P2": (4, 4, 5), "P1/T1": (0, 0, 3), "P1/T2": (3, 3, 5), "P2/T1": (4, 4, 5)}
m = v1["metricas"]
ent = {"P%d" % p["pid"]: p for p in m["processos"]}
ent.update({"P%d/T%d" % (t["pid"], t["tid"]): t for t in m["threads"]})
lin = []
for k, (rs, es, rt) in esp_v1.items():
    e = ent[k]
    ok = (e["resposta"], e["espera"], e["retorno"]) == (rs, es, rt)
    assert ok
    lin.append([k, f"{rs} / {e['resposta']}", f"{es} / {e['espera']}", f"{rt} / {e['retorno']}", "OK"])
tabela(["Entidade", "Resposta (esp. / obt.)", "Espera (esp. / obt.)", "Retorno (esp. / obt.)", "Confere"], lin, larg=[3, 3.6, 3.6, 3.6, 2.2])
legenda("tab", "Validação manual: valores esperados e obtidos.")
T(f"Sequência obtida: {v1['obtido']}. Duração {m['duracao']} u.t., utilização {fi(m['utilizacao'])}%, vazão de {2}/{m['duracao']} processos por u.t. e {3}/{m['duracao']} threads por u.t., "
  f"{m['trocasProc']} troca de processo e {m['trocasThread']} de thread. Tudo igual ao esperado.")
H("5.2 Exemplo de interação entre os quanta (seção 3.1 e tabela 4.1)", 2)
v2 = next(t for t in tests if t["id"] == "V2")
m2 = v2["metricas"]
T("RR nos dois níveis, quantum de processos 2 u.t. e de threads 3 u.t. Todos chegam em 0. P1 tem T1 (4 u.t.) e T2 (2 u.t.); P2 tem só T1 (2 u.t.).")
segs = lt["exemplo_rr"]["segs"]
evs = {}
for e in lt["exemplo_rr"]["eventosQuantum"]:
    evs.setdefault(e["t"], []).append(e)
texto_ev = {
    2: "O quantum de P1 termina. T1 preserva 1 u.t. de quantum interno.",
    4: "T1 de P2 e P2 terminam.",
    5: "O quantum de T1 (saldo interno) termina e T1 vai ao fim da fila de threads.",
    6: "O quantum de P1 termina e T2 é suspensa (com saldo de 2 u.t.).",
    7: "T2 termina.",
    8: "T1 termina e P1 é concluído.",
}
lin = []
for s in segs:
    lin.append(["[%d, %d)" % (s["ini"], s["fim"]), "P%d/T%d" % (s["pid"], s["tid"]), texto_ev[s["fim"]]])
tabela(["Intervalo", "CPU", "Evento ao final (registrado pelo simulador)"], lin, larg=[2.4, 2.2, 11.8], alinh_num=False)
legenda("tab", "Linha do tempo do exemplo da seção 3.1. Os eventos de fim de quantum foram gerados pelo simulador em t = " +
        ", ".join(str(e["t"]) for e in lt["exemplo_rr"]["eventosQuantum"]) + ".")
ent = {"P%d" % p["pid"]: p for p in m2["processos"]}
ent.update({"P%d/T%d" % (t["pid"], t["tid"]): t for t in m2["threads"]})
esp_v2 = {"P1": (0, 8, 0, 2, 8), "P2": (2, 4, 2, 2, 4), "P1/T1": (0, 8, 0, 4, 8), "P1/T2": (5, 7, 5, 5, 7), "P2/T1": (2, 4, 2, 2, 4)}
lin = []
for k, v in esp_v2.items():
    e = ent[k]
    assert (e["primeira"], e["conclusao"], e["resposta"], e["espera"], e["retorno"]) == v
    lin.append([k, e["primeira"], e["conclusao"], e["resposta"], e["espera"], e["retorno"], "OK"])
tabela(["Entidade", "1ª execução", "Conclusão", "Resposta", "Espera", "Retorno", "Confere com a tabela 4.1"], lin, larg=[2.4, 2.4, 2.4, 2.2, 2, 2.2, 3.2])
legenda("tab", "Métricas obtidas no exemplo de Round Robin.")
T(f"Resultado agregado: {m2['trocasProc']} trocas de processo, {m2['trocasThread']} trocas de thread, duração de {m2['duracao']} u.t. e utilização de {fi(m2['utilizacao'])}%, como o enunciado espera. "
  "Esse teste cobre, ao mesmo tempo, o quantum externo terminando antes do interno, a retomada da thread com o saldo interno e o novo despacho do mesmo par (PID, TID) em t = 6.")
figura("linha_tempo_exemplo_rr.png", 15.5)
legenda("fig", "Linha do tempo do exemplo da seção 3.1. Triângulo: fim de quantum do processo; círculo: fim de quantum da thread.")
H("5.3 Testes adicionais (item 5.1 do enunciado)", 2)
T("Cada teste registra a entrada, as políticas, os quanta, a sequência esperada (calculada à mão antes de rodar) e a sequência obtida. Na entrada, cada thread aparece como T(chegada, prioridade, demanda). "
  "O mesmo conjunto roda na aba Validação do site e em node testes/run_tests.js. Além da sequência, todo teste confere se tempo ocupado + tempo ocioso = duração, se o tempo executado por cada thread é igual à sua demanda e se espera = retorno − demanda.")


def entrada_txt(c):
    return "\n".join("P%d (cheg. %d, prio. %d): " % (p["pid"], p["chegada"], p["prioridade"]) +
                     " ".join("T%d(%d,%d,%d)" % (t["tid"], t["chegada"], t["prioridade"], t["demanda"]) for t in p["threads"]) for p in c["processos"])


def cfg_txt(c):
    q = []
    if "RR" in (c["externo"], ) or c["externo"] == "MQ":
        q.append("Qproc = %d" % c["qProc"])
    if c["interno"] in ("RR", "MQ"):
        q.append("Qthread = %d" % c["qThread"])
    return "Processos: %s · Threads: %s" % (NOME[c["externo"]], NOME[c["interno"]]) + (" · " + ", ".join(q) if q else " · sem quantum")


for t in tests:
    if t["id"] in ("V1", "V2"):
        continue
    tb = doc.add_table(rows=0, cols=2)
    tb.style = "Table Grid"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb.autofit = False
    linhas = [("Teste", "%s · %s" % (t["id"], t["nome"])), ("Situação", t["situacao"]), ("Entrada", entrada_txt(t["carga"])),
              ("Políticas / quanta", cfg_txt(t["cfg"])), ("Sequência esperada", t["esperado"]),
              ("Sequência obtida", t["obtido"] + ("   →   CONFERE" if t["ok"] else "   →   DIFERENTE"))]
    for k, (a, b) in enumerate(linhas):
        c = tb.add_row().cells
        c[0].width, c[1].width = Cm(3.3), Cm(13.1)
        c[0].text, c[1].text = "", ""
        r = c[0].paragraphs[0].add_run(a)
        r.bold = True
        r.font.size = Pt(8.5)
        r2 = c[1].paragraphs[0].add_run(b)
        r2.font.size = Pt(8.5)
        if k == 0:
            r2.bold = True
            sombra(c[0], "E7F4EA")
            sombra(c[1], "E7F4EA")
        else:
            sombra(c[0], "F6F8F7")
        for cc in c:
            cc.paragraphs[0].paragraph_format.space_after = Pt(0)
            cc.paragraphs[0].paragraph_format.line_spacing = 1.0
        trPr = tb.rows[-1]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
        if k < len(linhas) - 1:
            for cc in c:
                cc.paragraphs[0].paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
T("Os 14 casos (validação, exemplo da seção 3.1 e 12 testes adicionais) deram o resultado esperado. "
  "O teste T8 também confere que o retorno de P1 é 8 u.t. (inclui o período ocioso [2, 5)) e que sua espera é 0, ou seja, esse período fica fora da espera.")
T("Além disso, o script de testes conferiu a consistência (ocupado + ocioso = duração, soma do executado = soma das demandas, espera = retorno − demanda nas threads) "
  "em todas as 25 combinações nas duas cargas.")

# ---------------------------------------------------------------- 6 metodologia
H("6. Metodologia dos experimentos")
H("6.1 Cargas", 2)
T("Foram montadas duas cargas fixas, entregues em JSON na pasta cargas (não há sorteio, então não há semente). Ambas têm prioridades variadas e processos com várias threads.")
cA = json.load(open(os.path.join(RAIZ, "cargas", "carga_A.json"), encoding="utf-8"))
cB = json.load(open(os.path.join(RAIZ, "cargas", "carga_B.json"), encoding="utf-8"))
for nome, c, desc in (("Carga A - concorrência", cA,
                       "Seis processos que chegam entre 0 e 3, com 1 a 3 threads e demandas de 1 a 12 u.t. Há muita concorrência logo no início e a CPU fica ocupada até o fim (demanda total de %d u.t.)."),
                      ("Carga B - chegadas distribuídas", cB,
                       "Cinco processos com chegadas espalhadas (0, 8, 9, 11 e 30). Há threads que chegam depois do seu processo (P2/T2, P3/T2 e P5/T2) e três intervalos ociosos que dependem só da carga: um entre o fim de P1 (t = 5) e a chegada de P2 (t = 8), outro entre o fim de P2, P3 e P4 (t = 28) e a chegada de P5 (t = 30), e outro dentro de P5, entre T1 e T2 (t = 32 a 34). Demanda total de %d u.t.")):
    tot = sum(t["demanda"] for p in c["processos"] for t in p["threads"])
    T(nome + ": " + desc % tot)
    lin = []
    for p in c["processos"]:
        lin.append(["P%d" % p["pid"], p["chegada"], p["prioridade"], "  ".join("T%d(%d,%d,%d)" % (t["tid"], t["chegada"], t["prioridade"], t["demanda"]) for t in p["threads"]),
                    sum(t["demanda"] for t in p["threads"])])
    tabela(["PID", "Chegada", "Prioridade", "Threads: T(chegada, prioridade, demanda)", "Demanda"], lin, larg=[1.5, 2, 2.2, 8.7, 2], alinh_num=False)
    legenda("tab", nome + ".")
H("6.2 Configurações e quanta", 2)
qp, qt = bench["qProcPadrao"], bench["qThreadPadrao"]
T(f"As 25 combinações (5 políticas de processos × 5 de threads) rodaram em cada carga com quantum de processos = {qp} u.t. e quantum de threads = {qt} u.t. "
  "(os quanta só afetam RR e a fila alta do Múltiplas Filas). Para comparar o nível externo, fixa-se a política interna e varia-se a externa, ou seja, olha-se uma coluna do mapa de calor; "
  "para o nível interno faz-se o inverso. Para o teste de quantum foi escolhida a combinação RR + RR, variando de 1 a 10 u.t. primeiro só o quantum de processos (threads fixo em 2) e depois só o quantum de threads (processos fixo em 4).")
H("6.3 Medição do tempo real", 2)
T(f"O tempo real mede só o núcleo da simulação (escalonamento, registros e cálculo das métricas). A carga é montada antes do cronômetro e leitura de arquivo, impressão e gráficos ficam de fora. "
  f"Como uma simulação dura poucos microssegundos, cada medição cronometra um lote de {amb['lote']} simulações independentes, com o estado reiniciado a cada uma, e divide o tempo pelo tamanho do lote. "
  f"Cada configuração foi medida {amb['repeticoes']} vezes e o valor informado é a mediana, em ms por simulação. Antes das medições houve uma fase de aquecimento, porque o compilador JIT do Node.js precisa otimizar o código. "
  "O relógio usado é monotônico (performance.now).")
tabela(["Item", "Valor"], [["Linguagem", amb["linguagem"]], ["Sistema operacional", amb["so"]], ["Processador", amb["processador"]],
                           ["Relógio", amb["relogio"]], ["Repetições por configuração", str(amb["repeticoes"]) + " (mediana)"], ["Simulações por lote", str(amb["lote"])]],
       larg=[5, 11.4], alinh_num=False)
legenda("tab", "Ambiente de medição do tempo real. Todas as configurações usaram o mesmo ambiente e o mesmo procedimento.")
T("Os dados de tempo real deste relatório foram medidos nesse ambiente (uma máquina virtual). Em outro computador os valores absolutos serão diferentes; "
  "para refazer as medições basta rodar o benchmark novamente (instruções no README).")
H("6.4 Reprodução", 2)
T("Os comandos node testes/run_tests.js, node benchmark/benchmark.js e node tools/exportar_linha_tempo.js geram todos os números usados aqui, e tools/graficos.py desenha os gráficos. "
  "As métricas (tudo exceto o tempo real) são determinísticas e saem iguais em qualquer máquina.")

# ---------------------------------------------------------------- 7 resultados
H("7. Resultados")
H("7.1 Linha do tempo de uma execução com ociosidade", 2)
lb = lt["cargaB_RR_RR"]
T("A figura mostra a Carga B com RR nos dois níveis (quantum de processos 4 e de threads 2). Os blocos têm PID/TID, as partes hachuradas são CPU ociosa e os marcadores indicam fins de quantum. "
  "Os intervalos, em [início, fim), são listados abaixo.")
figura("linha_tempo_cargaB_RR_RR.png")
legenda("fig", "Linha do tempo da Carga B com RR (q = 4) + RR (q = 2).")
mono("; ".join(("[%d,%d) %s" % (s["ini"], s["fim"], "ocioso" if s.get("ocioso") else "P%d/T%d" % (s["pid"], s["tid"]))) for s in lb["segs"]))
nq = lb["eventosQuantum"]
T(f"Nessa execução houve {sum(1 for e in nq if e['tipo']=='fim_quantum_proc')} fins de quantum de processo e {sum(1 for e in nq if e['tipo']=='fim_quantum_thread')} fins de quantum de thread. "
  "Em alguns deles a mesma thread continuou executando (por exemplo, P4/T1 em [16,18) e [18,20), pois é a única thread pronta de P4), e por isso aparecem como intervalos separados.")
la = lt["cargaA_RR_RR"]


H("7.2 Tabelas comparativas das 25 combinações", 2)
T("Para cada carga há duas tabelas, ambas com a identificação da configuração (política de processos e de threads) em todas as linhas. "
  "Abreviações: Prio. = Prioridade, MF = Múltiplas Filas. Em negrito e com fundo verde estão os menores valores de cada coluna de resposta, espera, retorno e trocas.")
for c, nome in (("carga_A", "Carga A"), ("carga_B", "Carga B")):
    L = combos(c)
    mn = {k: min(r[k] for r in L) for k in ("respProc", "respThread", "esperaProc", "esperaThread", "retornoProc", "retornoThread", "trocasProc", "trocasThread")}
    chaves1 = ["respProc", "respThread", "esperaProc", "esperaThread", "retornoProc", "retornoThread"]
    lin = [[CURTO[r["externo"]], CURTO[r["interno"]]] + [f(r[k]) for k in chaves1] for r in L]
    destaque1 = lambda i, j, l: j >= 2 and abs(L[i][chaves1[j - 2]] - mn[chaves1[j - 2]]) < 1e-9
    tabela(["Processos", "Threads", "Resp. proc.", "Resp. thr.", "Espera proc.", "Espera thr.", "Retorno proc.", "Retorno thr."], lin,
           larg=[2.2, 2.2, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0], tam=8.5, destaque=destaque1)
    legenda("tab", f"{nome}: médias de resposta, espera e retorno (u.t.) por nível, quanta {qp} (processos) e {qt} (threads).")
    chaves2 = ["duracao", "utilizacao", "ocupado", "ocioso", "vazaoProc", "vazaoThread", "trocasProc", "trocasThread", "medianaMs"]
    fm = {"duracao": lambda v: str(int(v)), "utilizacao": lambda v: f(v, 1), "ocupado": lambda v: str(int(v)), "ocioso": lambda v: str(int(v)),
          "vazaoProc": lambda v: f(v, 4), "vazaoThread": lambda v: f(v, 4), "trocasProc": lambda v: str(int(v)), "trocasThread": lambda v: str(int(v)), "medianaMs": lambda v: f(v, 4)}
    lin = [[CURTO[r["externo"]], CURTO[r["interno"]]] + [fm[k](r[k]) for k in chaves2] for r in L]
    destaque2 = lambda i, j, l: j >= 2 and chaves2[j - 2] in ("trocasProc", "trocasThread") and abs(L[i][chaves2[j - 2]] - mn[chaves2[j - 2]]) < 1e-9
    tabela(["Proc.", "Threads", "Dur.", "Util. (%)", "Ocup.", "Ocios.", "Vazão proc.", "Vazão thr.", "Trocas proc.", "Trocas thr.", "Tempo real (ms)"], lin,
           larg=[2.0, 1.7, 1.1, 1.3, 1.2, 1.2, 1.5, 1.5, 1.2, 1.2, 1.6], tam=8, destaque=destaque2)
    legenda("tab", f"{nome}: duração, utilização, tempos ocupado e ocioso (u.t.), vazões (por u.t.), trocas e mediana do tempo real por simulação.")

H("7.3 Mapas de calor", 2)
figura("mapa_resposta_processos.png")
legenda("fig", "Resposta média dos processos nas 25 combinações (menor = melhor).")
figura("mapa_resposta_threads.png")
legenda("fig", "Resposta média das threads nas 25 combinações.")
figura("mapa_trocas_thread.png")
legenda("fig", "Trocas de thread nas 25 combinações.")

H("7.4 Teste de quantum", 2)
a2, a8 = sweep("carga_A", "QProc", 2), sweep("carga_A", "QProc", 8)
T("Na Carga A, com RR + RR e quantum de threads fixo em 2, comparamos dois valores do quantum de processos (2 e 8), alterando o parâmetro de um nível só. A tabela traz os valores medidos.")
lin = [["Resposta média dos processos (u.t.)", f(a2["respProc"]), f(a8["respProc"])],
       ["Resposta média das threads (u.t.)", f(a2["respThread"]), f(a8["respThread"])],
       ["Espera média dos processos (u.t.)", f(a2["esperaProc"]), f(a8["esperaProc"])],
       ["Espera média das threads (u.t.)", f(a2["esperaThread"]), f(a8["esperaThread"])],
       ["Trocas de processo", a2["trocasProc"], a8["trocasProc"]],
       ["Trocas de thread", a2["trocasThread"], a8["trocasThread"]],
       ["Duração (u.t.)", a2["duracao"], a8["duracao"]]]
tabela(["Métrica (Carga A, RR + RR, Qthread = 2)", "Qproc = 2", "Qproc = 8"], lin, larg=[8.4, 4, 4], alinh_num=False)
legenda("tab", "Efeito do quantum de processos (dois valores medidos).")
figura("quantum_processos.png")
legenda("fig", "RR + RR: resposta média e trocas ao variar o quantum de processos de 1 a 10 u.t. (quantum de threads = 2). Duas cargas.")
figura("quantum_threads.png")
legenda("fig", "RR + RR: resposta média e trocas ao variar o quantum de threads de 1 a 10 u.t. (quantum de processos = 4). Duas cargas.")
for c, nome in (("carga_A", "Carga A"), ("carga_B", "Carga B")):
    for tipo, rot in (("QProc", "quantum de processos"), ("QThread", "quantum de threads")):
        V = bench["cargas"][c]["varredura" + tipo]
        k = "qProc" if tipo == "QProc" else "qThread"
        lin = [[r[k], f(r["respProc"]), f(r["respThread"]), f(r["esperaProc"]), f(r["esperaThread"]), r["trocasProc"], r["trocasThread"], r["duracao"], f(r["medianaMs"], 4)] for r in V]
        tabela(["Quantum", "Resp. proc.", "Resp. thr.", "Espera proc.", "Espera thr.", "Trocas proc.", "Trocas thr.", "Duração", "Tempo real (ms)"], lin,
               larg=[1.6, 1.8, 1.8, 1.9, 1.9, 1.8, 1.8, 1.7, 2.1], tam=8.5)
        legenda("tab", f"{nome}: RR + RR variando o {rot} ({'threads' if tipo=='QProc' else 'processos'} fixo em {qt if tipo=='QProc' else qp}).")

# ---------------------------------------------------------------- 8 perguntas
H("8. Respostas às perguntas do item 6.2")
rA, rB = mins("carga_A", "respProc"), mins("carga_B", "respProc")
H("Pergunta 1", 3)
T("Qual combinação apresentou a menor resposta média dos processos em cada carga? O resultado foi o mesmo para as threads?")
tA = [r for r in combos("carga_A") if r["externo"] == "RR"]
tB = [r for r in combos("carga_B") if r["externo"] == "RR"]
oA = {r["interno"]: r["respThread"] for r in tA}
oB = {r["interno"]: r["respThread"] for r in tB}
T(f"Nas duas cargas o menor valor veio do Round Robin no nível de processos: {f(rA[0])} u.t. na Carga A e {f(rB[0])} u.t. na Carga B. Como a resposta dos processos não depende da política interna, "
  "as cinco combinações com RR externo empataram (RR + FCFS, RR + SJF, RR + Prioridade, RR + RR e RR + Múltiplas Filas). "
  f"Para as threads o resultado não foi o mesmo: o empate se desfaz e só RR + RR tem a menor resposta média de thread, {f(oA['RR'])} u.t. na Carga A e {f(oB['RR'])} u.t. na Carga B. "
  f"As outras combinações com RR externo ficaram entre {f(min(v for k, v in oA.items() if k != 'RR'))} e {f(max(oA.values()))} u.t. na Carga A e entre {f(min(v for k, v in oB.items() if k != 'RR'))} e {f(max(oB.values()))} u.t. na Carga B. "
  "O RR externo dá a primeira fatia de CPU logo a cada processo, mas só o RR interno faz o mesmo com as threads de dentro do processo.")
H("Pergunta 2", 3)
T("Ao variar somente o algoritmo de processos, quais métricas mais mudaram? O que aconteceu ao variar somente o algoritmo de threads?")
fa = [get("carga_A", e, "FCFS") for e in ORD]
fb = [get("carga_B", e, "FCFS") for e in ORD]
ia = [get("carga_A", "FCFS", i) for i in ORD]
ib = [get("carga_B", "FCFS", i) for i in ORD]
ra = [get("carga_A", "RR", i) for i in ORD]
T(f"Fixando a política interna em FCFS e variando a de processos, na Carga A a resposta média dos processos foi de {f(min(r['respProc'] for r in fa))} a {f(max(r['respProc'] for r in fa))} u.t., "
  f"a espera média dos processos de {f(min(r['esperaProc'] for r in fa))} a {f(max(r['esperaProc'] for r in fa))} u.t. e as trocas de processo de {min(r['trocasProc'] for r in fa)} a {max(r['trocasProc'] for r in fa)}. "
  f"As métricas de thread também mudaram (resposta de {f(min(r['respThread'] for r in fa))} a {f(max(r['respThread'] for r in fa))} u.t. e trocas de thread de {min(r['trocasThread'] for r in fa)} a {max(r['trocasThread'] for r in fa)}). "
  f"Na Carga B o padrão foi o mesmo, com resposta dos processos de {f(min(r['respProc'] for r in fb))} a {f(max(r['respProc'] for r in fb))} u.t. e trocas de processo de {min(r['trocasProc'] for r in fb)} a {max(r['trocasProc'] for r in fb)}. "
  "Duração, utilização, tempos ocupado e ocioso e vazões não mudaram.")
T(f"Variando só a política de threads, as métricas dos processos (resposta, espera, retorno e trocas de processo) ficaram idênticas nas duas cargas, para qualquer política externa. "
  f"O que mudou foram as métricas das threads. Com FCFS externo na Carga A, a resposta média das threads foi de {f(min(r['respThread'] for r in ia))} a {f(max(r['respThread'] for r in ia))} u.t. e as trocas de thread de {min(r['trocasThread'] for r in ia)} a {max(r['trocasThread'] for r in ia)} "
  f"(o RR interno gerou {max(r['trocasThread'] for r in ia)} trocas). Com RR externo, a resposta das threads foi de {f(min(r['respThread'] for r in ra))} a {f(max(r['respThread'] for r in ra))} u.t. "
  "Isso é esperado: a política interna só decide qual thread do processo escolhido executa, então não altera a ordem em que os processos ocupam a CPU nem quando terminam.")
H("Pergunta 3", 3)
T("No teste de quantum, como a alteração do parâmetro afetou a resposta, a espera e as trocas?")
t2, t8 = sweep("carga_A", "QThread", 2), sweep("carga_A", "QThread", 8)
T(f"Na Carga A, com RR + RR e quantum de threads 2, subir o quantum de processos de 2 para 8 u.t. aumentou a resposta média dos processos de {f(a2['respProc'])} para {f(a8['respProc'])} u.t. e a das threads de {f(a2['respThread'])} para {f(a8['respThread'])} u.t. "
  f"A espera média dos processos quase não mudou ({f(a2['esperaProc'])} para {f(a8['esperaProc'])} u.t.), e a das threads foi de {f(a2['esperaThread'])} para {f(a8['esperaThread'])} u.t. "
  f"As trocas caíram: de {a2['trocasProc']} para {a8['trocasProc']} trocas de processo e de {a2['trocasThread']} para {a8['trocasThread']} trocas de thread. "
  "Com quantum maior, cada processo fica mais tempo na CPU, então os últimos demoram mais para começar (resposta maior) e há menos preempções (menos trocas). "
  "Nessa carga a espera quase não mudou: a CPU fica 100% ocupada e o quantum afeta sobretudo quando cada processo começa a executar.")
T(f"Alterando só o quantum de threads (processos fixo em 4), de 2 para 8, a resposta média dos processos ficou em {f(t2['respProc'])} u.t. nos dois casos e as trocas de processo em {t2['trocasProc']}, "
  f"enquanto a resposta média das threads subiu de {f(t2['respThread'])} para {f(t8['respThread'])} u.t. e as trocas de thread caíram de {t2['trocasThread']} para {t8['trocasThread']}. "
  "Na Carga B o efeito é limitado: a partir de 7 u.t. nenhum processo tem demanda maior que o quantum (a maior demanda é 7 u.t.), então os valores deixam de mudar.")
H("Pergunta 4", 3)
T("Quando duas configurações apresentaram a mesma utilização, o que a linha do tempo mostrou sobre a distribuição da espera?")
fc = lt["cargaA_FCFS_FCFS"]
ww = lambda x: " ".join("P%d: %d" % (p["pid"], p["espera"]) for p in x["processos"])
T(f"Na Carga A todas as 25 combinações têm utilização de 100% e duração de {combos('carga_A')[0]['duracao']} u.t., e na Carga B todas têm {f(combos('carga_B')[0]['utilizacao'], 1)}% e duração de {combos('carga_B')[0]['duracao']} u.t. "
  "Mesmo assim a espera é distribuída de modo bem diferente. Na Carga A com FCFS + FCFS, a linha do tempo mostra cada processo rodando até o fim em ordem de chegada, então a espera cresce para quem chega depois "
  f"(espera por processo: {ww(fc)}). Com RR + RR, os processos se revezam, todos começam cedo, mas todos terminam tarde e a espera fica concentrada em valores parecidos "
  f"({ww(la)}). A espera média dos processos foi {f(get('carga_A','FCFS','FCFS')['esperaProc'])} u.t. no FCFS e {f(get('carga_A','RR','RR')['esperaProc'])} u.t. no RR, apesar de o RR ter a menor resposta. "
  "Na Carga B, os intervalos ociosos ([5, 8), [28, 30) e [32, 34)) ocorreram nos mesmos instantes em todas as combinações, porque a CPU só fica ociosa quando não há nenhuma thread pronta, qualquer que seja a política. "
  "Portanto, a política só redistribui a espera nos períodos em que a CPU está ocupada, e a utilização não revela essa diferença.")
H("Pergunta 5", 3)
T("Qual configuração o grupo escolheria para melhorar a resposta da carga analisada? Qual escolheria para reduzir trocas?")
rr1a, rr1b = get("carga_A", "RR", "RR"), get("carga_B", "RR", "RR")
q1a = sweep("carga_A", "QProc", 1)
ff_a, ff_b = get("carga_A", "FCFS", "FCFS"), get("carga_B", "FCFS", "FCFS")
ss_a, ss_b = get("carga_A", "SJF", "SJF"), get("carga_B", "SJF", "SJF")
T(f"Para melhorar a resposta, escolheríamos RR + RR. Foi a única combinação com a menor resposta média de processos e de threads ao mesmo tempo: Carga A, {f(rr1a['respProc'])} u.t. (processos) e {f(rr1a['respThread'])} u.t. (threads), contra {f(ff_a['respProc'])} e {f(ff_a['respThread'])} no FCFS + FCFS; "
  f"Carga B, {f(rr1b['respProc'])} e {f(rr1b['respThread'])} contra {f(ff_b['respProc'])} e {f(ff_b['respThread'])}. Um quantum de processos menor melhora ainda mais (na Carga A, com quantum 1 a resposta dos processos cai para {f(q1a['respProc'])} u.t.), "
  f"mas o custo são as trocas: {q1a['trocasProc']} trocas de processo e {q1a['trocasThread']} de thread nesse caso, contra {rr1a['trocasProc']} e {rr1a['trocasThread']} com quantum 4. Aqui o custo de troca é zero, num sistema real esse custo pesaria.")
T(f"Para reduzir trocas, escolheríamos uma combinação sem quantum nos dois níveis. Várias empatam no mínimo, com {ff_a['trocasProc']} trocas de processo e {ff_a['trocasThread']} de thread na Carga A e {ff_b['trocasProc']} e {ff_b['trocasThread']} na Carga B "
  f"(FCFS + FCFS, SJF + SJF, Prioridade + Prioridade, entre outras). Entre elas preferiríamos SJF + SJF, porque tem as mesmas trocas e uma resposta melhor que a do FCFS + FCFS "
  f"(Carga A: {f(ss_a['respProc'])} contra {f(ff_a['respProc'])} u.t. nos processos; Carga B: {f(ss_b['respProc'])} contra {f(ff_b['respProc'])}). O RR + RR é o que mais troca (Carga A: {rr1a['trocasThread']} trocas de thread; Carga B: {rr1b['trocasThread']}).")
assert min(r["trocasProc"] for r in combos("carga_A")) == ss_a["trocasProc"] and min(r["trocasThread"] for r in combos("carga_A")) == ss_a["trocasThread"]
assert min(r["trocasProc"] for r in combos("carga_B")) == ss_b["trocasProc"] and min(r["trocasThread"] for r in combos("carga_B")) == ss_b["trocasThread"]
assert max(r["trocasThread"] for r in combos("carga_A")) == rr1a["trocasThread"] and max(r["trocasThread"] for r in combos("carga_B")) == rr1b["trocasThread"]

# ---------------------------------------------------------------- 9 análise
H("9. Análise dos resultados")
B(" nos dois níveis, as políticas com quantum (RR e a fila alta do Múltiplas Filas) foram as que favoreceram a resposta, e o RR foi o melhor. As políticas sem preempção têm resposta ruim porque quem chega depois espera o processo atual terminar. "
  f"Entre elas, o SJF e a Prioridade ficaram melhores que o FCFS na Carga A ({f(get('carga_A','SJF','FCFS')['respProc'])} e {f(get('carga_A','PRIO','FCFS')['respProc'])} u.t. contra {f(ff_a['respProc'])}).", "Resposta:")
B(" em cada carga, usar RR no nível de processos deu mais trocas de processo que qualquer outra política externa, e usar RR no nível de threads deu mais trocas de thread que qualquer outra política interna. O custo da resposta rápida é esse. O Múltiplas Filas ficou no meio no nível de processos "
  f"(Carga A: {get('carga_A','MQ','FCFS')['trocasProc']} trocas de processo, contra {ff_a['trocasProc']} no FCFS e {get('carga_A','RR','FCFS')['trocasProc']} no RR), porque só a fila alta (prioridade 1) usa quantum.", "Trocas:")
B(" a Carga A (muita concorrência, quase tudo chega no começo) amplia as diferenças: a resposta média dos processos vai de 8,50 a 28,33 u.t. Na Carga B, com chegadas espalhadas, a fila de prontos costuma ter "
  f"poucos processos, então as políticas ficam mais próximas (resposta dos processos de {f(min(r['respProc'] for r in combos('carga_B')))} a {f(max(r['respProc'] for r in combos('carga_B')))} u.t.) e quantuns grandes viram praticamente FCFS (quantum de processos >= 7).", "Efeito da carga:")
B(" processos e threads respondem a decisões diferentes. O nível externo define as métricas dos processos e a ordem em que eles ocupam a CPU; o nível interno só reordena as threads dentro do tempo que o processo já tem e, por isso, "
  "muda só as métricas das threads e as trocas de thread.", "Processos e threads:")
B(" duração, utilização, tempos ocupado e ocioso e vazões foram iguais em todas as combinações de cada carga, como o enunciado antecipa, pois o simulador não perde tempo de CPU e a CPU só fica ociosa sem trabalho pronto. "
  "Em todas as execuções, o tempo ocupado foi igual à soma das demandas.", "Métricas que não mudam:")
tm = [r["medianaMs"] for c in ("carga_A", "carga_B") for r in combos(c)]
B(f" as medianas ficaram entre {f(min(tm), 4)} e {f(max(tm), 4)} ms por simulação, isto é, poucos microssegundos. As diferenças entre configurações são pequenas e sujeitas a ruído da máquina virtual, "
  "então o grupo não tirou conclusões de desempenho a partir delas.", "Tempo real:")

# ---------------------------------------------------------------- 10 conclusão
H("10. Conclusão")
T("O simulador implementa os cinco algoritmos nos dois níveis, com as regras de interação dos quanta, empates e eventos simultâneos do enunciado, e reproduziu o caso de validação, o exemplo da seção 3.1 e os testes adicionais. "
  "Os resultados mostraram que o nível externo define a resposta, a espera e as trocas dos processos, e que o nível interno só afeta as métricas das threads. "
  "O Round Robin foi a melhor política para a resposta, ao custo de mais trocas de contexto; as políticas sem preempção reduziram as trocas, e o SJF foi a melhor delas na resposta. "
  "Quanto maior o quantum, maior a resposta e menor o número de trocas. A utilização e a vazão foram iguais para todas as políticas, então não servem para diferenciá-las nessas cargas, ao contrário da distribuição da espera, que só aparece na linha do tempo.")
T("Como limitação, as conclusões valem para as duas cargas usadas, que são pequenas e fixas, e as medições de tempo real foram feitas em uma única máquina virtual.")

os.makedirs(os.path.join(RAIZ, "relatorio"), exist_ok=True)
saida = os.path.join(RAIZ, "relatorio", "Relatorio_TP_SO1.docx")
doc.save(saida)
print("salvo em", saida)
