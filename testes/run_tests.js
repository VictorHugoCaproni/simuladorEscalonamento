// Executa os casos de teste e confere a consistência das 25 combinações nas cargas A e B.
// Uso: node testes/run_tests.js
const fs = require('fs');
const path = require('path');
const Sim = require('../site/js/sim.js');
const Casos = require('../site/js/casos.js');

const lista = Casos.rodarTodos();
let falhas = 0;
console.log('== Casos de teste ==');
for (const r of lista) {
  console.log((r.ok ? 'OK    ' : 'FALHOU') + ' ' + r.id + ' - ' + r.nome);
  if (!r.ok) {
    falhas++;
    console.log('   esperado: ' + r.esperado);
    console.log('   obtido:   ' + r.obtido);
    r.problemas.forEach((p) => console.log('   - ' + p));
  }
}

console.log('\n== Consistência das 25 combinações ==');
for (const nome of ['carga_A', 'carga_B']) {
  const carga = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'cargas', nome + '.json'), 'utf8'));
  const S = Sim.preparar(carga);
  let n = 0, ruins = 0;
  for (const cfg of Sim.todasCombinacoes(4, 2)) {
    const r = Sim.simular(S, cfg);
    const p = Sim.verificar(r);
    n++;
    if (p.length) { ruins++; falhas++; console.log('FALHOU ' + nome + ' ' + Sim.rotuloCfg(cfg) + ': ' + p.join('; ')); }
  }
  console.log(nome + ': ' + (n - ruins) + '/' + n + ' combinações consistentes');
}

const saida = lista.map((r) => ({
  id: r.id, nome: r.nome, situacao: r.situacao, cfg: r.cfg, carga: r.carga,
  esperado: r.esperado, obtido: r.obtido, ok: r.ok,
  metricas: {
    processos: r.resultado.processos, threads: r.resultado.threads, duracao: r.resultado.duracao, ocupado: r.resultado.ocupado,
    ocioso: r.resultado.ocioso, utilizacao: r.resultado.utilizacao, vazaoProc: r.resultado.vazaoProc, vazaoThread: r.resultado.vazaoThread,
    trocasProc: r.resultado.trocasProc, trocasThread: r.resultado.trocasThread,
    eventosQuantum: r.resultado.eventos.filter((e) => e.tipo.startsWith('fim_quantum')),
  },
}));
fs.writeFileSync(path.join(__dirname, 'resultado_testes.json'), JSON.stringify(saida, null, 2));
console.log('\n' + (falhas ? falhas + ' falha(s).' : 'Todos os testes passaram.'));
process.exit(falhas ? 1 : 0);
