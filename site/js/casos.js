/*
 * Casos de teste do simulador (validação manual, exemplo 3.1 e testes do item 5.1).
 * Usado pelo site (aba Validação) e pelo Node (testes/run_tests.js).
 * Todas as sequências esperadas foram calculadas à mão a partir das regras do enunciado.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./sim.js'));
  else root.Casos = factory(root.Sim);
})(typeof self !== 'undefined' ? self : this, function (Sim) {
  'use strict';

  const T = (a, b, d) => ({ chegada: a, prioridade: b, demanda: d });
  function carga(nome, procs) {
    return {
      nome,
      processos: procs.map(([pid, ch, pr, ths]) => ({
        pid, chegada: ch, prioridade: pr,
        threads: ths.map((x, i) => Object.assign({ tid: i + 1 }, T(x[0], x[1], x[2]))),
      })),
    };
  }

  const casos = [
    {
      id: 'V1', nome: 'Validação manual (seção 5)', situacao: 'Caso calculado pelo professor',
      carga: carga('Validação manual', [[1, 0, 1, [[0, 1, 3], [0, 1, 2]]], [2, 1, 1, [[1, 1, 1]]]]),
      cfg: { externo: 'FCFS', interno: 'FCFS' },
      esperado: '[0,3) P1/T1; [3,5) P1/T2; [5,6) P2/T1',
      conferir: (r) => {
        const e = [];
        const igual = (n, a, b) => { if (a !== b) e.push(n + ': esperado ' + b + ', obtido ' + a); };
        const pr = (pid) => r.processos.find((p) => p.pid === pid);
        const th = (pid, tid) => r.threads.find((t) => t.pid === pid && t.tid === tid);
        [[pr(1), 0, 0, 5], [pr(2), 4, 4, 5], [th(1, 1), 0, 0, 3], [th(1, 2), 3, 3, 5], [th(2, 1), 4, 4, 5]]
          .forEach(([x, rs, es, rt], i) => {
            igual('resposta #' + i, x.resposta, rs); igual('espera #' + i, x.espera, es); igual('retorno #' + i, x.retorno, rt);
          });
        igual('duração', r.duracao, 6); igual('utilização', r.utilizacao, 100);
        igual('vazão proc (x6)', r.vazaoProc * 6, 2); igual('vazão thread (x6)', r.vazaoThread * 6, 3);
        igual('trocas de processo', r.trocasProc, 1); igual('trocas de thread', r.trocasThread, 2);
        return e;
      },
    },
    {
      id: 'V2', nome: 'Exemplo de interação entre quanta (seção 3.1 / tabela 4.1)',
      situacao: 'Quantum externo termina antes do interno; thread retoma com saldo; fim de quantum das duas esferas; novo despacho do mesmo par (PID, TID)',
      carga: carga('Exemplo 3.1', [[1, 0, 1, [[0, 1, 4], [0, 1, 2]]], [2, 0, 1, [[0, 1, 2]]]]),
      cfg: { externo: 'RR', interno: 'RR', qProc: 2, qThread: 3 },
      esperado: '[0,2) P1/T1; [2,4) P2/T1; [4,5) P1/T1; [5,6) P1/T2; [6,7) P1/T2; [7,8) P1/T1',
      conferir: (r) => {
        const e = [];
        const igual = (n, a, b) => { if (a !== b) e.push(n + ': esperado ' + b + ', obtido ' + a); };
        const pr = (pid) => r.processos.find((p) => p.pid === pid);
        const th = (pid, tid) => r.threads.find((t) => t.pid === pid && t.tid === tid);
        // [entidade, primeira, conclusão, resposta, espera, retorno]
        [[pr(1), 0, 8, 0, 2, 8], [pr(2), 2, 4, 2, 2, 4], [th(1, 1), 0, 8, 0, 4, 8], [th(1, 2), 5, 7, 5, 5, 7], [th(2, 1), 2, 4, 2, 2, 4]]
          .forEach(([x, pe, co, rs, es, rt], i) => {
            igual('primeira #' + i, x.primeira, pe); igual('conclusão #' + i, x.conclusao, co);
            igual('resposta #' + i, x.resposta, rs); igual('espera #' + i, x.espera, es); igual('retorno #' + i, x.retorno, rt);
          });
        igual('trocas de processo', r.trocasProc, 2); igual('trocas de thread', r.trocasThread, 4);
        igual('duração', r.duracao, 8); igual('utilização', r.utilizacao, 100);
        return e;
      },
    },
    {
      id: 'T1', nome: 'Chegada durante FCFS', situacao: 'A entidade atual mantém o atendimento; a recém-chegada entra no fim da fila',
      carga: carga('T1', [[1, 0, 1, [[0, 1, 4]]], [2, 1, 1, [[1, 1, 2]]], [3, 2, 1, [[2, 1, 1]]]]),
      cfg: { externo: 'FCFS', interno: 'FCFS' },
      esperado: '[0,4) P1/T1; [4,6) P2/T1; [6,7) P3/T1',
    },
    {
      id: 'T2', nome: 'Chegada de entidade curta durante SJF e empate no SJF',
      situacao: 'A entidade atual não é interrompida; as demandas são comparadas na próxima seleção; empate (P3 e P4 com demanda 3) resolvido pela ordem da fila',
      carga: carga('T2', [[1, 0, 1, [[0, 1, 5]]], [2, 1, 1, [[1, 1, 1]]], [3, 1, 1, [[1, 1, 3]]], [4, 1, 1, [[1, 1, 3]]]]),
      cfg: { externo: 'SJF', interno: 'SJF' },
      esperado: '[0,5) P1/T1; [5,6) P2/T1; [6,9) P3/T1; [9,12) P4/T1',
    },
    {
      id: 'T3', nome: 'SJF de processos considera threads futuras',
      situacao: 'P1 tem T1 (2 u.t., chega em 0) e T2 (8 u.t., chega em 3): soma 10 > P2 (5). P2 deve ser escolhido primeiro',
      carga: carga('T3', [[1, 0, 1, [[0, 1, 2], [3, 1, 8]]], [2, 0, 1, [[0, 1, 5]]]]),
      cfg: { externo: 'SJF', interno: 'FCFS' },
      esperado: '[0,5) P2/T1; [5,7) P1/T1; [7,15) P1/T2',
    },
    {
      id: 'T4', nome: 'Chegada de prioridade maior e empate em Prioridade',
      situacao: 'P2 (prioridade 1) chega durante P1 (prioridade 3) e não causa preempção; P2 e P3 empatam em prioridade 1 e prevalece a ordem de entrada na fila; P4 (prioridade 2) vem depois',
      carga: carga('T4', [[1, 0, 3, [[0, 1, 4]]], [2, 1, 1, [[1, 1, 2]]], [3, 2, 1, [[2, 1, 2]]], [4, 2, 2, [[2, 1, 1]]]]),
      cfg: { externo: 'PRIO', interno: 'PRIO' },
      esperado: '[0,4) P1/T1; [4,6) P2/T1; [6,8) P3/T1; [8,9) P4/T1',
    },
    {
      id: 'T5', nome: 'Chegada no fim de um quantum (nível de processos)',
      situacao: 'P2 chega em 2, quando o quantum de P1 acaba; P2 entra na fila antes de P1',
      carga: carga('T5', [[1, 0, 1, [[0, 1, 4]]], [2, 2, 1, [[2, 1, 2]]]]),
      cfg: { externo: 'RR', interno: 'FCFS', qProc: 2 },
      esperado: '[0,2) P1/T1; [2,4) P2/T1; [4,6) P1/T1',
    },
    {
      id: 'T6', nome: 'Chegada no fim de um quantum (nível de threads)',
      situacao: 'T2 chega em 2, quando o quantum de T1 acaba; T2 entra na fila de threads antes de T1',
      carga: carga('T6', [[1, 0, 1, [[0, 1, 4], [2, 1, 2]]]]),
      cfg: { externo: 'FCFS', interno: 'RR', qThread: 2 },
      esperado: '[0,2) P1/T1; [2,4) P1/T2; [4,6) P1/T1',
    },
    {
      id: 'T7', nome: 'Fim simultâneo dos dois quanta',
      situacao: 'Em t=2 os dois quanta (2 u.t.) acabam juntos: T1 vai ao fim da fila de threads e P1 ao fim da fila de processos. Em t=6, T2 termina junto com o quantum de P1',
      carga: carga('T7', [[1, 0, 1, [[0, 1, 4], [0, 1, 2]]], [2, 0, 1, [[0, 1, 3]]]]),
      cfg: { externo: 'RR', interno: 'RR', qProc: 2, qThread: 2 },
      esperado: '[0,2) P1/T1; [2,4) P2/T1; [4,6) P1/T2; [6,7) P2/T1; [7,9) P1/T1',
    },
    {
      id: 'T8', nome: 'Thread futura e ociosidade',
      situacao: 'T1 executa em [0,2); T2 do mesmo processo só chega em 5; CPU ociosa em [2,5). O intervalo entra no retorno e fica fora da espera',
      carga: carga('T8', [[1, 0, 1, [[0, 1, 2], [5, 1, 3]]]]),
      cfg: { externo: 'FCFS', interno: 'FCFS' },
      esperado: '[0,2) P1/T1; [2,5) ocioso; [5,8) P1/T2',
      conferir: (r) => {
        const e = [];
        const p = r.processos[0];
        if (p.retorno !== 8) e.push('retorno de P1 esperado 8, obtido ' + p.retorno);
        if (p.espera !== 0) e.push('espera de P1 esperada 0, obtida ' + p.espera);
        if (r.ocioso !== 3) e.push('ocioso esperado 3, obtido ' + r.ocioso);
        return e;
      },
    },
    {
      id: 'T9', nome: 'Chegada à fila alta durante atendimento da fila normal (nível de processos)',
      situacao: 'P1 (prioridade 3, fila normal) não é interrompido por P3 e P4 (prioridade 1); ao terminar, a fila alta tem preferência sobre P2 (prioridade 2, chegou antes) e usa RR com quantum 2',
      carga: carga('T9', [[1, 0, 3, [[0, 1, 5]]], [2, 1, 2, [[1, 1, 2]]], [3, 2, 1, [[2, 1, 3]]], [4, 3, 1, [[3, 1, 2]]]]),
      cfg: { externo: 'MQ', interno: 'FCFS', qProc: 2 },
      esperado: '[0,5) P1/T1; [5,7) P3/T1; [7,9) P4/T1; [9,10) P3/T1; [10,12) P2/T1',
    },
    {
      id: 'T10', nome: 'Chegada à fila alta durante atendimento da fila normal (nível de threads)',
      situacao: 'T1 (prioridade 2, fila normal) não é interrompida pela chegada de T2 (prioridade 1); depois T2 é atendida pela fila alta',
      carga: carga('T10', [[1, 0, 1, [[0, 2, 3], [1, 1, 2]]]]),
      cfg: { externo: 'FCFS', interno: 'MQ', qThread: 2 },
      esperado: '[0,3) P1/T1; [3,5) P1/T2',
    },
    {
      id: 'T11', nome: 'Política interna Prioridade (menor valor primeiro)',
      situacao: 'Três threads chegam juntas em P1 com prioridades 3, 1 e 2',
      carga: carga('T11', [[1, 0, 1, [[0, 3, 4], [0, 1, 6], [0, 2, 2]]]]),
      cfg: { externo: 'FCFS', interno: 'PRIO' },
      esperado: '[0,6) P1/T2; [6,8) P1/T3; [8,12) P1/T1',
    },
    {
      id: 'T12', nome: 'Política interna SJF (menor demanda restante primeiro)',
      situacao: 'Mesma carga de T11, escolha pela menor demanda restante',
      carga: carga('T12', [[1, 0, 1, [[0, 3, 4], [0, 1, 6], [0, 2, 2]]]]),
      cfg: { externo: 'FCFS', interno: 'SJF' },
      esperado: '[0,2) P1/T3; [2,6) P1/T1; [6,12) P1/T2',
    },
  ];

  function rodar(c) {
    const S = Sim.preparar(c.carga);
    const r = Sim.simular(S, c.cfg);
    const obtido = Sim.formatarSegs(r);
    const problemas = [];
    if (obtido !== c.esperado) problemas.push('sequência diferente');
    if (c.conferir) problemas.push(...c.conferir(r));
    problemas.push(...Sim.verificar(r));
    return { id: c.id, nome: c.nome, situacao: c.situacao, cfg: Sim.normalizarCfg(c.cfg), carga: c.carga, esperado: c.esperado, obtido, ok: problemas.length === 0, problemas, resultado: r };
  }

  return { casos, rodar, rodarTodos: () => casos.map(rodar) };
});
