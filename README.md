# TP - Benchmark de Gerência de Processos e Threads

Sistemas Operacionais 1 · IFSULDEMINAS - Campus Machado · Prof. Renan
Integrantes: Tobias Silva, Victor Hugo, Hallison e João Eduardo

## Conteúdo da pasta

| Pasta / arquivo | O que é |
|---|---|
| `site/` | O simulador (abrir `site/index.html` no navegador). Núcleo em `site/js/sim.js`. |
| `cargas/` | Cargas em JSON: `validacao`, `exemplo_rr` (seção 3.1), `carga_A` e `carga_B` (benchmark). |
| `testes/` | `run_tests.js` roda os 14 casos de teste e confere as 25 combinações das cargas A e B. |
| `benchmark/` | `benchmark.js` roda as 25 combinações por carga, o teste de quantum e o tempo real. Resultados em `benchmark/resultados/`. |
| `relatorio/Relatorio_TP_SO1.docx` | Relatório técnico. |
| `apresentacao/Apresentacao_TP_SO1.pptx` | Slides. |
| `tools/` | Scripts que geram gráficos, relatório e slides a partir dos resultados. |

## Como usar o site

Não precisa de servidor nem de internet. Abra `site/index.html` em um navegador atual (Chrome, Edge ou Firefox).

1. **Carga:** carregue um exemplo, importe um JSON ou cadastre processos e threads (chegada, prioridade, demanda).
2. **Simulação:** escolha o algoritmo de processos, o de threads e os dois quanta; clique em *Executar simulação*. Aparecem a linha do tempo, os eventos, os dados individuais e as métricas. *Reiniciar* limpa os resultados.
3. **Comparação:** roda as 25 combinações na carga atual, com tabela, mapa de calor e CSV.
4. **Teste de quantum:** gráfico variando o quantum de um nível.
5. **Validação:** executa os 14 casos de teste e compara com o esperado.

Menor número de prioridade = maior prioridade.

## Como reproduzir os resultados

Precisa de Node.js (testado com a versão 22). Na pasta do projeto:

```
node testes/run_tests.js                # testes e conferência das 25 combinações
node benchmark/benchmark.js             # tabelas, teste de quantum e tempo real
node tools/exportar_linha_tempo.js      # linhas do tempo usadas nas figuras
python3 tools/graficos.py               # gráficos (matplotlib)
python3 tools/gerar_relatorio.py        # relatório (python-docx)
python3 tools/gerar_slides.py           # slides (python-pptx)
```

As métricas são determinísticas e saem iguais em qualquer máquina. O tempo real (mediana de 5 medições por configuração) depende do computador, então os valores mudam ao rodar de novo.

Se alterar um arquivo em `cargas/`, rode `node tools/embed_cargas.js` para atualizar os exemplos do site.
