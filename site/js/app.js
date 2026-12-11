/* Interface do simulador. A lógica de escalonamento fica em sim.js. */
(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmt = (x, d) => {
    if (d === undefined) d = 2;
    return Number.isInteger(x) ? String(x) : x.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
  };
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const CORES = ['#2e7d32', '#1565c0', '#ef6c00', '#6a1b9a', '#c62828', '#00838f', '#9e9d24', '#ad1457', '#4e342e', '#546e7a'];
  const nomeAlg = (a) => Sim.ALG_NOME[a];

  let carga = clone(window.CARGAS.validacao);
  let ultimo = null; // última execução {r, tr}
  let comp = null; // linhas da comparação

  /* ---------- abas ---------- */
  function irPara(aba) {
    document.querySelectorAll('.abas button').forEach((b) => b.classList.toggle('ativa', b.dataset.aba === aba));
    document.querySelectorAll('.painel').forEach((p) => p.classList.toggle('ativo', p.id === 'aba-' + aba));
  }
  $('#abas').addEventListener('click', (e) => { if (e.target.dataset.aba) irPara(e.target.dataset.aba); });

  ['#alg-ext', '#alg-int', '#qt-ext', '#qt-int'].forEach((id) => {
    $(id).innerHTML = Sim.ALG_ORDEM.map((a) => '<option value="' + a + '">' + nomeAlg(a) + '</option>').join('');
  });
  $('#alg-ext').value = 'RR'; $('#alg-int').value = 'RR';
  $('#qt-ext').value = 'RR'; $('#qt-int').value = 'RR';

  /* ---------- editor da carga ---------- */
  function renderEditor() {
    $('#nome-carga').value = carga.nome || '';
    let h = '';
    carga.processos.forEach((p, i) => {
      const soma = p.threads.reduce((a, t) => a + (Number.isInteger(t.demanda) ? t.demanda : 0), 0);
      h += '<div class="proc" style="border-left-color:' + CORES[i % CORES.length] + '"><div class="proc-topo">' +
        '<label>PID<input type="number" data-p="' + i + '" data-c="pid" value="' + p.pid + '"></label>' +
        '<label>Chegada<input type="number" min="0" data-p="' + i + '" data-c="chegada" value="' + p.chegada + '"></label>' +
        '<label>Prioridade<input type="number" min="1" data-p="' + i + '" data-c="prioridade" value="' + p.prioridade + '"></label>' +
        '<span class="tot">Demanda total: <b>' + soma + '</b> u.t. · ' + p.threads.length + ' thread(s)</span>' +
        '<button data-acao="add-thr" data-p="' + i + '">+ Thread</button>' +
        '<button class="perigo" data-acao="rm-proc" data-p="' + i + '">Remover processo</button></div>' +
        '<table class="thr-tab"><thead><tr><th>TID</th><th>Chegada</th><th>Prioridade</th><th>Demanda de CPU</th><th></th></tr></thead><tbody>';
      p.threads.forEach((t, j) => {
        const c = (campo, min) => '<td><input type="number" min="' + min + '" data-p="' + i + '" data-t="' + j + '" data-c="' + campo + '" value="' + t[campo] + '"></td>';
        h += '<tr>' + c('tid', 1) + c('chegada', 0) + c('prioridade', 1) + c('demanda', 1) +
          '<td><button class="perigo" data-acao="rm-thr" data-p="' + i + '" data-t="' + j + '">×</button></td></tr>';
      });
      h += '</tbody></table></div>';
    });
    $('#editor').innerHTML = h || '<p class="dica">Nenhum processo. Use “+ Processo”.</p>';
    mostrarErros();
  }
  function mostrarErros() {
    const e = Sim.validarCarga(carga);
    const box = $('#erros-carga');
    box.hidden = e.length === 0;
    box.innerHTML = e.length ? '<b>Corrija a carga antes de simular:</b><ul>' + e.map((x) => '<li>' + esc(x) + '</li>').join('') + '</ul>' : '';
  }
  $('#editor').addEventListener('change', (e) => {
    const d = e.target.dataset;
    if (d.c === undefined) return;
    const v = parseInt(e.target.value, 10);
    const p = carga.processos[+d.p];
    delete p.demanda; // a demanda total é sempre recalculada
    if (d.t !== undefined) p.threads[+d.t][d.c] = v; else p[d.c] = v;
    renderEditor();
  });
  $('#editor').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b || !b.dataset.acao) return;
    const p = carga.processos[+b.dataset.p];
    if (b.dataset.acao === 'add-thr') {
      const tid = p.threads.reduce((m, t) => Math.max(m, t.tid || 0), 0) + 1;
      p.threads.push({ tid, chegada: p.chegada, prioridade: 1, demanda: 1 });
    } else if (b.dataset.acao === 'rm-thr') p.threads.splice(+b.dataset.t, 1);
    else if (b.dataset.acao === 'rm-proc') carga.processos.splice(+b.dataset.p, 1);
    delete (p || {}).demanda;
    renderEditor();
  });
  $('#nome-carga').addEventListener('change', (e) => { carga.nome = e.target.value; });
  $('#btn-add-proc').addEventListener('click', () => {
    const pid = carga.processos.reduce((m, p) => Math.max(m, p.pid || 0), 0) + 1;
    carga.processos.push({ pid, chegada: 0, prioridade: 1, threads: [{ tid: 1, chegada: 0, prioridade: 1, demanda: 1 }] });
    renderEditor();
  });
  $('#btn-exemplo').addEventListener('click', () => { carga = clone(window.CARGAS[$('#sel-exemplo').value]); renderEditor(); });
  $('#btn-vazia').addEventListener('click', () => { carga = { nome: 'Nova carga', processos: [] }; renderEditor(); });
  $('#btn-exportar').addEventListener('click', () => {
    const c = clone(carga);
    c.processos.forEach((p) => { p.demanda = p.threads.reduce((a, t) => a + t.demanda, 0); });
    baixar((carga.nome || 'carga').replace(/[^\w\-]+/g, '_') + '.json', JSON.stringify(c, null, 2), 'application/json');
  });
  $('#arq-json').addEventListener('change', (e) => {
    const f = e.target.files[0];
    if (!f) return;
    const rd = new FileReader();
    rd.onload = () => {
      try {
        const c = JSON.parse(rd.result);
        carga = c;
        if (!carga.nome) carga.nome = f.name.replace(/\.json$/i, '');
        renderEditor();
      } catch (err) { alert('Arquivo JSON inválido: ' + err.message); }
    };
    rd.readAsText(f);
    e.target.value = '';
  });
  function baixar(nome, texto, tipo) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([texto], { type: tipo + ';charset=utf-8' }));
    a.download = nome; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  /* ---------- simulação ---------- */
  function lerCfg() {
    return Sim.normalizarCfg({
      externo: $('#alg-ext').value, interno: $('#alg-int').value,
      qProc: parseInt($('#q-proc').value, 10), qThread: parseInt($('#q-thr').value, 10),
    });
  }
  function executarSim() {
    const msg = $('#msg-sim');
    msg.textContent = '';
    const erros = Sim.validarCarga(carga);
    if (erros.length) { msg.textContent = 'A carga tem erros (veja a aba 1).'; mostrarErros(); return; }
    let cfg;
    try { cfg = lerCfg(); } catch (e) { msg.textContent = e.message; return; }
    const S = Sim.preparar(carga);
    const r = Sim.simular(S, cfg);
    const tr = Sim.medirTempoReal(S, cfg, { repeticoes: 5, lote: 200, aquecimento: 20 });
    ultimo = { r, tr };
    renderResultado();
  }
  $('#btn-exec').addEventListener('click', executarSim);
  $('#btn-reset').addEventListener('click', () => {
    ultimo = null; $('#resultado').hidden = true; $('#resultado').innerHTML = '';
    $('#msg-sim').textContent = 'Simulação reiniciada: resultados limpos. A próxima execução restaura as demandas iniciais da carga.';
  });

  function corPid(r, pid) { return CORES[r.processos.findIndex((p) => p.pid === pid) % CORES.length]; }

  function gantt(r) {
    const D = r.duracao;
    const px = Math.max(14, Math.min(44, Math.floor(1100 / D)));
    const L = 12, H = 44, W = L * 2 + D * px, Y = 22;
    let s = '<svg class="gantt" width="' + W + '" height="' + (Y + H + 34) + '" viewBox="0 0 ' + W + ' ' + (Y + H + 34) + '">' +
      '<defs><pattern id="hach" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#f1f1f1"/><line x1="0" y1="0" x2="0" y2="8" stroke="#bbb" stroke-width="3"/></pattern></defs>';
    r.segs.forEach((g) => {
      const x = L + g.ini * px, w = (g.fim - g.ini) * px;
      if (g.ocioso) {
        s += '<rect x="' + x + '" y="' + Y + '" width="' + w + '" height="' + H + '" fill="url(#hach)" stroke="#999"/>' +
          '<text x="' + (x + w / 2) + '" y="' + (Y + H / 2 + 4) + '" text-anchor="middle" font-size="12" fill="#555">ocioso</text>';
      } else {
        const rot = w >= 38 ? 'P' + g.pid + '/T' + g.tid : (w >= 22 ? g.pid + '.' + g.tid : '');
        s += '<rect x="' + x + '" y="' + Y + '" width="' + w + '" height="' + H + '" fill="' + corPid(r, g.pid) + '" stroke="#fff" stroke-width="1.5"><title>[' + g.ini + ', ' + g.fim + ') P' + g.pid + '/T' + g.tid + '</title></rect>' +
          '<text x="' + (x + w / 2) + '" y="' + (Y + H / 2 + 4) + '" text-anchor="middle" font-size="12" fill="#fff" font-weight="600">' + rot + '</text>';
      }
    });
    const passo = px >= 22 ? 1 : (px >= 14 ? 2 : 5);
    for (let t = 0; t <= D; t += passo) {
      s += '<line x1="' + (L + t * px) + '" y1="' + (Y + H) + '" x2="' + (L + t * px) + '" y2="' + (Y + H + 5) + '" stroke="#555"/>' +
        '<text x="' + (L + t * px) + '" y="' + (Y + H + 18) + '" text-anchor="middle" font-size="11" fill="#444">' + t + '</text>';
    }
    r.eventos.forEach((e) => {
      const x = L + e.t * px;
      if (e.tipo === 'fim_quantum_proc') s += '<polygon points="' + (x - 5) + ',4 ' + (x + 5) + ',4 ' + x + ',16" fill="#b71c1c"><title>t=' + e.t + ': fim do quantum do processo P' + e.pid + '</title></polygon>';
      if (e.tipo === 'fim_quantum_thread') s += '<circle cx="' + x + '" cy="10" r="4.5" fill="#f9a825" stroke="#8a5a00"><title>t=' + e.t + ': fim do quantum da thread P' + e.pid + '/T' + e.tid + '</title></circle>';
    });
    return s + '</svg>';
  }

  function textoEvento(e) {
    const T = 'P' + e.pid + (e.tid ? '/T' + e.tid : '');
    switch (e.tipo) {
      case 'chegada_thread': return ['Chegada', 'c', 'chegou a thread ' + T];
      case 'conclusao_thread': return ['Conclusão', 'c', 'a thread ' + T + ' terminou'];
      case 'conclusao_proc': return ['Conclusão', 'c', 'o processo P' + e.pid + ' terminou'];
      case 'sem_thread_pronta': return ['Sem thread pronta', '', 'P' + e.pid + ' perdeu a CPU (aguarda a chegada de uma nova thread)'];
      case 'fim_quantum_proc': return ['Fim de quantum (processo)', 'q', 'quantum de P' + e.pid + ' esgotado' + (e.thread_concluiu ? ' (a thread ' + T + ' acabou de terminar)' : '; a thread ' + T + ' é suspensa') + '; P' + e.pid + ' volta ao fim da fila externa'];
      case 'fim_quantum_thread': return ['Fim de quantum (thread)', 'q', 'quantum de ' + T + ' esgotado; volta ao fim da fila de threads' + (e.mesma ? ' (é a única pronta, a mesma thread continua)' : '')];
      default: return [e.tipo, '', ''];
    }
  }

  function estadoEm(r, t) {
    const seg = r.segs.find((g) => g.ini <= t && t < g.fim);
    const proc = r.processos.map((p) => {
      let st = 'INDISP';
      if (t >= p.conclusao) st = 'CONC';
      else if (seg && !seg.ocioso && seg.pid === p.pid) st = 'EXEC';
      else if (r.threads.some((x) => x.pid === p.pid && x.chegada <= t && x.conclusao > t)) st = 'PRONTO';
      return { p, st, thr: r.threads.filter((x) => x.pid === p.pid).map((x) => {
        let s2 = 'INDISP';
        if (t >= x.conclusao) s2 = 'CONC';
        else if (seg && !seg.ocioso && seg.pid === x.pid && seg.tid === x.tid) s2 = 'EXEC';
        else if (x.chegada <= t) s2 = 'PRONTO';
        return { x, st: s2 };
      }) };
    });
    return { seg, proc };
  }
  const NOME_ST = { INDISP: 'Indisponível', PRONTO: 'Pronto', EXEC: 'Em execução', CONC: 'Concluído' };

  function tabelaEntidades(r) {
    const th = (t, dica) => '<th title="' + esc(dica || '') + '">' + t + '</th>';
    let h = '<div class="nivel-titulo">Processos (PCB)</div><div class="tabela-scroll"><table><thead><tr>' +
      th('PID') + th('Chegada') + th('Prioridade') + th('Threads') + th('Demanda') + th('1ª execução') + th('Conclusão') +
      th('Resposta', '1ª execução − chegada') + th('Espera', 'tempo pronto sem executar') + th('Retorno', 'conclusão − chegada') + '</tr></thead><tbody>';
    r.processos.forEach((p) => {
      h += '<tr><td>P' + p.pid + '</td><td>' + p.chegada + '</td><td>' + p.prioridade + '</td><td>' + p.nThreads + '</td><td>' + p.demanda + '</td><td>' + p.primeira + '</td><td>' + p.conclusao + '</td><td>' + p.resposta + '</td><td>' + p.espera + '</td><td>' + p.retorno + '</td></tr>';
    });
    const mp = r.medias.proc;
    h += '<tr><td><b>Média</b></td><td colspan="6"></td><td><b>' + fmt(mp.resposta) + '</b></td><td><b>' + fmt(mp.espera) + '</b></td><td><b>' + fmt(mp.retorno) + '</b></td></tr></tbody></table></div>';
    h += '<div class="nivel-titulo">Threads (TCB)</div><div class="tabela-scroll"><table><thead><tr>' +
      th('PID') + th('TID') + th('Chegada') + th('Prioridade') + th('Demanda') + th('1ª execução') + th('Conclusão') +
      th('Resposta', '1ª execução − chegada') + th('Espera', 'tempo pronto sem executar') + th('Retorno', 'conclusão − chegada') + '</tr></thead><tbody>';
    r.threads.forEach((t) => {
      h += '<tr><td>P' + t.pid + '</td><td>T' + t.tid + '</td><td>' + t.chegada + '</td><td>' + t.prioridade + '</td><td>' + t.demanda + '</td><td>' + t.primeira + '</td><td>' + t.conclusao + '</td><td>' + t.resposta + '</td><td>' + t.espera + '</td><td>' + t.retorno + '</td></tr>';
    });
    const mt = r.medias.thread;
    h += '<tr><td><b>Média</b></td><td colspan="6"></td><td><b>' + fmt(mt.resposta) + '</b></td><td><b>' + fmt(mt.espera) + '</b></td><td><b>' + fmt(mt.retorno) + '</b></td></tr></tbody></table></div>';
    return h;
  }

  function ambienteNav() {
    return 'JavaScript no navegador · ' + navigator.userAgent + ' · ' + (navigator.hardwareConcurrency || '?') + ' núcleos lógicos (o navegador não informa o modelo do processador)';
  }

  function renderResultado() {
    const { r, tr } = ultimo;
    const c = r.cfg;
    const M = (rot, v, extra) => '<div class="metrica"><span>' + rot + '</span><b>' + v + '</b>' + (extra ? ' <small>' + extra + '</small>' : '') + '</div>';
    const problemas = Sim.verificar(r);
    const somaDem = r.threads.reduce((a, t) => a + t.demanda, 0);
    let h = '<div class="cartao"><h2>Resultado</h2>' +
      '<p><b>Carga:</b> ' + esc(r.nomeCarga || '(sem nome)') + ' · <b>Processos:</b> ' + nomeAlg(c.externo) + ' (quantum ' + c.qProc + ') · <b>Threads:</b> ' + nomeAlg(c.interno) + ' (quantum ' + c.qThread + ')</p>' +
      '<div class="nivel-titulo">Resultados agregados</div><div class="metricas">' +
      M('Duração da simulação', r.duracao + ' u.t.') +
      M('CPU ocupada', r.ocupado + ' u.t.') + M('CPU ociosa', r.ocioso + ' u.t.') +
      M('Utilização da CPU', fmt(r.utilizacao) + '%') +
      M('Vazão de processos', fmt(r.vazaoProc, 4), r.totalProc + '/' + r.duracao + ' proc/u.t.') +
      M('Vazão de threads', fmt(r.vazaoThread, 4), r.totalThreads + '/' + r.duracao + ' thr/u.t.') +
      M('Trocas de processo', r.trocasProc) + M('Trocas de thread', r.trocasThread) +
      M('Tempo real (mediana)', fmt(tr.mediana, 4) + ' ms', 'por simulação') + '</div>' +
      '<div class="nivel-titulo">Médias por nível (u.t.)</div><div class="metricas">' +
      M('Processos · resposta', fmt(r.medias.proc.resposta)) + M('Processos · espera', fmt(r.medias.proc.espera)) + M('Processos · retorno', fmt(r.medias.proc.retorno)) +
      M('Threads · resposta', fmt(r.medias.thread.resposta)) + M('Threads · espera', fmt(r.medias.thread.espera)) + M('Threads · retorno', fmt(r.medias.thread.retorno)) + '</div>' +
      '<p class="dica">Tempo real: mediana de ' + tr.repeticoes + ' medições; cada medição cronometra um lote de ' + tr.lote + ' simulações independentes (estado reiniciado a cada uma) e divide pelo lote. Relógio monotônico (performance.now). ' + esc(ambienteNav()) + '</p>' +
      '<p>' + (problemas.length ? '<span class="falha">Inconsistência: ' + esc(problemas.join('; ')) + '</span>' : '<span class="ok">Conferência OK:</span> ocupado (' + r.ocupado + ') + ocioso (' + r.ocioso + ') = duração (' + r.duracao + '); tempo executado pelas threads = soma das demandas (' + somaDem + '); espera das threads = retorno − demanda.') + '</p></div>';

    // linha do tempo
    h += '<div class="cartao"><h2>Linha do tempo da CPU</h2><div class="gantt-scroll">' + gantt(r) + '</div>' +
      '<div class="legenda">' + r.processos.map((p) => '<span><i style="background:' + corPid(r, p.pid) + '"></i>P' + p.pid + '</span>').join('') +
      '<span><i style="background:#ddd;border:1px solid #999"></i>CPU ociosa</span><span style="color:#b71c1c">▼ fim de quantum do processo</span><span style="color:#8a5a00">● fim de quantum da thread</span></div>' +
      '<div class="tabela-scroll" style="max-height:260px;margin-top:8px"><table><thead><tr><th>Intervalo [início, fim)</th><th>Duração</th><th class="txt">CPU (PID/TID)</th></tr></thead><tbody>' +
      r.segs.map((g) => '<tr><td>[' + g.ini + ', ' + g.fim + ')</td><td>' + (g.fim - g.ini) + '</td><td class="txt">' + (g.ocioso ? '<i>CPU ociosa</i>' : 'P' + g.pid + ' / T' + g.tid) + '</td></tr>').join('') +
      '</tbody></table></div>';

    // estados no instante t
    h += '<div class="nivel-titulo">Estados no instante t</div><div>t = <b id="t-val">0</b> (intervalo [t, t+1))</div><input type="range" id="t-slider" min="0" max="' + (r.duracao - 1) + '" value="0"><div id="estados"></div></div>';

    // eventos
    h += '<div class="cartao"><h2>Eventos</h2><label style="max-width:260px">Mostrar<select id="ev-filtro"><option value="q">Só fins de quantum</option><option value="todos">Todos os eventos</option></select></label><div class="eventos" id="ev-lista" style="margin-top:8px"></div></div>';

    // tabelas
    h += '<div class="cartao"><h2>Resultados individuais</h2>' + tabelaEntidades(r) + '</div>';

    // explicação de métrica
    const ents = r.processos.map((p) => ({ k: 'P' + p.pid, e: p, proc: true })).concat(r.threads.map((t) => ({ k: 'P' + t.pid + '/T' + t.tid, e: t, proc: false })));
    h += '<div class="cartao"><h2>Como as métricas foram calculadas</h2><label style="max-width:260px">Entidade<select id="ex-ent">' + ents.map((x, i) => '<option value="' + i + '">' + x.k + '</option>').join('') + '</select></label><div id="ex-txt" style="margin-top:8px"></div></div>';

    const box = $('#resultado');
    box.innerHTML = h; box.hidden = false;

    const pintarEstados = () => {
      const t = +$('#t-slider').value;
      $('#t-val').textContent = t;
      const st = estadoEm(r, t);
      $('#estados').innerHTML = '<p class="dica">CPU: ' + (st.seg && !st.seg.ocioso ? '<b>P' + st.seg.pid + '/T' + st.seg.tid + '</b>' : '<b>ociosa</b>') + '</p>' +
        st.proc.map((o) => '<div class="estado-prontos" style="margin:4px 0"><span class="chip ' + o.st + '"><b>P' + o.p.pid + '</b> · ' + NOME_ST[o.st] + '</span>' +
          o.thr.map((q) => '<span class="chip ' + q.st + '">T' + q.x.tid + ' · ' + NOME_ST[q.st] + '</span>').join('') + '</div>').join('');
    };
    $('#t-slider').addEventListener('input', pintarEstados); pintarEstados();

    const pintarEv = () => {
      const so = $('#ev-filtro').value === 'q';
      const ev = r.eventos.filter((e) => !so || e.tipo === 'fim_quantum_proc' || e.tipo === 'fim_quantum_thread');
      $('#ev-lista').innerHTML = ev.length ? '<table><thead><tr><th>t</th><th class="txt">Evento</th><th class="txt">Descrição</th></tr></thead><tbody>' +
        ev.map((e) => { const x = textoEvento(e); return '<tr><td>' + e.t + '</td><td class="txt"><span class="tag ' + x[1] + '">' + x[0] + '</span></td><td class="txt">' + esc(x[2]) + '</td></tr>'; }).join('') + '</tbody></table>'
        : '<p class="dica" style="padding:8px">Nenhum evento deste tipo nesta execução (a política escolhida não usa quantum).</p>';
    };
    $('#ev-filtro').addEventListener('change', pintarEv);
    $('#ev-filtro').value = r.eventos.some((e) => e.tipo.startsWith('fim_quantum')) ? 'q' : 'todos'; pintarEv();

    const pintarEx = () => {
      const x = ents[+$('#ex-ent').value], e = x.e;
      let t = '<p>Resposta = 1ª execução − chegada = ' + e.primeira + ' − ' + e.chegada + ' = <b>' + e.resposta + '</b> u.t.</p>' +
        '<p>Retorno = conclusão − chegada = ' + e.conclusao + ' − ' + e.chegada + ' = <b>' + e.retorno + '</b> u.t.</p>';
      if (x.proc) t += '<p>Espera = tempo acumulado no estado pronto sem executar = <b>' + e.espera + '</b> u.t. (retorno − demanda = ' + (e.retorno - e.demanda) + '; a diferença é o período sem thread pronta, que fica fora da espera).</p>';
      else t += '<p>Espera = tempo acumulado no estado pronto sem executar = <b>' + e.espera + '</b> u.t. (conferência: retorno − demanda = ' + e.retorno + ' − ' + e.demanda + ' = ' + (e.retorno - e.demanda) + ').</p>';
      $('#ex-txt').innerHTML = t;
    };
    $('#ex-ent').addEventListener('change', pintarEx); pintarEx();
  }

  /* ---------- comparação ---------- */
  const COLS = [
    ['respProc', 'Resp. proc.'], ['respThread', 'Resp. thr.'], ['esperaProc', 'Espera proc.'], ['esperaThread', 'Espera thr.'],
    ['retornoProc', 'Retorno proc.'], ['retornoThread', 'Retorno thr.'], ['duracao', 'Duração'], ['utilizacao', 'Util. (%)'],
    ['ocupado', 'Ocupado'], ['ocioso', 'Ocioso'], ['vazaoProc', 'Vazão proc.'], ['vazaoThread', 'Vazão thr.'],
    ['trocasProc', 'Trocas proc.'], ['trocasThread', 'Trocas thr.'], ['medianaMs', 'Tempo real (ms)'],
  ];
  const MIN_MELHOR = ['respProc', 'respThread', 'esperaProc', 'esperaThread', 'retornoProc', 'retornoThread', 'trocasProc', 'trocasThread'];

  function rodarComparacao() {
    const msg = $('#msg-comp'); msg.textContent = '';
    if (Sim.validarCarga(carga).length) { msg.textContent = 'A carga tem erros (veja a aba 1).'; return; }
    const qProc = parseInt($('#c-qproc').value, 10), qThread = parseInt($('#c-qthr').value, 10);
    let S;
    try { Sim.normalizarCfg({ externo: 'RR', interno: 'RR', qProc, qThread }); S = Sim.preparar(carga); } catch (e) { msg.textContent = e.message; return; }
    const linhas = Sim.todasCombinacoes(qProc, qThread).map((cfg) => {
      const r = Sim.simular(S, cfg);
      const t = Sim.medirTempoReal(S, cfg, { repeticoes: 5, lote: 100, aquecimento: 20 });
      return {
        cfg, externo: cfg.externo, interno: cfg.interno,
        respProc: r.medias.proc.resposta, respThread: r.medias.thread.resposta,
        esperaProc: r.medias.proc.espera, esperaThread: r.medias.thread.espera,
        retornoProc: r.medias.proc.retorno, retornoThread: r.medias.thread.retorno,
        duracao: r.duracao, utilizacao: r.utilizacao, ocupado: r.ocupado, ocioso: r.ocioso,
        vazaoProc: r.vazaoProc, vazaoThread: r.vazaoThread, trocasProc: r.trocasProc, trocasThread: r.trocasThread, medianaMs: t.mediana,
      };
    });
    comp = { linhas, nome: carga.nome, qProc, qThread };
    $('#btn-csv').disabled = false;
    renderComparacao();
  }
  function renderComparacao() {
    const { linhas, nome, qProc, qThread } = comp;
    const mins = {};
    MIN_MELHOR.forEach((k) => { mins[k] = Math.min(...linhas.map((l) => l[k])); });
    let h = '<div class="cartao"><h2>Tabela comparativa · ' + esc(nome || 'carga') + '</h2><p class="dica">Quantum de processos = ' + qProc + ', quantum de threads = ' + qThread + '. Em verde, o menor valor de cada coluna. Clique em “Ver” para abrir a linha do tempo daquela combinação.</p>' +
      '<div class="tabela-scroll"><table><thead><tr><th class="txt">Processos</th><th class="txt">Threads</th>' + COLS.map((c) => '<th>' + c[1] + '</th>').join('') + '<th></th></tr></thead><tbody>';
    linhas.forEach((l, i) => {
      h += '<tr><td class="txt">' + nomeAlg(l.externo) + '</td><td class="txt">' + nomeAlg(l.interno) + '</td>' +
        COLS.map((c) => {
          const v = l[c[0]];
          const dig = c[0].startsWith('vazao') ? 4 : (c[0] === 'medianaMs' ? 4 : 2);
          const melhor = MIN_MELHOR.includes(c[0]) && Math.abs(v - mins[c[0]]) < 1e-9;
          return '<td' + (melhor ? ' class="ok"' : '') + '>' + fmt(v, dig) + '</td>';
        }).join('') + '<td><button data-ver="' + i + '">Ver</button></td></tr>';
    });
    h += '</tbody></table></div><p class="dica">Tempo real: mediana de 5 medições (lote de 100 simulações cada). ' + esc(ambienteNav()) + '</p></div>';
    h += '<div class="cartao"><h2>Mapa de calor (linhas = processos, colunas = threads)</h2><label style="max-width:260px">Métrica<select id="heat-m">' +
      MIN_MELHOR.concat(['medianaMs']).map((k) => '<option value="' + k + '">' + COLS.find((c) => c[0] === k)[1] + '</option>').join('') + '</select></label><div id="heat" style="margin-top:10px"></div></div>';
    const box = $('#comp-res'); box.innerHTML = h; box.hidden = false;
    const pintar = () => {
      const k = $('#heat-m').value, vs = linhas.map((l) => l[k]), mn = Math.min(...vs), mx = Math.max(...vs);
      let t = '<table class="heat"><thead><tr><th class="txt">Processos \\ Threads</th>' + Sim.ALG_ORDEM.map((a) => '<th>' + nomeAlg(a) + '</th>').join('') + '</tr></thead><tbody>';
      Sim.ALG_ORDEM.forEach((e) => {
        t += '<tr><td class="txt"><b>' + nomeAlg(e) + '</b></td>';
        Sim.ALG_ORDEM.forEach((i) => {
          const v = linhas.find((l) => l.externo === e && l.interno === i)[k];
          const f = mx > mn ? (v - mn) / (mx - mn) : 0;
          const cor = 'hsl(' + Math.round(130 - 110 * f) + ',65%,' + Math.round(82 - 14 * f) + '%)';
          t += '<td style="background:' + cor + '">' + fmt(v, k === 'medianaMs' ? 4 : 2) + '</td>';
        });
        t += '</tr>';
      });
      $('#heat').innerHTML = t + '</tbody></table><p class="dica">Verde = menor valor (melhor), laranja = maior.</p>';
    };
    $('#heat-m').addEventListener('change', pintar); pintar();
  }
  $('#btn-comp').addEventListener('click', rodarComparacao);
  $('#comp-res').addEventListener('click', (e) => {
    if (e.target.dataset.ver === undefined) return;
    const l = comp.linhas[+e.target.dataset.ver];
    $('#alg-ext').value = l.externo; $('#alg-int').value = l.interno;
    $('#q-proc').value = comp.qProc; $('#q-thr').value = comp.qThread;
    irPara('sim'); executarSim();
  });
  $('#btn-csv').addEventListener('click', () => {
    const cab = ['processos', 'threads'].concat(COLS.map((c) => c[1]));
    const f = (v) => (typeof v === 'number' ? String(+v.toFixed(6)).replace('.', ',') : v);
    const ls = [cab.join(';')].concat(comp.linhas.map((l) => [nomeAlg(l.externo), nomeAlg(l.interno)].concat(COLS.map((c) => f(l[c[0]]))).join(';')));
    baixar('comparacao_25_combinacoes.csv', '﻿' + ls.join('\n') + '\n', 'text/csv');
  });

  /* ---------- gráfico de linhas (SVG) ---------- */
  function lineChart(o) {
    const W = 720, H = 360, m = { l: 58, r: 24, t: 40, b: 52 };
    const all = o.series.flatMap((s) => s.ys);
    let ymax = Math.max(...all, 1);
    const pas = Math.pow(10, Math.floor(Math.log10(ymax)));
    const unit = [1, 2, 2.5, 5, 10].map((k) => k * pas).find((k) => ymax / k <= 6) || pas * 10;
    ymax = Math.ceil(ymax / unit) * unit;
    const X = (i) => m.l + (o.xs.length === 1 ? 0 : (i * (W - m.l - m.r)) / (o.xs.length - 1));
    const Y = (v) => H - m.b - (v / ymax) * (H - m.t - m.b);
    let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" style="max-width:' + W + 'px"><text x="' + W / 2 + '" y="20" text-anchor="middle" font-size="14" font-weight="600">' + esc(o.titulo) + '</text>';
    for (let v = 0; v <= ymax + 1e-9; v += unit) {
      s += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="#e3e8e5"/><text x="' + (m.l - 8) + '" y="' + (Y(v) + 4) + '" text-anchor="end" font-size="11" fill="#444">' + fmt(+v.toFixed(4), 1).replace(',0', '') + '</text>';
    }
    o.xs.forEach((x, i) => { s += '<text x="' + X(i) + '" y="' + (H - m.b + 16) + '" text-anchor="middle" font-size="11" fill="#444">' + x + '</text>'; });
    s += '<line x1="' + m.l + '" x2="' + m.l + '" y1="' + m.t + '" y2="' + (H - m.b) + '" stroke="#555"/><line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + (H - m.b) + '" y2="' + (H - m.b) + '" stroke="#555"/>' +
      '<text x="' + W / 2 + '" y="' + (H - 10) + '" text-anchor="middle" font-size="12">' + esc(o.xRot) + '</text>' +
      '<text transform="translate(14 ' + H / 2 + ') rotate(-90)" text-anchor="middle" font-size="12">' + esc(o.yRot) + '</text>';
    o.series.forEach((se, k) => {
      const cor = CORES[k === 0 ? 1 : 4];
      s += '<polyline fill="none" stroke="' + cor + '" stroke-width="2.5" points="' + se.ys.map((v, i) => X(i) + ',' + Y(v)).join(' ') + '"/>';
      se.ys.forEach((v, i) => { s += '<circle cx="' + X(i) + '" cy="' + Y(v) + '" r="3.5" fill="' + cor + '"><title>' + esc(se.nome) + ' · quantum ' + o.xs[i] + ': ' + fmt(v) + '</title></circle>'; });
      s += '<rect x="' + (m.l + 10 + k * 190) + '" y="' + (m.t - 4) + '" width="12" height="12" fill="' + cor + '"/><text x="' + (m.l + 28 + k * 190) + '" y="' + (m.t + 6) + '" font-size="12">' + esc(se.nome) + '</text>';
    });
    return s + '</svg>';
  }

  function rodarQuantum() {
    const msg = $('#msg-qt'); msg.textContent = '';
    if (Sim.validarCarga(carga).length) { msg.textContent = 'A carga tem erros (veja a aba 1).'; return; }
    const ext = $('#qt-ext').value, int = $('#qt-int').value, nivel = $('#qt-nivel').value, met = $('#qt-metrica').value;
    const fixo = parseInt($('#qt-fixo').value, 10), a = parseInt($('#qt-min').value, 10), b = parseInt($('#qt-max').value, 10);
    if (![fixo, a, b].every((x) => Number.isInteger(x) && x >= 1) || b < a || b - a > 60) { msg.textContent = 'Use quanta inteiros >= 1, com final >= inicial (no máximo 60 valores).'; return; }
    const S = Sim.preparar(carga);
    const xs = [], linhas = [];
    for (let q = a; q <= b; q++) {
      const cfg = { externo: ext, interno: int, qProc: nivel === 'proc' ? q : fixo, qThread: nivel === 'thread' ? q : fixo };
      linhas.push(Sim.simular(S, cfg)); xs.push(q);
    }
    const get = (r, nivelEnt) => (met === 'trocas' ? (nivelEnt === 'p' ? r.trocasProc : r.trocasThread) : r.medias[nivelEnt === 'p' ? 'proc' : 'thread'][met]);
    const rot = { resposta: 'Resposta média (u.t.)', espera: 'Espera média (u.t.)', retorno: 'Retorno médio (u.t.)', trocas: 'Trocas (contagem)' }[met];
    const series = [
      { nome: met === 'trocas' ? 'Trocas de processo' : 'Processos', ys: linhas.map((r) => get(r, 'p')) },
      { nome: met === 'trocas' ? 'Trocas de thread' : 'Threads', ys: linhas.map((r) => get(r, 't')) },
    ];
    const xr = nivel === 'proc' ? 'Quantum de processos (u.t.)' : 'Quantum de threads (u.t.)';
    let h = '<div class="cartao"><h2>' + esc(carga.nome || 'Carga') + ' · ' + nomeAlg(ext) + ' (proc.) + ' + nomeAlg(int) + ' (thr.), quantum do outro nível = ' + fixo + '</h2>' +
      lineChart({ titulo: rot + ' × ' + xr.toLowerCase(), xs, series, xRot: xr, yRot: rot }) +
      '<div class="tabela-scroll" style="margin-top:10px"><table><thead><tr><th>Quantum</th><th>Resp. proc.</th><th>Resp. thr.</th><th>Espera proc.</th><th>Espera thr.</th><th>Trocas proc.</th><th>Trocas thr.</th><th>Duração</th></tr></thead><tbody>' +
      linhas.map((r, i) => '<tr><td>' + xs[i] + '</td><td>' + fmt(r.medias.proc.resposta) + '</td><td>' + fmt(r.medias.thread.resposta) + '</td><td>' + fmt(r.medias.proc.espera) + '</td><td>' + fmt(r.medias.thread.espera) + '</td><td>' + r.trocasProc + '</td><td>' + r.trocasThread + '</td><td>' + r.duracao + '</td></tr>').join('') +
      '</tbody></table></div></div>';
    const box = $('#qt-res'); box.innerHTML = h; box.hidden = false;
  }
  $('#btn-quantum').addEventListener('click', rodarQuantum);

  /* ---------- validação ---------- */
  function descreverCarga(c) {
    return c.processos.map((p) => 'P' + p.pid + ' (chegada ' + p.chegada + ', prioridade ' + p.prioridade + '): ' +
      p.threads.map((t) => 'T' + t.tid + ' [chegada ' + t.chegada + ', prio. ' + t.prioridade + ', demanda ' + t.demanda + ']').join(', ')).join('\n');
  }
  let casosRes = [];
  $('#btn-val').addEventListener('click', () => {
    casosRes = Casos.rodarTodos();
    const okN = casosRes.filter((c) => c.ok).length;
    $('#msg-val').innerHTML = '<b class="' + (okN === casosRes.length ? 'ok' : 'falha') + '">' + okN + ' de ' + casosRes.length + ' casos passaram.</b>';
    $('#val-res').innerHTML = casosRes.map((c, i) => '<div class="caso' + (c.ok ? '' : ' falhou') + '"><b>' + c.id + ' · ' + esc(c.nome) + '</b> <span class="' + (c.ok ? 'ok' : 'falha') + '">' + (c.ok ? 'OK' : 'FALHOU') + '</span>' +
      '<div class="sub">' + esc(c.situacao) + '</div>' +
      '<div><b>Entrada</b><code>' + esc(descreverCarga(c.carga)) + '</code></div>' +
      '<div><b>Políticas:</b> processos = ' + nomeAlg(c.cfg.externo) + ', threads = ' + nomeAlg(c.cfg.interno) + ' · <b>Quanta:</b> processos ' + c.cfg.qProc + ', threads ' + c.cfg.qThread + '</div>' +
      '<div><b>Esperado</b><code>' + esc(c.esperado) + '</code></div><div><b>Obtido</b><code>' + esc(c.obtido) + '</code></div>' +
      (c.problemas.length ? '<div class="falha">' + esc(c.problemas.join('; ')) + '</div>' : '') +
      '<button data-abrir="' + i + '" style="margin-top:6px">Abrir na simulação</button></div>').join('');
  });
  $('#val-res').addEventListener('click', (e) => {
    if (e.target.dataset.abrir === undefined) return;
    const c = casosRes[+e.target.dataset.abrir];
    carga = clone(c.carga); renderEditor();
    $('#alg-ext').value = c.cfg.externo; $('#alg-int').value = c.cfg.interno;
    $('#q-proc').value = c.cfg.qProc; $('#q-thr').value = c.cfg.qThread;
    irPara('sim'); executarSim();
  });

  renderEditor();
})();
