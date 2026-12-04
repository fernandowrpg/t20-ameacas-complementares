// Ameaças T20 para Roll20 — roda no contexto da página do Roll20.
// Formato dos dados = "Importar/Exportar ficha" do Grimório do Tormenta20 + campos menace_* (ficha de ameaça).
(function () {
  'use strict';
  if (window.__T20_AMEACAS_LOADED__) return;
  window.__T20_AMEACAS_LOADED__ = true;
  const DATA = window.__T20_AMEACAS__ || [];

  // ---------- utilidades ----------
  function generateUUID() {
    const src = '-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz';
    let seed = new Date().getTime(), a = '';
    while (seed > 0) { a = src.charAt(seed % 64) + a; seed = Math.floor(seed / 64); }
    let b = '';
    while (b.length < 12) b += src.charAt(Math.floor(64 * Math.random()));
    return '-' + a + b;
  }
  let lastId = '';
  function rowId() {
    let id;
    do { id = generateUUID().replace(/_/g, 'Z'); } while (id === lastId);
    lastId = id;
    return id;
  }
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const norm = (s) => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const fetchAttribs = (ch) => new Promise((res) => ch.attribs.fetch({ success: res, error: res }));

  const REP = {
    attacks: 'repeating_attacks', abilities: 'repeating_abilities', powers: 'repeating_powers',
    spells1: 'repeating_spells1', spells2: 'repeating_spells2', spells3: 'repeating_spells3',
    spells4: 'repeating_spells4', spells5: 'repeating_spells5', equipments: 'repeating_equipment',
    extraSkills: 'repeating_skills',
  };
  function toSheet(sheet) {
    const plain = {}, reps = {};
    Object.entries(sheet).forEach(([k, v]) => {
      if (k === 'isJDA') return;
      if (Array.isArray(v)) reps[k] = v.map((o) => ({ ...o }));
      else plain[k] = v;
    });
    return { plain, reps };
  }

  // ---------- escrita na ficha ----------
  // vida_max / mana_max são o MÁXIMO dos atributos vida / mana (a aba de ameaça lê dali).
  const MAX_OF = { vida_max: 'vida', mana_max: 'mana' };
  function setAttr(ch, map, name, value) {
    const base = MAX_OF[name];
    const key = base || name;
    const data = base ? { max: value } : { current: value };
    const a = map[key];
    if (a) a.save(data);
    else map[key] = ch.attribs.create({ name: key, current: value, ...data });
  }

  async function writeCharacter(ch, entry, opts, log) {
    await fetchAttribs(ch);
    const { plain, reps } = toSheet(entry.sheet);
    if (opts.clear) {
      const groups = Object.values(REP);
      const del = ch.attribs.models.filter((a) => groups.some((g) => a.get('name').startsWith(g + '_')));
      log(`Removendo ${del.length} atributos de listas antigas…`);
      del.forEach((a) => a.destroy());
      await sleep(300);
    }
    const map = {};
    ch.attribs.models.forEach((a) => { map[a.get('name')] = a; });
    log('Gravando atributos…');
    Object.keys(plain).filter((k) => !(k in MAX_OF) && k !== 'cstype').forEach((k) => setAttr(ch, map, k, plain[k]));
    Object.keys(MAX_OF).forEach((k) => { if (k in plain) setAttr(ch, map, k, plain[k]); });
    setAttr(ch, map, 'cstype', '1');
    let n = 0;
    for (const [key, group] of Object.entries(REP)) {
      for (const item of reps[key] || []) {
        const id = rowId();
        Object.entries(item).forEach(([f, v]) => { ch.attribs.create({ name: `${group}_${id}_${f}`, current: v }); });
        n++;
        await sleep(2);
      }
    }
    if (opts.rename && ch.get('name') !== entry.meta.nome) ch.save({ name: entry.meta.nome });
    log(`Pronto: ${entry.meta.nome} (${n} itens em listas).`);
  }

  async function createCharacter(name) {
    const ch = window.Campaign.characters.create({ name, inplayerjournals: '', controlledby: '', archived: false });
    for (let i = 0; i < 50 && !(ch && ch.id && ch.attribs); i++) await sleep(100);
    if (!ch || !ch.attribs) throw new Error('Não consegui criar a ficha (é preciso ser Mestre da campanha).');
    return ch;
  }

  function download(obj, name) {
    const a = document.createElement('a');
    a.href = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(obj));
    a.download = name + '.json';
    document.body.appendChild(a); a.click(); a.remove();
  }

  // ---------- interface ----------
  const CSS = `
  #t20a-btn{position:fixed;left:60px;bottom:10px;z-index:100000;background:#8f1010;color:#fff;border:2px solid #f2c14e;border-radius:6px;padding:6px 10px;font:bold 13px sans-serif;cursor:pointer;box-shadow:0 2px 6px #0008}
  #t20a-panel{position:fixed;left:60px;bottom:50px;z-index:100000;width:440px;max-height:78vh;display:none;flex-direction:column;background:#1b1414;color:#eee;border:2px solid #8f1010;border-radius:8px;font:13px sans-serif;box-shadow:0 4px 14px #000a}
  #t20a-panel.open{display:flex}
  #t20a-panel header{background:#8f1010;padding:6px 10px;font-weight:bold;display:flex;justify-content:space-between;align-items:center}
  #t20a-panel header span{cursor:pointer}
  #t20a-panel .row{display:flex;gap:6px;padding:6px 8px;align-items:center}
  #t20a-panel input[type=text],#t20a-panel select{flex:1;background:#2a2020;color:#eee;border:1px solid #555;border-radius:4px;padding:4px;height:auto;margin:0}
  #t20a-list{overflow:auto;flex:1;min-height:120px;max-height:36vh;border-top:1px solid #333;border-bottom:1px solid #333}
  #t20a-list div{padding:4px 8px;cursor:pointer;border-bottom:1px solid #2a2020}
  #t20a-list div:hover{background:#3a2020}
  #t20a-list div.sel{background:#8f1010}
  #t20a-list small{color:#bbb}
  #t20a-info{padding:6px 8px;color:#ddd;min-height:32px}
  #t20a-panel button{background:#8f1010;color:#fff;border:1px solid #f2c14e;border-radius:4px;padding:5px 8px;cursor:pointer}
  #t20a-panel button:disabled{opacity:.5;cursor:default}
  #t20a-panel label{display:flex;gap:4px;align-items:center;margin:0;font-size:12px}
  #t20a-log{padding:4px 8px 8px;color:#f2c14e;font-size:12px;min-height:16px}`;

  function el(tag, attrs = {}, html = '') {
    const e = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
    if (html) e.innerHTML = html;
    return e;
  }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function ndValue(nd) { return nd.startsWith('S') ? (nd === 'S+' ? 22 : 21) : nd === '1/4' ? 0.25 : nd.includes('/') ? 0.5 : parseInt(nd) || 0; }

  function buildUI() {
    document.head.appendChild(el('style', {}, CSS));
    const btn = el('button', { id: 't20a-btn', title: 'Ameaças de Tormenta20 (arraste para mover)' }, 'Ameaças T20');
    const panel = el('div', { id: 't20a-panel' });
    panel.innerHTML = `
      <header>Ameaças de Tormenta20 (${DATA.length}) <span id="t20a-x">✕</span></header>
      <div class="row"><input type="text" id="t20a-q" placeholder="Buscar por nome…"><select id="t20a-rev" style="flex:0 0 170px"><option value="">Todas as fontes</option></select></div>
      <div class="row"><span>ND</span><input type="text" id="t20a-nd" placeholder="ex.: 5 ou 3-8" style="flex:0 0 90px"><span id="t20a-count" style="color:#bbb"></span></div>
      <div id="t20a-list"></div>
      <div id="t20a-info">Selecione uma ameaça.</div>
      <div class="row">
        <label><input type="radio" name="t20a-modo" id="t20a-novo" value="novo" checked> Criar ficha nova</label>
        <label><input type="radio" name="t20a-modo" id="t20a-exist" value="existente"> Importar em ficha existente</label>
      </div>
      <div class="row" id="t20a-target-row" style="display:none"><select id="t20a-target"></select><button id="t20a-ref" title="Atualizar lista de fichas">↻</button></div>
      <div class="row">
        <label><input type="checkbox" id="t20a-clear" checked> Substituir listas da ficha</label>
        <label><input type="checkbox" id="t20a-rename" checked> Renomear ficha</label>
      </div>
      <div class="row"><button id="t20a-go" disabled>Criar ficha com a ameaça</button><button id="t20a-dl" disabled>Baixar JSON (Grimório)</button></div>
      <div id="t20a-log"></div>`;
    const fontes = {};
    DATA.forEach((d) => { fontes[d.meta.fonte] = d.meta.fonte_label; });
    Object.entries(fontes).sort((a, b) => a[1].localeCompare(b[1]))
      .forEach(([id, label]) => panel.querySelector('#t20a-rev').appendChild(el('option', { value: id }, esc(label))));
    document.body.appendChild(btn);
    document.body.appendChild(panel);
    const $ = (id) => panel.querySelector('#' + id);
    let selected = null;
    const log = (m) => { $('t20a-log').textContent = m; };

    function ndFilter() {
      const v = $('t20a-nd').value.trim().replace(',', '.');
      if (!v) return () => true;
      const r = v.match(/^([\d./sS+]+)\s*-\s*([\d./sS+]+)$/);
      const val = (x) => ndValue(String(x).toUpperCase().replace('.5', '1/2'));
      if (r) { const a = val(r[1]), b = val(r[2]); return (nd) => ndValue(nd) >= a && ndValue(nd) <= b; }
      return (nd) => nd.toUpperCase() === v.toUpperCase();
    }
    function renderList() {
      const q = norm($('t20a-q').value.trim()), rev = $('t20a-rev').value, okNd = ndFilter();
      const list = $('t20a-list'); list.innerHTML = '';
      const rows = DATA.map((d, i) => ({ d, i }))
        .filter(({ d }) => (!rev || d.meta.fonte === rev) && (!q || norm(d.meta.nome).includes(q)) && okNd(d.meta.nd))
        .sort((a, b) => ndValue(a.d.meta.nd) - ndValue(b.d.meta.nd) || a.d.meta.nome.localeCompare(b.d.meta.nome));
      $('t20a-count').textContent = `${rows.length} encontradas`;
      rows.slice(0, 400).forEach(({ d, i }) => {
        const pg = d.meta.pagina ? ` p.${d.meta.pagina}` : '';
        const row = el('div', { 'data-i': i }, `<b>${esc(d.meta.nome)}</b> <small>ND ${esc(d.meta.nd)} · ${esc(d.meta.papel || '')} · ${esc(d.meta.fonte)}${pg}</small>`);
        if (selected === i) row.className = 'sel';
        row.onclick = () => { selected = i; renderList(); showInfo(); };
        list.appendChild(row);
      });
    }
    function showInfo() {
      const d = DATA[selected];
      if (!d) return;
      const m = d.meta, s = d.sheet;
      const pg = m.pagina ? `, p. ${m.pagina}` : '';
      $('t20a-info').innerHTML = `<b>${esc(m.nome)}</b> — ND ${esc(m.nd)} · ${esc(m.papel || '')}<br><small>${esc(m.fonte_label)}${pg} · ${esc(m.tipo || '')} · PV ${m.pv} · PM ${m.pm} · Defesa ${m.defesa} · ${s.attacks.length} ataques · ${s.abilities.length} habilidades · ${s.spells1.length} magias</small>`;
      $('t20a-go').disabled = false; $('t20a-dl').disabled = false;
    }
    function renderTargets() {
      const sel = $('t20a-target'); const cur = sel.value;
      sel.innerHTML = '';
      const chars = (window.Campaign && window.Campaign.characters) ? window.Campaign.characters.models.slice() : [];
      chars.sort((a, b) => (a.get('name') || '').localeCompare(b.get('name') || ''))
        .forEach((c) => sel.appendChild(el('option', { value: c.id }, esc(c.get('name') || '(sem nome)'))));
      if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
    }

    // botão arrastável; a posição fica salva neste navegador
    const place = (x, y) => {
      x = Math.max(0, Math.min(window.innerWidth - btn.offsetWidth, x)); y = Math.max(0, Math.min(window.innerHeight - btn.offsetHeight, y));
      btn.style.left = x + 'px'; btn.style.top = y + 'px'; btn.style.bottom = 'auto';
      const pw = 440, ph = Math.min(panel.offsetHeight || 500, window.innerHeight * 0.78);
      panel.style.left = Math.max(0, Math.min(window.innerWidth - pw, x)) + 'px';
      panel.style.bottom = 'auto';
      panel.style.top = Math.max(0, y > ph + 10 ? y - ph - 6 : Math.min(y + btn.offsetHeight + 6, window.innerHeight - ph - 6)) + 'px';
    };
    try { const p = JSON.parse(localStorage.getItem('t20a-pos') || 'null'); if (p) place(p.x, p.y); } catch (e) {}
    let drag = null, moved = false;
    btn.addEventListener('mousedown', (e) => { drag = { dx: e.clientX - btn.offsetLeft, dy: e.clientY - btn.offsetTop }; moved = false; e.preventDefault(); });
    window.addEventListener('mousemove', (e) => { if (!drag) return; moved = true; place(e.clientX - drag.dx, e.clientY - drag.dy); });
    window.addEventListener('mouseup', () => {
      if (drag && moved) { try { localStorage.setItem('t20a-pos', JSON.stringify({ x: btn.offsetLeft, y: btn.offsetTop })); } catch (e) {} }
      drag = null;
    });
    btn.onclick = () => {
      if (moved) { moved = false; return; }
      panel.classList.toggle('open');
      if (panel.classList.contains('open')) { renderTargets(); renderList(); if (btn.style.top) place(btn.offsetLeft, btn.offsetTop); }
    };
    const syncModo = () => {
      const ex = $('t20a-exist').checked;
      $('t20a-target-row').style.display = ex ? 'flex' : 'none';
      $('t20a-go').textContent = ex ? 'Importar na ficha escolhida' : 'Criar ficha com a ameaça';
      $('t20a-rename').parentElement.style.display = ex ? 'flex' : 'none';
      $('t20a-clear').parentElement.style.display = ex ? 'flex' : 'none';
      if (ex) renderTargets();
    };
    $('t20a-novo').onchange = syncModo; $('t20a-exist').onchange = syncModo; syncModo();
    $('t20a-x').onclick = () => panel.classList.remove('open');
    $('t20a-q').oninput = renderList;
    $('t20a-nd').oninput = renderList;
    $('t20a-rev').onchange = renderList;
    $('t20a-ref').onclick = renderTargets;
    $('t20a-dl').onclick = () => {
      const d = DATA[selected]; if (!d) return;
      download(d.sheet, 't20-ameaca-' + norm(d.meta.nome).replace(/[^a-z0-9]+/g, '-'));
    };
    $('t20a-go').onclick = async () => {
      const d = DATA[selected]; if (!d) return;
      const target = $('t20a-exist').checked ? $('t20a-target').value : '__new__';
      if (target === '') { log('Não há fichas na campanha: use "Criar ficha nova".'); return; }
      const opts = { clear: $('t20a-clear').checked, rename: $('t20a-rename').checked };
      let ch;
      try {
        $('t20a-go').disabled = true;
        if (target === '__new__') { log('Criando ficha…'); ch = await createCharacter(d.meta.nome); }
        else {
          ch = window.Campaign.characters.get(target);
          if (!confirm(`Os dados de "${ch.get('name')}" serão substituídos por "${d.meta.nome}". Continuar?`)) { $('t20a-go').disabled = false; return; }
        }
        await writeCharacter(ch, d, opts, log);
        renderTargets();
        log(`Pronto: "${d.meta.nome}" importada. Abra a ficha para conferir.`);
      } catch (e) {
        console.error('[Ameaças T20]', e);
        log('Erro: ' + (e && e.message ? e.message : e));
      } finally { $('t20a-go').disabled = false; }
    };
  }

  (function wait(n) {
    if (window.Campaign && window.Campaign.characters && document.body) buildUI();
    else if (n < 240) setTimeout(() => wait(n + 1), 500);
  })(0);
})();
