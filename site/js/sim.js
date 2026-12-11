/*
 * Simulador de escalonamento em dois níveis (processos e threads).
 * TP de Sistemas Operacionais 1 - IFSULDEMINAS Campus Machado.
 * Funciona no navegador (window.Sim) e no Node.js (require).
 *
 * Tempo inteiro em u.t., uma CPU, sem E/S, troca de contexto = 0.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Sim = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const ALG_ORDEM = ['FCFS', 'SJF', 'PRIO', 'RR', 'MQ'];
  const ALG_NOME = {
    FCFS: 'FCFS',
    SJF: 'SJF',
    PRIO: 'Prioridade',
    RR: 'Round Robin',
    MQ: 'Múltiplas Filas',
  };
  const INDISP = 0, PRONTO = 1, EXEC = 2, CONC = 3;
  const ESTADO_NOME = ['Indisponível', 'Pronto', 'Em execução', 'Concluído'];

  const ehInt = (x) => Number.isInteger(x);

  /* ---------- validação da carga ---------- */
  function validarCarga(c) {
    const e = [];
    if (!c || !Array.isArray(c.processos) || c.processos.length === 0)
      return ['A carga precisa ter pelo menos um processo.'];
    const pids = new Set();
    c.processos.forEach((p) => {
      const r = 'Processo ' + p.pid;
      if (!ehInt(p.pid) || p.pid < 1) e.push('PID inválido (use inteiro >= 1).');
      if (pids.has(p.pid)) e.push(r + ': PID repetido.');
      pids.add(p.pid);
      if (!ehInt(p.chegada) || p.chegada < 0) e.push(r + ': chegada deve ser inteiro >= 0.');
      if (!ehInt(p.prioridade) || p.prioridade < 1) e.push(r + ': prioridade deve ser inteiro positivo.');
      if (!Array.isArray(p.threads) || p.threads.length === 0) {
        e.push(r + ': o processo precisa ter pelo menos uma thread.');
        return;
      }
      const tids = new Set();
      let soma = 0;
      p.threads.forEach((t) => {
        const rt = r + '/T' + t.tid;
        if (!ehInt(t.tid) || t.tid < 1) e.push(rt + ': TID inválido (use inteiro >= 1).');
        if (tids.has(t.tid)) e.push(rt + ': TID repetido dentro do processo.');
        tids.add(t.tid);
        if (!ehInt(t.chegada) || t.chegada < 0) e.push(rt + ': chegada deve ser inteiro >= 0.');
        else if (ehInt(p.chegada) && t.chegada < p.chegada)
          e.push(rt + ': a thread não pode chegar antes do seu processo.');
        if (!ehInt(t.prioridade) || t.prioridade < 1) e.push(rt + ': prioridade deve ser inteiro positivo.');
        if (!ehInt(t.demanda) || t.demanda < 1) e.push(rt + ': demanda de CPU deve ser inteiro positivo.');
        else soma += t.demanda;
      });
      if (p.demanda !== undefined && p.demanda !== null && p.demanda !== '' && p.demanda !== soma)
        e.push(r + ': demanda informada (' + p.demanda + ') difere da soma das threads (' + soma + ').');
    });
    return e;
  }

  /* ---------- criação dos PCBs e TCBs ---------- */
  function preparar(carga) {
    const erros = validarCarga(carga);
    if (erros.length) throw new Error(erros.join('\n'));
    const procs = [];
    const threads = [];
    carga.processos.forEach((p, i) => {
      const pcb = {
        pid: p.pid, chegada: p.chegada, prioridade: p.prioridade, estado: INDISP,
        threads: [], demanda: 0, restante: 0, primeira: -1, conclusao: -1,
        espera: 0, qSaldo: 0, fila: [], atual: null, ordem: i,
      };
      p.threads.forEach((t, j) => {
        const tcb = {
          tid: t.tid, pid: p.pid, chegada: t.chegada, prioridade: t.prioridade, estado: INDISP,
          demanda: t.demanda, restante: t.demanda, primeira: -1, conclusao: -1,
          espera: 0, qSaldo: 0, proc: pcb, ordem: j,
        };
        pcb.threads.push(tcb);
        pcb.demanda += t.demanda;
        threads.push(tcb);
      });
      pcb.restante = pcb.demanda;
      procs.push(pcb);
    });
    // chegadas de threads em ordem: instante, ordem do processo na carga, ordem da thread
    const pend = threads.slice().sort((a, b) =>
      a.chegada - b.chegada || a.proc.ordem - b.proc.ordem || a.ordem - b.ordem);
    return { nome: carga.nome || '', procs, threads, pend, ptr: 0 };
  }

  // restaura demandas, limpa filas e zera métricas (passo 1 do ciclo)
  function reiniciar(S) {
    for (const p of S.procs) {
      p.estado = INDISP; p.restante = p.demanda; p.primeira = -1; p.conclusao = -1;
      p.espera = 0; p.qSaldo = 0; p.fila = []; p.atual = null;
    }
    for (const t of S.threads) {
      t.estado = INDISP; t.restante = t.demanda; t.primeira = -1; t.conclusao = -1;
      t.espera = 0; t.qSaldo = 0;
    }
    S.ptr = 0;
  }

  function normalizarCfg(cfg) {
    const c = {
      externo: cfg.externo, interno: cfg.interno,
      qProc: cfg.qProc === undefined ? 4 : cfg.qProc,
      qThread: cfg.qThread === undefined ? 2 : cfg.qThread,
    };
    if (!ALG_NOME[c.externo] || !ALG_NOME[c.interno]) throw new Error('Algoritmo desconhecido.');
    if (!ehInt(c.qProc) || c.qProc < 1) throw new Error('O quantum de processos deve ser inteiro >= 1.');
    if (!ehInt(c.qThread) || c.qThread < 1) throw new Error('O quantum de threads deve ser inteiro >= 1.');
    return c;
  }

  // a entidade usa quantum? (RR, ou fila alta de Múltiplas Filas)
  const usaQ = (pol, prio) => pol === 'RR' || (pol === 'MQ' && prio === 1);

  // escolhe a entidade da lista (que está em ordem de entrada na fila de prontos)
  function escolher(pol, lista, restante) {
    if (pol === 'SJF') {
      let b = lista[0];
      for (let i = 1; i < lista.length; i++) if (restante(lista[i]) < restante(b)) b = lista[i];
      return b;
    }
    if (pol === 'PRIO') {
      let b = lista[0];
      for (let i = 1; i < lista.length; i++) if (lista[i].prioridade < b.prioridade) b = lista[i];
      return b;
    }
    if (pol === 'MQ') {
      for (let i = 0; i < lista.length; i++) if (lista[i].prioridade === 1) return lista[i];
      return lista[0];
    }
    return lista[0]; // FCFS e RR: cabeça da fila
  }
  const restP = (p) => p.restante; // processo: soma do restante de todas as threads, inclusive futuras
  const restT = (t) => t.restante;

  /* ---------- núcleo da simulação ---------- */
  function executar(S, cfg) {
    reiniciar(S);
    const ext = cfg.externo, int = cfg.interno, qP = cfg.qProc, qT = cfg.qThread;
    const procs = S.procs, thrs = S.threads, pend = S.pend;
    const prontosP = []; // fila de prontos externa (processos que não estão na CPU)
    const segs = [];
    const eventos = [];
    let t = 0, concl = 0;
    const total = thrs.length;
    let rodando = null;
    let novo = false; // true quando há um novo despacho (processo ou thread)

    function admitir() {
      while (S.ptr < pend.length && pend[S.ptr].chegada <= t) {
        const th = pend[S.ptr++];
        const p = th.proc;
        th.estado = PRONTO;
        p.fila.push(th);
        eventos.push({ t, tipo: 'chegada_thread', pid: p.pid, tid: th.tid });
        if (p.estado === INDISP) { p.estado = PRONTO; prontosP.push(p); }
      }
    }

    admitir();
    while (concl < total) {
      if (!rodando) {
        if (prontosP.length === 0) {
          if (S.ptr >= pend.length) throw new Error('Estado inconsistente: nada pronto e nenhuma chegada futura.');
          const prox = pend[S.ptr].chegada;
          segs.push({ ini: t, fim: prox, ocioso: true });
          t = prox;
          admitir();
          continue;
        }
        const p = escolher(ext, prontosP, restP);
        prontosP.splice(prontosP.indexOf(p), 1);
        rodando = p;
        p.estado = EXEC;
        if (usaQ(ext, p.prioridade)) p.qSaldo = qP; // novo despacho: quantum completo
        novo = true;
      }
      const p = rodando;
      if (!p.atual) {
        const th = escolher(int, p.fila, restT);
        p.atual = th;
        novo = true;
        if (usaQ(int, th.prioridade) && th.qSaldo <= 0) th.qSaldo = qT; // thread suspensa mantém o saldo
      }
      const th = p.atual;
      th.estado = EXEC;

      // quem está pronto sem executar acumula espera nesta unidade
      for (let i = 0; i < thrs.length; i++) if (thrs[i].estado === PRONTO) thrs[i].espera++;
      for (let i = 0; i < procs.length; i++) if (procs[i].estado === PRONTO) procs[i].espera++;

      // executa 1 u.t.
      const t0 = t;
      th.restante--; p.restante--;
      if (th.primeira < 0) th.primeira = t0;
      if (p.primeira < 0) p.primeira = t0;
      const qExt = usaQ(ext, p.prioridade), qInt = usaQ(int, th.prioridade);
      if (qExt) p.qSaldo--;
      if (qInt) th.qSaldo--;
      t++;
      const ult = segs[segs.length - 1];
      if (!novo && ult && !ult.ocioso && ult.pid === p.pid && ult.tid === th.tid && ult.fim === t0) ult.fim = t;
      else segs.push({ ini: t0, fim: t, pid: p.pid, tid: th.tid });
      novo = false;

      // fim do intervalo: conclusões, chegadas, reinserções (seção 3)
      const tFim = th.restante === 0;
      let moverFim = null, reinserir = false;
      if (tFim) {
        th.estado = CONC; th.conclusao = t; concl++;
        p.fila.splice(p.fila.indexOf(th), 1);
        p.atual = null;
        eventos.push({ t, tipo: 'conclusao_thread', pid: p.pid, tid: th.tid });
      }
      if (p.restante === 0) {
        p.estado = CONC; p.conclusao = t; rodando = null;
        eventos.push({ t, tipo: 'conclusao_proc', pid: p.pid });
      } else if (p.fila.length === 0) {
        // todas as threads chegadas terminaram, ainda há threads futuras
        p.estado = INDISP; p.qSaldo = 0; rodando = null;
        eventos.push({ t, tipo: 'sem_thread_pronta', pid: p.pid });
      } else {
        const expExt = qExt && p.qSaldo <= 0;
        const expInt = qInt && th.qSaldo <= 0;
        if (expExt) {
          eventos.push({ t, tipo: 'fim_quantum_proc', pid: p.pid, tid: th.tid, thread_concluiu: tFim });
          if (!tFim) {
            th.estado = PRONTO;
            if (expInt) {
              moverFim = th; p.atual = null;
              eventos.push({ t, tipo: 'fim_quantum_thread', pid: p.pid, tid: th.tid, mesma: false });
            } else {
              p.atual = th; // suspensa com saldo de quantum interno
            }
          }
          reinserir = true; rodando = null;
        } else if (!tFim && expInt) {
          th.estado = PRONTO; moverFim = th; p.atual = null;
          eventos.push({ t, tipo: 'fim_quantum_thread', pid: p.pid, tid: th.tid, mesma: p.fila.length === 1 });
        }
      }
      admitir();
      if (moverFim) { p.fila.splice(p.fila.indexOf(moverFim), 1); p.fila.push(moverFim); }
      if (reinserir) { p.estado = PRONTO; prontosP.push(p); }
    }
    return { segs, eventos };
  }

  /* ---------- métricas (calculadas a partir dos registros) ---------- */
  function calcular(S, cfg, reg) {
    const segs = reg.segs;
    const processos = S.procs.map((p) => ({
      pid: p.pid, chegada: p.chegada, prioridade: p.prioridade, nThreads: p.threads.length,
      demanda: p.demanda, primeira: p.primeira, conclusao: p.conclusao,
      resposta: p.primeira - p.chegada, espera: p.espera, retorno: p.conclusao - p.chegada,
    }));
    const threads = S.threads.map((t) => ({
      pid: t.pid, tid: t.tid, chegada: t.chegada, prioridade: t.prioridade,
      demanda: t.demanda, primeira: t.primeira, conclusao: t.conclusao,
      resposta: t.primeira - t.chegada, espera: t.espera, retorno: t.conclusao - t.chegada,
    }));
    const media = (arr, k) => arr.reduce((a, x) => a + x[k], 0) / arr.length;
    let duracao = 0;
    for (const t of threads) if (t.conclusao > duracao) duracao = t.conclusao;
    let ocupado = 0, ocioso = 0, trocasProc = 0, trocasThread = 0, ant = null;
    for (const s of segs) {
      if (s.ocioso) { ocioso += s.fim - s.ini; ant = null; continue; }
      ocupado += s.fim - s.ini;
      if (ant) {
        if (ant.pid !== s.pid) trocasProc++;
        if (ant.pid !== s.pid || ant.tid !== s.tid) trocasThread++;
      }
      ant = s;
    }
    return {
      cfg, nomeCarga: S.nome, segs, eventos: reg.eventos, processos, threads,
      medias: {
        proc: { resposta: media(processos, 'resposta'), espera: media(processos, 'espera'), retorno: media(processos, 'retorno') },
        thread: { resposta: media(threads, 'resposta'), espera: media(threads, 'espera'), retorno: media(threads, 'retorno') },
      },
      duracao, ocupado, ocioso,
      utilizacao: duracao > 0 ? (100 * ocupado) / duracao : 0,
      totalProc: processos.length, totalThreads: threads.length,
      vazaoProc: processos.length / duracao, vazaoThread: threads.length / duracao,
      trocasProc, trocasThread,
    };
  }

  // roda uma simulação completa (escalonamento + métricas)
  function simular(S, cfg) {
    const c = normalizarCfg(cfg);
    return calcular(S, c, executar(S, c));
  }

  // confere a consistência de um resultado (seção 5 do enunciado)
  function verificar(res) {
    const p = [];
    if (res.ocupado + res.ocioso !== res.duracao) p.push('ocupado + ocioso != duração');
    const somaDem = res.threads.reduce((a, t) => a + t.demanda, 0);
    if (res.ocupado !== somaDem) p.push('tempo ocupado != soma das demandas');
    const exec = {};
    for (const s of res.segs) if (!s.ocioso) exec[s.pid + '/' + s.tid] = (exec[s.pid + '/' + s.tid] || 0) + s.fim - s.ini;
    for (const t of res.threads) {
      if ((exec[t.pid + '/' + t.tid] || 0) !== t.demanda) p.push('thread P' + t.pid + '/T' + t.tid + ' executou tempo diferente da demanda');
      if (t.espera !== t.retorno - t.demanda) p.push('espera != retorno - demanda em P' + t.pid + '/T' + t.tid);
    }
    for (const q of res.processos) {
      if (q.espera > q.retorno - q.demanda) p.push('espera do processo P' + q.pid + ' maior que retorno - demanda');
    }
    return p;
  }

  /* ---------- medição do tempo real (mediana de pelo menos 5 repetições) ---------- */
  const agora = () => performance.now(); // relógio monotônico
  function medirTempoReal(S, cfg, opc) {
    const o = Object.assign({ repeticoes: 5, lote: 200, aquecimento: 20 }, opc || {});
    const c = normalizarCfg(cfg);
    for (let i = 0; i < o.aquecimento; i++) calcular(S, c, executar(S, c));
    const amostras = [];
    for (let r = 0; r < o.repeticoes; r++) {
      const t0 = agora();
      for (let i = 0; i < o.lote; i++) calcular(S, c, executar(S, c)); // reinicia o estado a cada execução
      amostras.push((agora() - t0) / o.lote);
    }
    const ord = amostras.slice().sort((a, b) => a - b);
    const m = ord.length;
    const mediana = m % 2 ? ord[(m - 1) / 2] : (ord[m / 2 - 1] + ord[m / 2]) / 2;
    return { amostras, mediana, lote: o.lote, repeticoes: o.repeticoes };
  }

  /* ---------- utilidades de apresentação ---------- */
  function formatarSegs(res) {
    return res.segs.map((s) => '[' + s.ini + ',' + s.fim + ') ' + (s.ocioso ? 'ocioso' : 'P' + s.pid + '/T' + s.tid)).join('; ');
  }
  function rotuloCfg(c) {
    let s = ALG_NOME[c.externo] + ' (proc.) + ' + ALG_NOME[c.interno] + ' (threads)';
    const q = [];
    if (c.externo === 'RR' || c.externo === 'MQ') q.push('Qproc=' + c.qProc);
    if (c.interno === 'RR' || c.interno === 'MQ') q.push('Qthread=' + c.qThread);
    return q.length ? s + ' [' + q.join(', ') + ']' : s;
  }
  function todasCombinacoes(qProc, qThread) {
    const l = [];
    for (const e of ALG_ORDEM) for (const i of ALG_ORDEM) l.push({ externo: e, interno: i, qProc, qThread });
    return l;
  }

  return {
    ALG_ORDEM, ALG_NOME, ESTADO_NOME, INDISP, PRONTO, EXEC, CONC,
    validarCarga, preparar, executar, calcular, simular, verificar, medirTempoReal,
    formatarSegs, rotuloCfg, todasCombinacoes, normalizarCfg,
  };
});
