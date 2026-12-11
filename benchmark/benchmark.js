// Benchmark: 25 combinações em cada carga, varredura de quantum e tempo real (mediana de 5 repetições).
// Uso: node benchmark/benchmark.js
const fs = require('fs');
const os = require('os');
const path = require('path');
const Sim = require('../site/js/sim.js');

const Q_PROC = 4, Q_THREAD = 2; // quanta padrão das 25 combinações
const QS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; // faixa da varredura de quantum
const TEMPO = { repeticoes: 5, lote: 300, aquecimento: 30 };

const ambiente = {
  linguagem: 'JavaScript (Node.js ' + process.version + ')',
  so: os.type() + ' ' + os.release() + ' (' + os.arch() + ')',
  processador: os.cpus()[0].model + ' (' + os.cpus().length + ' núcleos)',
  relogio: 'performance.now() (monotônico)',
  repeticoes: TEMPO.repeticoes,
  lote: TEMPO.lote,
  data: new Date().toISOString(),
};

function linha(S, cfg) {
  const r = Sim.simular(S, cfg);
  const problemas = Sim.verificar(r);
  if (problemas.length) throw new Error('Inconsistência: ' + Sim.rotuloCfg(cfg) + ' -> ' + problemas.join('; '));
  const t = Sim.medirTempoReal(S, cfg, TEMPO);
  return {
    externo: cfg.externo, interno: cfg.interno, qProc: cfg.qProc, qThread: cfg.qThread,
    respProc: r.medias.proc.resposta, esperaProc: r.medias.proc.espera, retornoProc: r.medias.proc.retorno,
    respThread: r.medias.thread.resposta, esperaThread: r.medias.thread.espera, retornoThread: r.medias.thread.retorno,
    duracao: r.duracao, ocupado: r.ocupado, ocioso: r.ocioso, utilizacao: r.utilizacao,
    vazaoProc: r.vazaoProc, vazaoThread: r.vazaoThread,
    trocasProc: r.trocasProc, trocasThread: r.trocasThread,
    medianaMs: t.mediana, amostrasMs: t.amostras,
  };
}

const saida = { ambiente, qProcPadrao: Q_PROC, qThreadPadrao: Q_THREAD, cargas: {} };
const lerCarga = (nome) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'cargas', nome + '.json'), 'utf8'));

// aquecimento global (o JIT do Node precisa compilar o núcleo antes das medições valerem)
for (let k = 0; k < 5; k++) {
  for (const nome of ['carga_A', 'carga_B']) {
    const S = Sim.preparar(lerCarga(nome));
    for (const cfg of Sim.todasCombinacoes(Q_PROC, Q_THREAD)) Sim.medirTempoReal(S, cfg, { repeticoes: 1, lote: 200, aquecimento: 0 });
  }
}

for (const nome of ['carga_A', 'carga_B']) {
  const carga = lerCarga(nome);
  const S = Sim.preparar(carga);
  const combos = Sim.todasCombinacoes(Q_PROC, Q_THREAD).map((c) => linha(S, c));
  const varProc = QS.map((q) => linha(S, { externo: 'RR', interno: 'RR', qProc: q, qThread: Q_THREAD }));
  const varThread = QS.map((q) => linha(S, { externo: 'RR', interno: 'RR', qProc: Q_PROC, qThread: q }));
  saida.cargas[nome] = { nome: carga.nome, combinacoes: combos, varreduraQProc: varProc, varreduraQThread: varThread };
  console.log(nome + ': ' + combos.length + ' combinações + ' + (varProc.length + varThread.length) + ' pontos de quantum medidos');
}

const dir = path.join(__dirname, 'resultados');
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, 'resultados.json'), JSON.stringify(saida, null, 2));

const cab = ['externo', 'interno', 'qProc', 'qThread', 'respProc', 'esperaProc', 'retornoProc', 'respThread', 'esperaThread', 'retornoThread',
  'duracao', 'ocupado', 'ocioso', 'utilizacao', 'vazaoProc', 'vazaoThread', 'trocasProc', 'trocasThread', 'medianaMs'];
for (const nome of Object.keys(saida.cargas)) {
  const l = [cab.join(';')].concat(saida.cargas[nome].combinacoes.map((r) => cab.map((k) => (typeof r[k] === 'number' ? String(+r[k].toFixed(6)).replace('.', ',') : r[k])).join(';')));
  fs.writeFileSync(path.join(dir, 'combinacoes_' + nome + '.csv'), l.join('\n') + '\n');
}
console.log('Resultados gravados em benchmark/resultados/');
console.log(ambiente.linguagem + ' | ' + ambiente.so + ' | ' + ambiente.processador);
