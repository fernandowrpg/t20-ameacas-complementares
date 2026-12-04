"""Montagem da ficha de ameaça do Roll20 ("Tormenta20 - Jogo do Ano", cstype=1) a partir do texto da ficha.
Trecho do t20ameacas.py validado (build + sheet), sem a parte de leitura de PDF."""
import re, unicodedata

TYPES = re.compile(r'^(Humanoide|Monstro|Esp[ií]rito|Animal|Construto|Morto-vivo|Lefeu|Fera|Planta|Elemental|Ser)\b', re.I)
ATTR_OF = {'acrobacia':'des','adestramento':'car','atletismo':'for','atuacao':'car','cavalgar':'des','conhecimento':'int','cura':'sab',
 'diplomacia':'car','enganacao':'car','fortitude':'con','furtividade':'des','guerra':'int','iniciativa':'des','intimidacao':'car',
 'intuicao':'sab','investigacao':'int','jogatina':'car','ladinagem':'des','luta':'for','misticismo':'int','nobreza':'int','oficio':'int',
 'oficio2':'int','percepcao':'sab','pilotagem':'des','pontaria':'des','reflexos':'des','religiao':'sab','sobrevivencia':'sab','vontade':'sab'}
SKF = {'for':'@{for_mod} + @{condicaoperfisico} + @{condicaocego}','des':'@{des_mod} + @{condicaoperfisico} + @{condicaocego}',
 'con':'@{con_mod} + @{condicaoperfisico}','int':'@{int_mod} + @{condicaopermental}','sab':'@{sab_mod} + @{condicaopermental}',
 'car':'@{car_mod} + @{condicaopermental}'}
MELEE = '@{lutatotal}+@{condicaomodataquecc}+@{condicaomodataque}'
AIM = '@{pontariatotal}+@{condicaomodataquedis}+@{condicaomodataque}'
DMGTYPES = ['corte','perfuração','impacto','fogo','frio','ácido','eletricidade','luz','trevas','essência','psíquico','gelo','sônico']
FIXED = ('Iniciativa','Defesa','Pontos de Vida','Deslocamento','Pontos de Mana','Corpo a Corpo','À Distância','A Distância','For ',
         'Perícia','Equipamento','Tesouro')
TAM = {'minúsculo':5,'minúscula':5,'pequeno':2,'pequena':2,'médio':0,'média':0,'grande':-2,'enorme':-5,'colossal':-10}
CONDS = ('abalado agarrado alquebrado apavorado atordoado caido cego confuso debilitado desprevenido doente emchama enfeiticado enjoado '
         'enreado envenenado esmorecido exausto fascinado fatigado fraco frustrado imovel inconsciente indefeso lento ofuscado paralizado '
         'pasmo petrificacao sangrando surdo surpreendido vulneravel').split()

def norm(s): return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()
def num(s): return int(s.replace('.', '').replace('–', '-').replace('−', '-'))
def clean(s):
    s = s.replace('–', '-').replace('−', '-').replace(' ,', ',').replace(' .', '.').replace('( ', '(').replace(' )', ')').replace(' ;', ';')
    s = re.sub(r',(?=[A-ZÀ-Úa-zà-ú])', ', ', s)
    s = re.sub(r'^Pontos de vida', 'Pontos de Vida', s)
    return re.sub(r'\s+', ' ', s).strip()

def split_top(s):
    parts = []; d = 0; cur = ''; i = 0
    while i < len(s):
        c = s[i]
        if c == '(': d += 1
        if c == ')': d -= 1
        if d == 0:
            for sep in (', ', ' e ', ' ou '):
                if s.startswith(sep, i): parts.append(cur); cur = ''; i += len(sep); break
            else: cur += c; i += 1
            continue
        cur += c; i += 1
    parts.append(cur)
    out = []
    for p in [p.strip(' .') for p in parts if p.strip(' .')]:
        if out and not re.search(r'[+-]\s*\d+\s*(\(|$)', out[-1]) and re.search(r'\+\s*\d+\s*\(', p): out[-1] += ' e ' + p
        else: out.append(p)
    return out

def parse_attacks(text, ranged, mods, half, skills):
    out = []
    for p in split_top(text):
        m = re.match(r'^(?:\[Bando\]\s*)?(?P<nome>.+?)\s*\+\s*(?P<b>\d+)\s*\((?P<in>.*)\)?$', p)
        if not m: continue
        nome = m.group('nome').strip(); nome = nome[0].upper() + nome[1:]
        bonus = int(m.group('b')); inside = m.group('in').rstrip(')')
        parts = [x.strip() for x in inside.split(',')]
        margem, mult, desc = '20', '2', []
        for x in parts[1:]:
            mc = re.fullmatch(r'(\d+)(?:/x(\d))?', x); mx = re.fullmatch(r'x(\d)', x)
            if mc: margem = mc.group(1); mult = mc.group(2) or mult
            elif mx: mult = mx.group(1)
            else: desc.append(x)
        dm = re.match(r'^(\d+d\d+)\s*([+-]\s*\d+)?\s*(.*)$', parts[0]); dice, flat, tipo = '0', 0, ''
        if dm:
            dice = dm.group(1); flat = int(dm.group(2).replace(' ', '')) if dm.group(2) else 0
            if dm.group(3).strip() in DMGTYPES: tipo = dm.group(3).strip()
        else:
            fm = re.match(r'^(\d+)\b', parts[0]); flat = int(fm.group(1)) if fm else 0
        sk = 'pontaria' if ranged else 'luta'
        skt = skills.get(sk, half + mods[ATTR_OF[sk]])
        out.append({'nomeataque': nome, 'bonusataque': str(bonus - skt), 'danoataque': dice, 'danoextraataque': str(flat - mods['for']),
                    'dadoextraataque': '0', 'margemcriticoataque': margem, 'multiplicadorcriticoataque': mult,
                    'ataquedescricao': 'Livro: %s +%d (%s)' % (nome, bonus, inside), 'ataquepericia': AIM if ranged else MELEE,
                    'ataquetipodedano': tipo, 'ataquealcance': 'Distância' if ranged else 'Corpo a corpo',
                    'modatributodano': '@{for_mod}', 'tipocritico': ''})
    return out

SKN = {norm(k): k for k in ATTR_OF}

def level(nd):
    if nd.startswith('S'): return '20', 10
    if nd == '1/4': return '.3', 0
    if '/' in nd: return '.5', 0
    try: n = int(nd)
    except ValueError: n = 1
    return str(n), n // 2

def build(b):
    """b = {src, page, nome, nd, tipo, icons, entries, bolds}"""
    nome = b['nome']
    E = [clean(e) for e in b['entries']]
    bolds = sorted(set(clean(x) for x in b['bolds']), key=len, reverse=True)
    get = lambda pre: next((e for e in E if e.startswith(pre)), '')
    charnivel, half = level(b['nd'])
    mods = {k.lower(): (0 if v in ('—', '-') else int(v)) for k, v in re.findall(r'(For|Des|Con|Int|Sab|Car)\s*([+-]?\d+|—|-(?!\d))', get('For '))}
    for k in ['for', 'des', 'con', 'int', 'sab', 'car']: mods.setdefault(k, 0)
    skills = {}; sentidos = ''
    mi = re.match(r'Iniciativa \+?(-?\d+), Percepção \+?(-?\d+)(.*)', get('Iniciativa'))
    if mi: skills['iniciativa'] = int(mi.group(1)); skills['percepcao'] = int(mi.group(2)); sentidos = mi.group(3).strip(' ,')
    md = re.match(r'Defesa (\d+)(?:\s*\([^)]*\))?, Fort \+?(-?\d+), Ref \+?(-?\d+), Von \+?(-?\d+)(.*)', get('Defesa'))
    if not md: raise ValueError('linha de Defesa ilegível: %r' % get('Defesa'))
    defesa = int(md.group(1)); skills.update(fortitude=int(md.group(2)), reflexos=int(md.group(3)), vontade=int(md.group(4)))
    pvm = re.search(r'[\d.]+', get('Pontos de Vida')); pv = num(pvm.group()) if pvm else 0
    pmm = re.search(r'[\d.]+', get('Pontos de Mana')); pm = num(pmm.group()) if pmm else 0
    desl = get('Deslocamento')[len('Deslocamento '):]
    oficionome = ''; oficio2nome = ''
    for item in split_top(re.sub(r'^Perícias?\s*', '', get('Perícia')).replace(' e ', ', ')):
        m = re.match(r'^(.+?)\s*\+\s*(-?\d+)\s*(\(.*\))?$', item.strip(' .'))
        if not m: continue
        nm = m.group(1).strip(); mo = re.match(r'Of[ií]cio\s*\((.*)\)', nm)
        key = ('oficio2' if oficionome else 'oficio') if mo else SKN.get(norm(nm))
        if mo and not oficionome: oficionome = mo.group(1)
        elif mo: oficio2nome = mo.group(1)
        if key: skills[key] = int(m.group(2))
    attacks, abilities, spells = [], [], []; magias_hdr = None
    for idx, e in enumerate(E):
        if e.startswith('Corpo a Corpo'): attacks += parse_attacks(e[len('Corpo a Corpo '):], False, mods, half, skills); continue
        if e.startswith(('À Distância', 'A Distância')): attacks += parse_attacks(e.split(' ', 2)[2], True, mods, half, skills); continue
        if e.startswith(FIXED): continue
        if e.startswith('•'):
            m = re.match(r'•\s*(.+?)\s*\(([^)]*)\)\s*(.*)', e)
            if magias_hdr is not None and m:
                inn = m.group(2); pmc = re.search(r'(\d+) PM', inn)
                spells.append({'namespell': m.group(1), 'spelltipo': '', 'spellcd': '0', 'spellexecucao': inn.split(',')[0].strip(),
                               'spellalcance': '', 'spellduracao': 'sustentada' if 'sustentada' in inn else '', 'spellalvoarea': '',
                               'spellresistencia': '', 'spelldescription': '(%s) %s' % (inn, m.group(3))})
                if pmc: spells[-1]['namespell'] += ' (%s PM)' % pmc.group(1)
            elif abilities: abilities[-1]['abilitydescription'] += '\n' + e
            continue
        name = next((x for x in bolds if e.startswith(x)), None) or e.split(' ')[0]
        desc = e[len(name):].strip(); name = name.rstrip(':')
        if re.match(r'^Magias?\b', name) and idx + 1 < len(E) and E[idx + 1].startswith('•'): magias_hdr = desc
        abilities.append({'nameability': name, 'abilitydescription': desc})
    cdm = re.search(r'CD (\d+)', magias_hdr or '')
    return {'nome': nome, 'nd': b['nd'], 'tipo': b['tipo'] or '', 'src': b['src'], 'pagina': b['page'], 'icons': b['icons'],
            'charnivel': charnivel, 'half': half, 'mods': mods, 'skills': skills, 'defesa': defesa, 'pv': pv, 'pm': pm,
            'deslocamento': desl, 'sentidos': sentidos, 'defesas_especiais': md.group(5).strip(' ,'),
            'equipamento': get('Equipamento'), 'tesouro': get('Tesouro'), 'attacks': attacks, 'abilities': abilities,
            'spells': spells, 'spellcd': int(cdm.group(1)) if cdm else None, 'oficionome': oficionome, 'oficio2nome': oficio2nome, 'texto': E}

def sheet(t, label):
    h = t['half']; m = t['mods']; sk = t['skills']
    roles = [r for r in t['icons'] if r in ('Solo', 'Lacaio', 'Especial')] or ['Solo']
    papel = ', '.join([roles[0]] + [x for x in ('Bando', 'Enxame') if x in t['icons']])
    fonte = '%s, p. %s' % (label, t['pagina']) if t['pagina'] else label
    d = {'isJDA': True, 'playername': '', 'trace': t['tipo'], 'torigin': fonte, 'tlevel': 'Ameaça ND %s' % t['nd'], 'charnivel': t['charnivel']}
    for k in m: d[k] = str(m[k])
    d.update({'vidatotal': str(t['pv']), 'vida': str(t['pv']), 'vidatemp': '0', 'manatotal': str(t['pm']), 'mana': str(t['pm']), 'manatemp': '0',
              'defesaatributo': '1', 'defesaoutros': str(t['defesa'] - 10 - m['des']), 'ts': '0', 'to': '0',
              'proficiencias': '\n'.join(x for x in ['Sentidos: ' + t['sentidos'] if t['sentidos'] else '',
                                                     'Defesas: ' + t['defesas_especiais'] if t['defesas_especiais'] else '',
                                                     'Deslocamento: ' + t['deslocamento']] if x),
              'charnotes': '%s — ND %s\n%s\nFonte: %s\n\n%s' % (t['nome'], t['nd'], t['tipo'], fonte, '\n'.join(t['texto'])),
              'oficionome': t['oficionome'], 'oficio2nome': t.get('oficio2nome', ''), 'divindade': '', 'modatributodefesa': 'des_mod',
              'deslocamento': (re.search(r'(\d+)m', t['deslocamento']) or re.search('(9)', '9')).group(1),
              'cdatributo': '@{int_mod} + @{condicaopermental}', 'cdequips': '0', 'cdpoderes': '0',
              'cdoutros': str(t['spellcd'] - 10 - h - m['int']) if t['spellcd'] else '0', 'extraslot': '0'})
    for k in 'rolltemp ataquetemp periciatemp resistemp danotemp fortemp destemp contemp inttemp sabtemp cartemp'.split(): d[k] = '0'
    for k in CONDS: d[k] = '0'
    try: lvl = int(t['charnivel'])
    except ValueError: lvl = 0
    treino = 6 if lvl >= 15 else 4 if lvl >= 7 else 2
    sempre = ('fortitude', 'reflexos', 'vontade', 'iniciativa', 'percepcao')
    for s, at in ATTR_OF.items():
        tr = 1 if (s in sk and s not in sempre) else 0
        d[s + '_treinada'] = str(tr); d[s + 'atributo2'] = SKF[at]
        d[s + 'outros'] = str(sk[s] - h - m[at] - tr * treino) if s in sk else '0'
    d['tamanho'] = '0'
    sg = lambda v: ('+%d' % v) if v > 0 else str(v)
    tes = re.search(r'Tesouro\s+(.*)$', t['tesouro'] or t['equipamento'] or '')
    d.update({'cstype': '1', 'menace_name': t['nome'], 'menace_nd': t['nd'], 'menace_type_size': '%s (%s)' % (t['tipo'], papel),
              'menace_perception': t['sentidos'], 'menace_resist': t['defesas_especiais'], 'menace_desloc': t['deslocamento'],
              'menace_treasures': tes.group(1).strip() if tes else '', 'menace_hp': str(t['pv']), 'menace_mp': str(t['pm']),
              'menace_defense': str(t['defesa']), 'vida_max': str(t['pv']), 'mana_max': str(t['pm']),
              'menace_init': sg(sk.get('iniciativa', 0)), 'menace_percep': sg(sk.get('percepcao', 0)), 'menace_fortitude': sg(sk['fortitude']),
              'menace_reflex': sg(sk['reflexos']), 'menace_will': sg(sk['vontade'])})
    for k in m: d['menace_' + k] = str(m[k])
    for s, at in ATTR_OF.items():
        if s in ('fortitude', 'reflexos', 'vontade', 'iniciativa', 'percepcao', 'luta', 'pontaria', 'oficio2'): continue
        d['menace_%stotal' % s] = sg(sk.get(s, h + m[at]))
    d['attacks'] = t['attacks']; d['abilities'] = t['abilities']; d['powers'] = []; d['spells1'] = t['spells']
    for i in range(2, 6): d['spells%d' % i] = []
    d['extraSkills'] = []; eq = []
    etxt = re.split(r'\s*Tesouro\b', re.sub(r'^Equipamento\s*', '', t['equipamento']))[0].strip(' .')
    for it in (re.split(r',\s*(?![^()]*\))', etxt) if etxt else []):
        it = it.strip(' .')
        if not it: continue
        q = re.search(r'\s+x(\d+)$', it); n = int(q.group(1)) if q else 1
        if q: it = it[:q.start()]
        eq.append({'equipname': it[0].upper() + it[1:], 'equipquantity': str(n), 'equipslot': '0', 'equipweight': '0', 'sobrevivencia_treinada': '0'})
    d['equipments'] = eq
    meta = {'nome': t['nome'], 'nd': t['nd'], 'fonte': t['src'], 'fonte_label': label, 'pagina': t['pagina'], 'tipo': t['tipo'],
            'papel': papel.replace(', ', ' · '), 'pv': t['pv'], 'pm': t['pm'], 'defesa': t['defesa']}
    return {'meta': meta, 'sheet': d}
