// Exporta linhas do tempo (intervalos + eventos de quantum) de execuções escolhidas para o relatório.
// Uso: node tools/exportar_linha_tempo.js
const fs = require('fs');
const path = require('path');
const Sim = require('../site/js/sim.js');
const ler = (n) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'cargas', n + '.json'), 'utf8'));

const execs = [
  { id: 'exemplo_rr', carga: 'exemplo_rr', cfg: { externo: 'RR', interno: 'RR', qProc: 2, qThread: 3 } },
  { id: 'cargaB_RR_RR', carga: 'carga_B', cfg: { externo: 'RR', interno: 'RR', qProc: 4, qThread: 2 } },
  { id: 'cargaA_RR_RR', carga: 'carga_A', cfg: { externo: 'RR', interno: 'RR', qProc: 4, qThread: 2 } },
  { id: 'cargaA_FCFS_FCFS', carga: 'carga_A', cfg: { externo: 'FCFS', interno: 'FCFS', qProc: 4, qThread: 2 } },
];
const saida = {};
for (const e of execs) {
  const r = Sim.simular(Sim.preparar(ler(e.carga)), e.cfg);
  saida[e.id] = {
    carga: r.nomeCarga, cfg: r.cfg, segs: r.segs,
    eventosQuantum: r.eventos.filter((x) => x.tipo.startsWith('fim_quantum')),
    processos: r.processos, threads: r.threads, medias: r.medias,
    duracao: r.duracao, trocasProc: r.trocasProc, trocasThread: r.trocasThread,
  };
}
fs.writeFileSync(path.join(__dirname, '..', 'benchmark', 'resultados', 'linhas_do_tempo.json'), JSON.stringify(saida, null, 1));
console.log('linhas do tempo: ' + Object.keys(saida).join(', '));
