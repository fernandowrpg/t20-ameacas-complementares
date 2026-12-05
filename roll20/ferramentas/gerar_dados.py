"""Gera data.js da extensão a partir das ameaças dos repositórios locais.

Fontes: notas de ameaça dos vaults (callout [!t20-ameaca]), ameaças complementares (t20-exports/exports),
avatares do t20-avatares-de-arton que não existem nos vaults e os blocos extraídos de PDFs
(../fontes/pdf_blocos.json, gerado por pdf_ameacas.py; hoje o livro básico, Tormenta20 Jogo do Ano).
Uso: python gerar_dados.py   (grava ../extensao/data.js e ../saida/threats.json, problemas.txt)
T20_REPOS = pasta com os repositórios (padrão: a pasta que contém o t20-exports).
"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from t20lib import build, sheet, norm, ATTR_OF

AQUI = os.path.dirname(os.path.abspath(__file__))
GIT = os.environ.get('T20_REPOS', os.path.abspath(os.path.join(AQUI, '..', '..', '..')))
LABEL = {'AdA': 'Ameaças de Arton', 'BdA': 'Bestiário de Arton', 'DdA': 'Deuses de Arton', 'HB': 'Ameaças Complementares (homebrew)'}
FONTE_ID = {'Ameaças de Arton': 'AdA', 'Bestiário de Arton': 'BdA', 'Deuses de Arton': 'DdA'}

def src_id(fonte):
    if fonte in FONTE_ID: return FONTE_ID[fonte]
    m = re.search(r'Revista Tormenta20 #(\d+)', fonte)
    if m:
        k = 'RT' + m.group(1); LABEL[k] = fonte; return k
    k = re.sub(r'\W', '', fonte)[:8]; LABEL[k] = fonte; return k

def fm_value(fm, key):
    m = re.search(r'^%s:\s*"?(.*?)"?\s*$' % key, fm, re.M)
    return m.group(1) if m else ''

def md_plain(s):
    return s.replace('***', '').replace('**', '').replace('*', '').replace('\\', '').strip()

def from_note(path):
    txt = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', txt, re.S)
    if not m or not re.search(r'^tipo_nota:\s*"?amea', m.group(1), re.M): return None
    fm, body = m.groups()
    lines = []; inside = False
    for ln in body.splitlines():
        if ln.startswith('> [!t20-ameaca]'): inside = True; continue
        if inside:
            if not ln.startswith('>'): break
            lines.append(ln[1:].strip())
    if not lines: return None
    head = lines[0]; rest = lines[1:]
    tipo = md_plain(head.split(' · ')[0])
    icons = [md_plain(x) for x in head.split(' · ')[1:]]
    entries, bolds = [], []
    for ln in rest:
        if not ln: continue
        if ln.startswith('- '): entries.append('• ' + md_plain(ln[2:])); continue
        lead = re.match(r'^\*\*(.+?)\*\*', ln)
        bolds += re.findall(r'\*\*(.+?)\*\*', ln)
        if lead or not entries: entries.append(md_plain(ln))
        else: entries[-1] += ' ' + md_plain(ln)
    # "Equipamento ... Tesouro ..." numa linha só: separa o Tesouro para o campo da ameaça
    ent2 = []
    for e in entries:
        mt = re.match(r'^(Equipamento .*?)\s+(Tesouro .*)$', e)
        ent2 += [mt.group(1), mt.group(2)] if mt else [e]
    fonte = fm_value(fm, 'fonte')
    nome = fm_value(fm, 'nome') or os.path.splitext(os.path.basename(path))[0]
    return {'src': src_id(fonte), 'page': fm_value(fm, 'pagina'), 'nome': nome, 'nd': fm_value(fm, 'nd').upper(),
            'tipo': tipo, 'icons': icons, 'entries': ent2, 'bolds': bolds}

def sg(v):
    v = int(str(v).replace('+', '')); return '+%d' % v if v >= 0 else str(v)

def from_homebrew(c):
    res = []
    for k, v in (c.get('resistencias') or {}).items():
        if k == 'rd': res.append('redução de dano %s' % v)
        elif k == 'resistencia_magia': res.append('resistência a magia %s' % v)
        else: res.append('resistência a %s %s' % (k.replace('_', ' '), v))
    if c.get('imunidades'): res.append('imunidade a ' + ', '.join(x.lower() for x in c['imunidades']))
    if c.get('vulnerabilidades'): res.append('vulnerabilidade a ' + ', '.join(x.lower() for x in c['vulnerabilidades']))
    E = ['Iniciativa %s, Percepção %s%s' % (sg(c['iniciativa']), sg(c['percepcao']), ', ' + c['sentidos'] if c.get('sentidos') else ''),
         'Defesa %s, Fort %s, Ref %s, Von %s%s' % (c['defesa'], sg(c['fortitude']), sg(c['reflexos']), sg(c['vontade']), ', ' + ', '.join(res) if res else ''),
         'Pontos de Vida %s' % c['pontos_de_vida'], 'Deslocamento %s' % c['deslocamento']]
    if c.get('pontos_de_mana'): E.append('Pontos de Mana %s' % c['pontos_de_mana'])
    def atk(lst):
        out = []
        for a in lst:
            crit = (a.get('critico') or '').strip()
            dano = a['dano'] + (' ' + a['tipo_dano'] if a.get('tipo_dano') else '')
            out.append('%s %s (%s%s)' % (a['arma'], a['ataque'] if a['ataque'].startswith(('+', '-')) else '+' + a['ataque'], dano,
                                          '' if crit in ('', 'x2', '20') else ', ' + crit))
        return ', '.join(out) + '.'
    if c.get('ataques_corpo_a_corpo'): E.append('Corpo a Corpo ' + atk(c['ataques_corpo_a_corpo']))
    if c.get('ataques_a_distancia'): E.append('À Distância ' + atk(c['ataques_a_distancia']))
    bolds = []
    for h in c.get('habilidades_especiais') or []:
        nome = h['nome']; tipo = h.get('tipo') or ''
        mt = re.search(r'\(([^)]*)\)', tipo)
        if mt and '(' not in nome: nome += ' (%s)' % mt.group(1)
        bolds.append(nome); E.append('%s %s' % (nome, h['descricao']))
    a = c['atributos']
    E.append('For %s, Des %s, Con %s, Int %s, Sab %s, Car %s' % tuple(a[k] for k in ('for', 'des', 'con', 'int', 'sab', 'car')))
    if c.get('pericias'): E.append('Perícias ' + ', '.join(c['pericias']) + '.')
    if c.get('equipamento'): E.append('Equipamento ' + ', '.join(c['equipamento']) + '.')
    if c.get('tesouro'): E.append('Tesouro ' + re.sub(r'^Tesouro\s*', '', c['tesouro']))
    tipo = '%s %s' % (c['tipo'], c.get('tamanho', '')) if c.get('tamanho') else c['tipo']
    return {'src': 'HB', 'page': '', 'nome': c['nome'], 'nd': str(c['nd']).upper(), 'tipo': tipo.strip(), 'icons': ['Solo'],
            'entries': E, 'bolds': bolds, 'descricao': c.get('descricao', '')}

FOUNDRY_SK = {'acro': 'Acrobacia', 'ades': 'Adestramento', 'atle': 'Atletismo', 'atua': 'Atuação', 'cava': 'Cavalgar', 'conh': 'Conhecimento',
              'cura': 'Cura', 'dipl': 'Diplomacia', 'enga': 'Enganação', 'furt': 'Furtividade', 'guer': 'Guerra', 'inti': 'Intimidação',
              'intu': 'Intuição', 'inve': 'Investigação', 'joga': 'Jogatina', 'ladi': 'Ladinagem', 'luta': 'Luta', 'mist': 'Misticismo',
              'nobr': 'Nobreza', 'pilo': 'Pilotagem', 'pont': 'Pontaria', 'reli': 'Religião', 'sobr': 'Sobrevivência'}
EXEC = {'action': 'Padrão', 'move': 'Movimento', 'full': 'Completa', 'free': 'Livre', 'reaction': 'Reação'}

def from_foundry(path):
    d = json.load(open(path, encoding='utf-8')); s = d['system']; det = s['detalhes']; at = s['attributes']
    bio = html.unescape(re.sub(r'<[^>]+>', ' ', det.get('biography', {}).get('value', '')))
    nd = str(at.get('nd') or (re.search(r'ND (\S+)', bio) or [0, '20'])[1]).upper()
    lvl = 20 if nd.startswith('S') else int(nd) if nd.isdigit() else 1
    half = lvl // 2; treino = 6 if lvl >= 15 else 4 if lvl >= 7 else 2
    mods = {k: s['atributos'][k]['base'] for k in ('for', 'des', 'con', 'int', 'sab', 'car')}
    pr = s['pericias']
    def tot(k):
        p = pr[k]; return half + mods[p['atributo']] + (treino if p.get('treinado') else 0) + int(p.get('outros') or 0)
    sent = (re.search(r'Sentidos:\s*([^.]*)\.', bio) or [0, ''])[1].strip(' —-')
    E = ['Iniciativa %s, Percepção %s%s' % (sg(tot('inic')), sg(tot('perc')), ', ' + sent if sent else ''),
         'Defesa %s, Fort %s, Ref %s, Von %s%s' % (at['defesa']['base'], sg(tot('fort')), sg(tot('refl')), sg(tot('vont')),
                                                   ', ' + det['resistencias'] if det.get('resistencias') else ''),
         'Pontos de Vida %s' % at['pv']['max'], 'Deslocamento %s' % (det.get('movimento') or '%sm' % at['movement']['walk']['base'])]
    if at['pm']['max']: E.append('Pontos de Mana %s' % at['pm']['max'])
    if det.get('ataquescac'): E.append('Corpo a Corpo ' + det['ataquescac'].replace('; ', ', ') + '.')
    if det.get('ataquesad'): E.append('À Distância ' + det['ataquesad'].replace('; ', ', ') + '.')
    bolds = []
    for it in d.get('items', []):
        if it['type'] != 'poder': continue
        desc = html.unescape(re.sub(r'<[^>]+>', ' ', it['system'].get('description', {}).get('value', '')))
        desc = re.sub(r'\s+', ' ', desc).strip()
        ex = EXEC.get((it['system'].get('ativacao') or {}).get('execucao', ''))
        nome = it['name'] + (' (%s)' % ex if ex else '')
        if ex: desc = re.sub(r'^%s\s*' % ex, '', desc)
        bolds.append(nome); E.append('%s %s' % (nome, desc))
    E.append('For %s, Des %s, Con %s, Int %s, Sab %s, Car %s' % tuple(mods[k] for k in ('for', 'des', 'con', 'int', 'sab', 'car')))
    per = ['%s %s' % (FOUNDRY_SK[k], sg(tot(k))) for k in FOUNDRY_SK if k in pr and pr[k].get('treinado')]
    if per: E.append('Perícias ' + ', '.join(per) + '.')
    if det.get('equipamento'): E.append('Equipamento ' + det['equipamento'].strip() + '.')
    if det.get('tesouro'): E.append('Tesouro ' + det['tesouro'].strip())
    tm = re.search(r'ND \S+ \S (.*?)\.\s', bio); tipo = tm.group(1).strip() if tm else 'Espírito'
    pg = (re.search(r'p\. (\d+)', bio) or [0, ''])[1]
    role = {'solo': 'Solo', 'lacaio': 'Lacaio', 'especial': 'Especial'}.get(det.get('role', ''), 'Solo')
    return {'src': 'DdA', 'page': pg, 'nome': d['name'], 'nd': nd, 'tipo': tipo, 'icons': [role], 'entries': E, 'bolds': bolds}

def main(out):
    blocks, seen = [], set()
    def add(b, origem):
        if not b: return
        k = (norm(b['nome']), b['src'])
        if k in seen: return
        seen.add(k); b['origem'] = origem; blocks.append(b)
    for vault in ['t20-galrasia', 'ascensao', 'duelo-de-dragoes']:
        for p in sorted(glob.glob(f'{GIT}/{vault}/**/*.md', recursive=True)):
            if 'Templates' in p or '_modelos' in p: continue
            add(from_note(p), vault + '/' + os.path.relpath(p, f'{GIT}/{vault}').replace('\\', '/'))
    for f in sorted(glob.glob(f'{GIT}/t20-exports/exports/*.json')):
        for c in json.load(open(f, encoding='utf-8'))['criaturas']: add(from_homebrew(c), 't20-exports/exports/' + os.path.basename(f))
    vault_names = {norm(re.sub(r'\s*\(DdA\)$', '', b['nome'])) for b in blocks if b['src'] == 'DdA'}
    for f in sorted(glob.glob(f'{GIT}/t20-avatares-de-arton/src/avatares/*.json')):
        b = from_foundry(f)
        if norm(b['nome']) not in vault_names: add(b, 't20-avatares-de-arton/src/avatares/' + os.path.basename(f))
    pdf = os.path.join(AQUI, '..', 'fontes', 'pdf_blocos.json')
    if os.path.exists(pdf):
        d = json.load(open(pdf, encoding='utf-8')); LABEL.update(d['labels'])
        for b in d['blocos']: add(dict(b), 'PDF %s p.%s' % (d['labels'].get(b['src'], b['src']), b['page']))

    entries, problems, threats = [], [], []
    for b in blocks:
        try: t = build(b)
        except Exception as e: problems.append('%s | %s: %s' % (b['origem'], b['nome'], e)); continue
        e = sheet(t, LABEL.get(b['src'], b['src']))
        if b.get('descricao'): e['sheet']['charnotes'] += '\n\n' + b['descricao']
        e['meta']['origem'] = b['origem']
        entries.append(e); threats.append(t)
    os.makedirs(out, exist_ok=True)
    js = 'window.__T20_AMEACAS__ = ' + json.dumps(entries, ensure_ascii=False) + ';\n'
    open(os.path.join(AQUI, '..', 'extensao', 'data.js'), 'w', encoding='utf-8').write(js)
    json.dump(threats, open(f'{out}/threats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(f'{out}/problemas.txt', 'w', encoding='utf-8').write('\n'.join(problems) + '\n')
    from collections import Counter
    print(len(entries), 'fichas,', len(problems), 'problemas'); print(Counter(e['meta']['fonte'] for e in entries))
    for p in problems[:30]: print('  ', p)

if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'saida'))
