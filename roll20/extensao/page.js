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
  // Tema do Roll20: usa as variáveis de cor da interface (claro em html / html[data-theme=light], escuro em html.dark),
  // então o painel acompanha a troca de tema. Valores após a vírgula = tema claro, caso a variável não exista.
  // !important onde o CSS do Roll20 sobrescreve (label, input, select, button).
  const CSS = `
  #t20a-btn,#t20a-panel{--t-bg:var(--color-surface-elevated,#fff);--t-bg2:var(--color-surface-modal-footer,#EDF5FA);--t-fg:var(--color-text-default,#141414);--t-fg2:var(--color-text-subtle,#262626);--t-border:var(--color-border-subtle,#CBD0D8);--t-border2:var(--color-border-default,#7A7D82);--t-focus:var(--color-border-focus,#DB85B7);--t-primary:var(--color-action-primary,#B4006A);--t-primary-hover:var(--color-action-primary-hover,#BB1A79);--t-on-primary:var(--color-action-on-primary,#fff);--t-on-secondary:var(--color-action-on-secondary,#B4006A);--t-hover:color-mix(in srgb,var(--t-primary) 12%,transparent);font-family:"Proxima Nova",proxima-nova,ProximaNova-Regular,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
  #t20a-btn.t20a-light,#t20a-panel.t20a-light{--t-bg:#FFFFFF;--t-bg2:#EDF5FA;--t-fg:#141414;--t-fg2:#262626;--t-border:#CBD0D8;--t-border2:#7A7D82;--t-focus:#DB85B7;--t-primary:#B4006A;--t-primary-hover:#BB1A79;--t-on-primary:#FFFFFF;--t-on-secondary:#B4006A}
  #t20a-btn.t20a-dark,#t20a-panel.t20a-dark{--t-bg:#171717;--t-bg2:#111111;--t-fg:#E6E6E6;--t-fg2:#C2C2C2;--t-border:#5A5A5A;--t-border2:#8A8A8A;--t-focus:#D1BBDC;--t-primary:#702C91;--t-primary-hover:#9867B0;--t-on-primary:#FFFFFF;--t-on-secondary:#FFFFFF}
  #t20a-btn{position:fixed;left:60px;bottom:10px;z-index:100000;background:var(--t-primary);color:var(--t-on-primary);border:1px solid var(--t-primary);border-radius:4px;padding:7px 12px;font-size:13px;font-weight:600;line-height:1;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.35)}
  #t20a-btn:hover{background:var(--t-primary-hover)}
  #t20a-panel{position:fixed;left:60px;bottom:50px;z-index:100000;width:460px;max-height:calc(100vh - 60px);display:none;flex-direction:column;background:var(--t-bg);color:var(--t-fg);border:1px solid var(--t-border);border-radius:8px;font-size:13px;line-height:1.35;box-shadow:0 8px 24px rgba(0,0,0,.35);overflow-x:hidden;overflow-y:auto}
  #t20a-panel.open{display:flex}
  #t20a-panel *{box-sizing:border-box}
  /* telas baixas: os botões de importar ficam sempre visíveis; encolhem os filtros (rolam dentro da caixa deles) e a lista */
  #t20a-panel > *{flex-shrink:0}
  #t20a-panel > .filters{flex:0 1 auto;min-height:64px;overflow-y:auto;scrollbar-width:thin}
  #t20a-panel header{cursor:move;user-select:none;background:var(--t-bg);color:var(--t-fg);padding:10px 12px;font-weight:700;font-size:15px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--t-border)}
  #t20a-panel header .acoes{display:flex;align-items:center;gap:8px;font-weight:400}
  #t20a-panel header button.tema{position:relative;width:48px;height:24px !important;padding:0 !important;border-radius:12px !important;background:var(--t-bg2) !important;border:1px solid var(--t-border2) !important;color:var(--t-fg2) !important;font-size:12px !important;line-height:22px !important;cursor:pointer}
  #t20a-panel header button.tema:hover{border-color:var(--t-primary) !important}
  #t20a-panel header button.tema .ic{position:absolute;top:0;width:22px;text-align:center;opacity:.8}
  #t20a-panel header button.tema .sol{left:2px}
  #t20a-panel header button.tema .lua{right:2px}
  #t20a-panel header button.tema::after{content:'';position:absolute;top:2px;left:3px;width:18px;height:18px;border-radius:50%;background:var(--t-primary);transition:left .15s}
  #t20a-panel header button.tema[aria-checked=true]::after{left:25px}
  #t20a-panel #t20a-x{cursor:pointer;padding:0 4px;font-size:16px;color:var(--t-fg2)}
  #t20a-panel #t20a-x:hover{color:var(--t-primary)}
  #t20a-panel .row{display:flex;gap:8px;padding:6px 12px;align-items:center;flex-wrap:wrap;margin:0 !important;width:auto !important}
  #t20a-panel .lbl{color:var(--t-fg2);font-size:12px;font-weight:600;white-space:nowrap}
  #t20a-panel input[type=text],#t20a-panel select{flex:1;min-width:0;background:var(--t-bg) !important;color:var(--t-fg) !important;border:1px solid var(--t-border2) !important;border-radius:4px;padding:5px 7px !important;height:auto !important;margin:0 !important;font:inherit !important;font-size:13px !important;box-shadow:none !important}
  #t20a-panel input[type=text]::placeholder{color:var(--t-fg2);opacity:.75}
  #t20a-panel input[type=text]:focus,#t20a-panel select:focus{outline:none;border-color:var(--t-focus) !important;box-shadow:0 0 0 2px color-mix(in srgb,var(--t-focus) 45%,transparent) !important}
  #t20a-panel select option{background:var(--t-bg);color:var(--t-fg)}
  #t20a-panel .filters{background:var(--t-bg2);border-bottom:1px solid var(--t-border);padding:2px 0}
  #t20a-panel .filters .chips{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;padding-bottom:3px;scrollbar-width:thin}
  #t20a-panel .filters .chips button.chip{flex:0 0 auto}
  #t20a-panel .faixa{position:relative;height:24px;margin:0 9px}
  #t20a-panel .faixa .trilho{position:absolute;left:0;right:0;top:10px;height:4px;border-radius:2px;background:var(--t-border2)}
  #t20a-panel .faixa .trilho span{position:absolute;top:0;bottom:0;border-radius:2px;background:var(--t-primary)}
  #t20a-panel .faixa input[type=range]{position:absolute;left:-9px;width:calc(100% + 18px) !important;top:0;height:24px !important;margin:0 !important;padding:0 !important;border:0 !important;background:none !important;box-shadow:none !important;-webkit-appearance:none;appearance:none;pointer-events:none;outline:none}
  #t20a-panel .faixa input[type=range]::-webkit-slider-runnable-track{background:none;border:0;height:24px}
  #t20a-panel .faixa input[type=range]::-moz-range-track{background:none;border:0}
  #t20a-panel .faixa input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;pointer-events:auto;width:20px;height:20px;margin-top:2px;border-radius:50%;background:var(--t-bg);border:2px solid var(--t-primary);cursor:pointer}
  #t20a-panel .faixa input[type=range]::-moz-range-thumb{pointer-events:auto;width:16px;height:16px;border-radius:50%;background:var(--t-bg);border:2px solid var(--t-primary);cursor:pointer}
  #t20a-panel .faixa input[type=range]:focus-visible::-webkit-slider-thumb{outline:2px solid var(--t-focus);outline-offset:1px}
  #t20a-panel .faixa input[type=range]:focus-visible::-moz-range-thumb{outline:2px solid var(--t-focus);outline-offset:1px}
  #t20a-panel #t20a-nd-txt{display:inline;text-transform:none;letter-spacing:0;font-weight:700;color:var(--t-fg);margin-left:4px}
  #t20a-panel .filters .lbl{min-width:58px}
  #t20a-panel .chips{display:flex;gap:4px;flex-wrap:wrap;flex:1;min-width:0}
    #t20a-panel .filters .row{flex-wrap:nowrap;align-items:center;padding:3px 10px}
  #t20a-panel .filters .row.grupo{flex-direction:column;align-items:stretch;gap:2px;padding:2px 10px}
  #t20a-panel .filters .row.grupo > .lbl{min-width:0;font-size:11px;line-height:16px;text-transform:uppercase;letter-spacing:.04em}
  #t20a-panel .filters .row.grupo > .lbl small{text-transform:none;letter-spacing:0;font-weight:400;opacity:.8}
  #t20a-panel button.chip{background:transparent !important;color:var(--t-fg) !important;border:1px solid var(--t-border2) !important;border-radius:12px !important;padding:0 8px !important;min-height:24px;min-width:24px;font-size:12px !important;font-weight:600 !important;line-height:22px !important}
  #t20a-panel button.chip:hover{background:var(--t-hover) !important;border-color:var(--t-primary) !important}
  #t20a-panel button.chip[aria-pressed=true]{background:var(--t-primary) !important;color:var(--t-on-primary) !important;border-color:var(--t-primary) !important}
  #t20a-panel button.chip small{font-size:11px;font-weight:400;opacity:.85;margin-left:3px}
  #t20a-panel button:focus-visible,#t20a-panel input:focus-visible,#t20a-panel select:focus-visible{outline:2px solid var(--t-focus) !important;outline-offset:1px}
  #t20a-count{color:var(--t-fg2);font-size:12px;margin-left:auto}
  #t20a-panel > #t20a-list{overflow:auto;flex:1 4 240px;min-height:110px;max-height:55vh;background:var(--t-bg)}
  #t20a-list div{padding:5px 12px;cursor:pointer;border-bottom:1px solid var(--t-border);color:var(--t-fg)}
  #t20a-list div:hover{background:var(--t-hover)}
  #t20a-list div.sel{background:var(--t-primary);color:var(--t-on-primary)}
  #t20a-list small{color:var(--t-fg2);font-size:12px}
  #t20a-list div.sel small{color:var(--t-on-primary)}
  #t20a-list .nd{display:inline-block;min-width:34px;text-align:center;margin-right:6px;padding:0 5px;border-radius:9px;background:var(--t-primary);color:var(--t-on-primary);font-size:11px;font-weight:700}
  #t20a-list div.sel .nd{background:var(--t-on-primary);color:var(--t-primary)}
  #t20a-list .vazio{color:var(--t-fg2);cursor:default;font-style:italic}
  #t20a-list .vazio:hover{background:none}
  #t20a-info{padding:8px 12px;color:var(--t-fg);min-height:36px;background:var(--t-bg2);border-top:1px solid var(--t-border);border-bottom:1px solid var(--t-border)}
  #t20a-info small{color:var(--t-fg2)}
  #t20a-panel button{background:var(--t-primary) !important;color:var(--t-on-primary) !important;border:1px solid var(--t-primary) !important;border-radius:4px;padding:6px 12px !important;cursor:pointer;font:inherit !important;font-weight:600 !important;font-size:13px !important;text-shadow:none !important;box-shadow:none !important;height:auto !important;margin:0 !important;line-height:1.2 !important;background-image:none !important}
  #t20a-panel button:hover{background:var(--t-primary-hover) !important;border-color:var(--t-primary-hover) !important}
  #t20a-panel button.sec{background:transparent !important;color:var(--t-on-secondary) !important;border-color:var(--t-border2) !important}
  #t20a-panel button.sec:hover{background:var(--t-hover) !important}
  #t20a-panel .filters button.sec{padding:0 10px !important;min-height:24px;font-size:12px !important}
  #t20a-panel button:disabled{opacity:.45;cursor:default}
  #t20a-panel label{display:flex !important;gap:5px;align-items:center;margin:0 !important;padding:0 !important;font:inherit !important;font-size:13px !important;color:var(--t-fg) !important;font-weight:400 !important;cursor:pointer;width:auto !important}
  #t20a-panel input[type=radio],#t20a-panel input[type=checkbox]{margin:0 !important;accent-color:var(--t-primary);width:15px;height:15px}
  #t20a-log{padding:4px 12px 10px;color:var(--t-on-secondary);font-size:12px;font-weight:600;min-height:18px}`;

  function el(tag, attrs = {}, html = '') {
    const e = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
    if (html) e.innerHTML = html;
    return e;
  }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const ND_ORDEM = ['1/4', '1/2'].concat(Array.from({ length: 20 }, (_, i) => String(i + 1)), ['S', 'S+']);
  function tipoBase(t) {
    const w = norm(String(t || '').split(/[\s(]/)[0]);
    return { humanoide: 'Humanoide', anao: 'Humanoide', monstro: 'Monstro', aberracao: 'Monstro', espirito: 'Espírito', animal: 'Animal', construto: 'Construto', 'morto-vivo': 'Morto-vivo' }[w] || 'Outros';
  }
  // subtipos entre parênteses no tipo: "Monstro (dragão, deus menor) Colossal" → ['dragão', 'deus menor']
  const SUB_SIN = { humana: 'humano', elfa: 'elfo', eiradaan: 'eiradaan', eriadaan: 'eiradaan' };
  function subtipos(t) {
    const m = /\(([^)]*)\)/.exec(String(t || ''));
    if (!m) return [];
    return m[1].split(/\s*,\s*/).map((x) => x.trim().toLowerCase()).filter(Boolean).map((x) => SUB_SIN[x] || x);
  }
  const SEM_SUB = '(sem subtipo)';
  const papelBase = (p) => String(p || 'Solo').split(/\s*·\s*/)[0];
  function ndValue(nd) { return nd.startsWith('S') ? (nd === 'S+' ? 22 : 21) : nd === '1/4' ? 0.25 : nd.includes('/') ? 0.5 : parseInt(nd) || 0; }

  function buildUI() {
    document.head.appendChild(el('style', {}, CSS));
    const btn = el('button', { id: 't20a-btn', title: 'Ameaças de Tormenta20 (arraste para mover)' }, 'Ameaças T20');
    const panel = el('div', { id: 't20a-panel' });
    panel.innerHTML = `
      <header>Ameaças de Tormenta20 (${DATA.length}) <div class="acoes"><button id="t20a-tema" class="tema" role="switch" aria-checked="false" title="Alternar tema claro/escuro"><span class="ic sol">☀</span><span class="ic lua">☾</span></button><span id="t20a-x" title="Fechar">✕</span></div></header>
      <div class="filters">
        <div class="row"><input type="text" id="t20a-q" placeholder="Buscar por nome…"></div>
        <div class="row grupo"><span class="lbl">Fonte</span><div id="t20a-rev" class="chips"></div></div>
        <div class="row grupo"><span class="lbl">Tipo</span><div id="t20a-tipo" class="chips"></div></div>
        <div class="row grupo"><span class="lbl">Subtipo <small id="t20a-sub-dica"></small></span><div id="t20a-sub" class="chips"></div></div>
        <div class="row grupo"><span class="lbl">Categoria</span><div id="t20a-papel" class="chips"></div></div>
        <div class="row grupo"><span class="lbl">ND <output id="t20a-nd-txt" for="t20a-nd-min t20a-nd-max"></output></span><div class="faixa"><div class="trilho"><span id="t20a-nd-sel"></span></div><input type="range" id="t20a-nd-min" min="0" step="1" aria-label="ND mínimo"><input type="range" id="t20a-nd-max" min="0" step="1" aria-label="ND máximo"></div></div>
        <div class="row"><button id="t20a-limpar" class="sec" title="Limpar filtros">Limpar filtros</button><span id="t20a-count"></span></div>
      </div>
      <div id="t20a-list"></div>
      <div id="t20a-info">Selecione uma ameaça.</div>
      <div class="row">
        <label><input type="radio" name="t20a-modo" id="t20a-novo" value="novo" checked> Criar ficha nova</label>
        <label><input type="radio" name="t20a-modo" id="t20a-exist" value="existente"> Importar em ficha existente</label>
      </div>
      <div class="row" id="t20a-target-row" style="display:none"><select id="t20a-target"></select><button id="t20a-ref" class="sec" title="Atualizar lista de fichas">↻</button></div>
      <div class="row">
        <label><input type="checkbox" id="t20a-clear" checked> Substituir listas da ficha</label>
        <label><input type="checkbox" id="t20a-rename" checked> Renomear ficha</label>
      </div>
      <div class="row"><button id="t20a-go" disabled>Criar ficha com a ameaça</button><button id="t20a-dl" class="sec" disabled>Baixar JSON (Grimório)</button></div>
      <div id="t20a-log"></div>`;
    // filtros em toggles: nenhum ligado = sem filtro; vários ligados = qualquer um deles
    const conta = (f) => DATA.reduce((m, d) => { const k = f(d); m[k] = (m[k] || 0) + 1; return m; }, {});
    const chips = (id, itens) => itens.forEach(([v, rot, n, titulo]) => panel.querySelector('#' + id)
      .appendChild(el('button', { class: 'chip', 'data-v': v, 'aria-pressed': 'false', title: titulo || rot }, esc(rot) + (n != null ? `<small>${n}</small>` : ''))));
    const nFonte = conta((d) => d.meta.fonte), rotFonte = {};
    DATA.forEach((d) => { rotFonte[d.meta.fonte] = d.meta.fonte_label; });
    const ordFonte = (f) => (f === 'HB' ? 'z' : f.startsWith('RT') ? 'r' + f.slice(2).padStart(3, '0') : 'a' + f);
    chips('t20a-rev', Object.keys(nFonte).sort((a, b) => ordFonte(a).localeCompare(ordFonte(b))).map((f) => [f, f, nFonte[f], rotFonte[f]]));
    const nTipo = conta((d) => tipoBase(d.meta.tipo));
    chips('t20a-tipo', Object.keys(nTipo).sort((a, b) => (a === 'Outros') - (b === 'Outros') || a.localeCompare(b)).map((t) => [t, t, nTipo[t]]));
    const nPapel = conta((d) => papelBase(d.meta.papel));
    chips('t20a-papel', ['Solo', 'Especial', 'Lacaio'].filter((p) => nPapel[p]).map((p) => [p, p, nPapel[p], `Ameaças ${p}`]));
    const ndsComFicha = new Set(DATA.map((d) => d.meta.nd));
    const NDS = ND_ORDEM.filter((nd) => ndsComFicha.has(nd)), ndIdx = {};
    NDS.forEach((nd, i) => { ndIdx[nd] = i; });
    ['t20a-nd-min', 't20a-nd-max'].forEach((id, k) => { const e = panel.querySelector('#' + id); e.max = NDS.length - 1; e.value = k ? NDS.length - 1 : 0; });
    document.body.appendChild(btn);
    document.body.appendChild(panel);
    const $ = (id) => panel.querySelector('#' + id);
    let selected = null;
    // tema: até o primeiro clique segue o Roll20 (html.dark); depois fica o escolhido, salvo neste navegador
    let tema = null;
    try { tema = localStorage.getItem('t20a-tema'); } catch (e) {}
    if (tema !== 'claro' && tema !== 'escuro') tema = null;
    const temaAtual = () => tema || (document.documentElement.classList.contains('dark') ? 'escuro' : 'claro');
    const aplicaTema = () => {
      [btn, panel].forEach((e) => { e.classList.toggle('t20a-light', tema === 'claro'); e.classList.toggle('t20a-dark', tema === 'escuro'); });
      const escuro = temaAtual() === 'escuro';
      $('t20a-tema').setAttribute('aria-checked', String(escuro));
      $('t20a-tema').title = escuro ? 'Tema escuro (clique para o claro)' : 'Tema claro (clique para o escuro)';
    };
    $('t20a-tema').onclick = () => {
      tema = temaAtual() === 'escuro' ? 'claro' : 'escuro';
      try { localStorage.setItem('t20a-tema', tema); } catch (e) {}
      aplicaTema();
    };
    aplicaTema();
    const log = (m) => { $('t20a-log').textContent = m; };

    const ligados = (id) => new Set([...$(id).querySelectorAll('[aria-pressed=true]')].map((b) => b.dataset.v));
    const passa = (set, v) => !set.size || set.has(v);
    const subsDe = (d) => { const s = subtipos(d.meta.tipo); return s.length ? s : [SEM_SUB]; };
    // subtipos só dos tipos marcados (todos se nenhum), mantendo os que continuam valendo
    function renderSubs() {
      const tipos = ligados('t20a-tipo'), antes = ligados('t20a-sub'), n = {};
      DATA.forEach((d) => { if (passa(tipos, tipoBase(d.meta.tipo))) subsDe(d).forEach((s) => { n[s] = (n[s] || 0) + 1; }); });
      const box = $('t20a-sub'); box.innerHTML = '';
      Object.keys(n).sort((a, b) => (a === SEM_SUB) - (b === SEM_SUB) || n[b] - n[a] || a.localeCompare(b)).forEach((s) => {
        const b = el('button', { class: 'chip', 'data-v': s, 'aria-pressed': String(antes.has(s)), title: s }, esc(s) + `<small>${n[s]}</small>`);
        b.onclick = () => { alterna(b); renderList(); };
        box.appendChild(b);
      });
      $('t20a-sub-dica').textContent = tipos.size ? '' : '(marque um tipo para ver só os dele)';
    }
    function renderList() {
      const q = norm($('t20a-q').value.trim()), fontes = ligados('t20a-rev'), tipos = ligados('t20a-tipo'), subs = ligados('t20a-sub'), papeis = ligados('t20a-papel'), ndLo = +$('t20a-nd-min').value, ndHi = +$('t20a-nd-max').value, ndTodos = ndLo === 0 && ndHi === NDS.length - 1;
      const list = $('t20a-list'); list.innerHTML = '';
      const rows = DATA.map((d, i) => ({ d, i }))
        .filter(({ d }) => passa(fontes, d.meta.fonte) && passa(tipos, tipoBase(d.meta.tipo)) && (!subs.size || subsDe(d).some((x) => subs.has(x))) && passa(papeis, papelBase(d.meta.papel)) && (ndTodos || (ndIdx[d.meta.nd] >= ndLo && ndIdx[d.meta.nd] <= ndHi)) && (!q || norm(d.meta.nome).includes(q)))
        .sort((a, b) => ndValue(a.d.meta.nd) - ndValue(b.d.meta.nd) || a.d.meta.nome.localeCompare(b.d.meta.nome));
      $('t20a-count').textContent = `${rows.length} encontrada${rows.length === 1 ? '' : 's'}`;
      if (!rows.length) list.appendChild(el('div', { class: 'vazio' }, 'Nenhuma ameaça com esses filtros.'));
      rows.slice(0, 400).forEach(({ d, i }) => {
        const pg = d.meta.pagina ? ` p.${d.meta.pagina}` : '';
        const row = el('div', { 'data-i': i }, `<span class="nd">${esc(d.meta.nd)}</span><b>${esc(d.meta.nome)}</b> <small>· ${esc(tipoBase(d.meta.tipo))}${subtipos(d.meta.tipo).length ? ' (' + esc(subtipos(d.meta.tipo).join(', ')) + ')' : ''} · ${esc(d.meta.papel || '')} · ${esc(d.meta.fonte)}${pg}</small>`);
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

    // botão e janela arrastáveis; posições salvas neste navegador. Nenhum dos dois passa por cima do chat
    // (barra lateral direita do Roll20): o limite direito é a borda esquerda dela, quando está aberta.
    const limDir = () => {
      const sb = document.getElementById('rightsidebar');
      if (!sb) return window.innerWidth;
      const b = sb.getBoundingClientRect();
      return b.width > 0 && b.left > 0 && b.left < window.innerWidth ? b.left : window.innerWidth;
    };
    const salva = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
    let janela = null;   // posição escolhida para a janela; null = acompanha o botão
    try { janela = JSON.parse(localStorage.getItem('t20a-janela') || 'null'); } catch (e) {}
    const poeJanela = (x, y) => {
      const w = panel.offsetWidth || 460, h = panel.offsetHeight || 500;
      x = Math.max(0, Math.min(limDir() - w - 4, x)); y = Math.max(0, Math.min(window.innerHeight - h, y));
      panel.style.left = x + 'px'; panel.style.top = y + 'px'; panel.style.bottom = 'auto';
      return { x, y };
    };
    const place = (x, y) => {
      x = Math.max(0, Math.min(limDir() - btn.offsetWidth - 4, x)); y = Math.max(0, Math.min(window.innerHeight - btn.offsetHeight, y));
      btn.style.left = x + 'px'; btn.style.top = y + 'px'; btn.style.bottom = 'auto';
      if (janela) return;
      const ph = Math.min(panel.offsetHeight || 500, window.innerHeight - 60);
      poeJanela(x, y > ph + 10 ? y - ph - 6 : y + btn.offsetHeight + 6);
    };
    const ajusta = () => {   // reencaixa ao abrir, ao redimensionar e quando o chat abre/fecha
      if (btn.style.top) place(btn.offsetLeft, btn.offsetTop);
      if (!panel.classList.contains('open')) return;
      if (janela) janela = poeJanela(janela.x, janela.y);
      else { const b = panel.getBoundingClientRect(); if (b.right > limDir() - 4 || b.bottom > window.innerHeight) poeJanela(b.left, b.top); }
    };
    try { const p = JSON.parse(localStorage.getItem('t20a-pos') || 'null'); if (p) place(p.x, p.y); } catch (e) {}
    window.addEventListener('resize', ajusta);
    const sb = document.getElementById('rightsidebar');
    if (sb && window.ResizeObserver) new ResizeObserver(ajusta).observe(sb);
    // a janela cresce depois de aberta (detalhes da ameaça, linhas de "ficha existente"): sem isso o fim,
    // com os botões de importar, saía da tela
    if (window.ResizeObserver) new ResizeObserver(() => { if (panel.classList.contains('open')) ajusta(); }).observe(panel);
    let drag = null, moved = false;
    btn.addEventListener('mousedown', (e) => { if (e.button !== 0) return; drag = { alvo: 'btn', x0: e.clientX, y0: e.clientY, dx: e.clientX - btn.offsetLeft, dy: e.clientY - btn.offsetTop }; moved = false; e.preventDefault(); });
    const cab = panel.querySelector('header');
    cab.title = 'Arraste para mover a janela (duplo clique volta para junto do botão)';
    cab.addEventListener('mousedown', (e) => {
      if (e.button !== 0 || e.target.closest('button, #t20a-x')) return;
      const b = panel.getBoundingClientRect();
      drag = { alvo: 'janela', dx: e.clientX - b.left, dy: e.clientY - b.top }; e.preventDefault();
    });
    cab.addEventListener('dblclick', (e) => {
      if (e.target.closest('button, #t20a-x')) return;
      janela = null; try { localStorage.removeItem('t20a-janela'); } catch (er) {}
      if (btn.style.top) place(btn.offsetLeft, btn.offsetTop);
      else { panel.style.top = ''; panel.style.left = ''; panel.style.bottom = ''; }
    });
    window.addEventListener('mousemove', (e) => {
      if (!drag) return;
      if (drag.alvo === 'janela') janela = poeJanela(e.clientX - drag.dx, e.clientY - drag.dy);
      else {   // até 5 px é clique com a mão tremendo, não arrasto: senão o clique seguinte é ignorado e a janela não abre
        if (!moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < 5) return;
        moved = true; place(e.clientX - drag.dx, e.clientY - drag.dy);
      }
    });
    window.addEventListener('mouseup', () => {
      if (drag && drag.alvo === 'janela' && janela) salva('t20a-janela', janela);
      if (drag && drag.alvo === 'btn' && moved) salva('t20a-pos', { x: btn.offsetLeft, y: btn.offsetTop });
      drag = null;
    });
    btn.onclick = () => {
      if (moved) { moved = false; return; }
      panel.classList.toggle('open');
      if (panel.classList.contains('open')) { aplicaTema(); renderTargets(); renderList(); ajusta(); }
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
    const alterna = (b) => b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'));
    ['t20a-rev', 't20a-papel'].forEach((id) => $(id).querySelectorAll('.chip').forEach((b) => { b.onclick = () => { alterna(b); renderList(); }; }));
    $('t20a-tipo').querySelectorAll('.chip').forEach((b) => { b.onclick = () => { alterna(b); renderSubs(); renderList(); }; });
    renderSubs();
    // cada filtro ocupa uma linha só: a roda do mouse rola a linha para os lados
    panel.querySelectorAll('.filters .chips').forEach((c) => c.addEventListener('wheel', (e) => {
      if (!e.deltaY || Math.abs(e.deltaX) > Math.abs(e.deltaY) || c.scrollWidth <= c.clientWidth) return;
      e.preventDefault(); c.scrollLeft += e.deltaY;
    }, { passive: false }));
    // ND: faixa com duas alças (mínimo e máximo); setas do teclado também movem
    const ndMin = $('t20a-nd-min'), ndMax = $('t20a-nd-max');
    const ndFaixa = (quem) => {
      if (+ndMin.value > +ndMax.value) { if (quem === ndMin) ndMin.value = ndMax.value; else ndMax.value = ndMin.value; }
      const a = +ndMin.value, b = +ndMax.value, n = NDS.length - 1;
      ndMin.setAttribute('aria-valuetext', 'ND ' + NDS[a]); ndMax.setAttribute('aria-valuetext', 'ND ' + NDS[b]);
      ndMin.style.zIndex = a === n ? 2 : 1;   // alças juntas no fim: a do mínimo fica por cima para poder voltar
      $('t20a-nd-sel').style.left = (a / n * 100) + '%'; $('t20a-nd-sel').style.right = ((n - b) / n * 100) + '%';
      $('t20a-nd-txt').value = a === 0 && b === n ? 'todos' : a === b ? NDS[a] : `${NDS[a]} a ${NDS[b]}`;
    };
    ndMin.oninput = () => { ndFaixa(ndMin); renderList(); };
    ndMax.oninput = () => { ndFaixa(ndMax); renderList(); };
    ndFaixa();
    $('t20a-limpar').onclick = () => {
      $('t20a-q').value = '';
      panel.querySelectorAll('.filters .chip').forEach((b) => b.setAttribute('aria-pressed', 'false'));
      ndMin.value = 0; ndMax.value = NDS.length - 1; ndFaixa(); renderSubs(); renderList();
    };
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
