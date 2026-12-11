// Gera site/js/cargas.js a partir dos JSON da pasta cargas/ (o site abre direto do disco, sem servidor).
// Uso: node tools/embed_cargas.js
const fs = require('fs');
const path = require('path');
const dir = path.join(__dirname, '..', 'cargas');
const obj = {};
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json')).sort()) {
  obj[f.replace('.json', '')] = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
}
const txt = '// Arquivo gerado por tools/embed_cargas.js a partir de cargas/*.json\nwindow.CARGAS = ' + JSON.stringify(obj, null, 1) + ';\n';
fs.writeFileSync(path.join(__dirname, '..', 'site', 'js', 'cargas.js'), txt);
console.log('cargas embutidas: ' + Object.keys(obj).join(', '));
