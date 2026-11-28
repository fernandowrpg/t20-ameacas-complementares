# Gera o modulo "ameacas-complementares-t20" a partir dos JSONs de exportacao.
import json, glob, os, re, hashlib, unicodedata, html

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = RAIZ
SRC = os.path.join(MOD, "src", "ameacas")

# Indices (ordem dos arquivos ordenados) das criaturas que JA existem no Foundry
JA_EXISTEM = {
    "Sckhar, o Rei dos Dragões Vermelhos", "Avatar de Thwor Khoshkothruk (Deus dos Duyshidakk)",
    "Avatar de Valkaria (Deusa da Humanidade e da Ambição)", "Kishin, o Titã Destruidor de Reinos",
    "Avatar de Kallyadranoch (Deus dos Dragões e do Poder)", "Goblin Salteador", "Bandido / Salteador",
    "Soldado Purista", "Gnoll Saqueador", "Zumbi", "Gnoll Filibusteiro", "Enxame Kobold", "Maníaco Lefou",
    "Oxxdon (Monstro da Ferrugem)", "Sargento-mor Purista", "Ogro Brutamontes", "Aparição (Sombra)",
    "Basilisco", "Inumano Combatente", "Manticora", "Quimera", "Wyvern", "Golem de Pedra", "Hidra de Lerna",
    "Golem de Ferro", "Senhor das Múmias (Sacerdote da Morte)", "Lich Arquimago",
    "Kraken das Fendas Abissais", "Tarso (O Arquilich Dragão)", "Arquilich Soberano de Aslothia",
}

TAM = {"pequeno": "peq", "médio": "med", "grande": "gra", "enorme": "eno", "colossal": "col",
       "minúsculo": "min"}
TIPO = {"monstro": "mon", "humanoide": "hum", "morto-vivo": "mor", "construto": "con",
        "espírito": "esp", "animal": "ani", "aberração": "mon"}
DANO = {"ácido": "acido", "acido": "acido", "corte": "corte", "eletricidade": "eletricidade",
        "essência": "essencia", "fogo": "fogo", "frio": "frio", "impacto": "impacto", "luz": "luz",
        "psíquico": "psiquico", "perfuração": "perfuracao", "perfuracao": "perfuracao", "trevas": "trevas",
        "dano": "dano", "rd": "dano", "veneno": None}
PERICIAS = {"acrobacia": "acro", "adestramento": "ades", "atletismo": "atle", "atuação": "atua",
            "cavalgar": "cava", "conhecimento": "conh", "cura": "cura", "diplomacia": "dipl",
            "enganação": "enga", "furtividade": "furt", "guerra": "guer", "intimidação": "inti",
            "intuição": "intu", "investigação": "inve", "jogatina": "joga", "ladinagem": "ladi",
            "luta": "luta", "misticismo": "mist", "nobreza": "nobr", "pilotagem": "pilo",
            "pontaria": "pont", "religião": "reli", "sobrevivência": "sobr"}
PER_ATR = {"acro": "des", "ades": "car", "atle": "for", "atua": "car", "cava": "des", "conh": "int",
           "cura": "sab", "dipl": "car", "enga": "car", "fort": "con", "furt": "des", "guer": "int",
           "inic": "des", "inti": "car", "intu": "sab", "inve": "int", "joga": "car", "ladi": "des",
           "luta": "for", "mist": "int", "nobr": "int", "ofi0": "int", "perc": "sab", "pilo": "des",
           "pont": "des", "refl": "des", "reli": "sab", "sobr": "sab", "vont": "sab"}


def norm(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()


def gid(*partes):
    h = hashlib.sha1("|".join(partes).encode()).hexdigest()
    alfa = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    n = int(h, 16)
    return "".join(alfa[(n >> (6 * i)) % 62] for i in range(16))


def nd_num(nd):
    return {"1/4": 0.25, "1/2": 0.5, "S": 20, "S+": 20}.get(nd, None) or float(nd)


def metade_nivel(nd):
    n = nd_num(nd)
    return int(max(1, n) // 2)


def pericia(chave, total, atr, half):
    return {"value": 0, "atributo": PER_ATR.get(chave, "int"), "outros": int(total) - atr - half,
            "treinado": False, "st": False, "pda": False, "size": False, "condi": 0, "bonus": [],
            "custom": False, "label": ""}


def num(v):
    m = re.search(r"-?\d+", str(v))
    return int(m.group()) if m else 0


def metros(txt, chave):
    m = re.search(chave + r"\D{0,12}?(\d+)\s*m", txt, re.I)
    return int(m.group(1)) if m else 0


def resist_vazia():
    return {"value": 0, "base": 0, "bonus": [], "imunidade": False, "vulnerabilidade": False,
            "excecao": 0, "danoPorDado": False}


def tipo_dano(t):
    t = norm(t or "")
    for k, v in DANO.items():
        if v and norm(k) in t:
            return v
    return ""


def arma(at, ad, cid, i):
    atk = num(at.get("ataque", 0))
    crit = str(at.get("critico", "x2"))
    m = re.match(r"(\d+)?(?:/)?x?(\d+)?", crit.replace(" ", ""))
    cm, cx = 20, 2
    if "/" in crit or ("x" not in crit and crit.isdigit()):
        cm = num(crit.split("/")[0])
        cx = num(crit.split("x")[1]) if "x" in crit else 2
    elif "x" in crit:
        cx = num(crit.split("x")[1])
    dano = str(at.get("dano", "1d6")).split(" ")[0]
    extra = str(at.get("dano", ""))[len(dano):].strip()
    desc = f"<p>{html.escape(at.get('arma',''))}: ataque {at.get('ataque','')}, dano {html.escape(str(at.get('dano','')))} ({html.escape(str(at.get('tipo_dano','')))}), crítico {html.escape(crit)}."
    if at.get("alcance"): desc += f" Alcance {html.escape(str(at['alcance']))}."
    if at.get("efeito") or extra: desc += " " + html.escape(str(at.get("efeito") or extra))
    desc += "</p>"
    return {
        "_id": gid(cid, "arma", str(i)), "name": at.get("arma", "Ataque"), "type": "arma",
        "img": "icons/skills/ranged/arrow-flying-white-blue.webp" if ad else "icons/skills/melee/strike-sword-steel-yellow.webp",
        "system": {
            "description": {"value": desc, "unidentified": ""}, "source": "", "equipado": 1,
            "equipado2": {"slot": 0, "type": "hand"}, "carregado": True, "peso": 0, "espacos": 0, "qtd": 1,
            "preco": 0, "pv": {"value": 0, "max": 0}, "rd": 0,
            "rolls": [
                {"name": "Ataque", "key": "ataque0", "type": "ataque",
                 "parts": [["1d20", "", ""], [str(atk), "", ""]], "versatil": "", "adaptavel": ""},
                {"name": "Dano", "key": "dano1", "type": "dano",
                 "parts": [[dano, tipo_dano(at.get("tipo_dano")), ""]], "versatil": "", "adaptavel": ""}],
            "criticoM": cm or 20, "criticoX": cx or 2, "alcance": "", "tipoUso": "sim",
            "propriedades": {k: False for k in ["ada", "agi", "alo", "arr", "dst", "dms", "dup", "lev", "mun", "ver", "des", "hib"]},
            "origin": "", "tags": [], "chatFlavor": "",
            "ativacao": {"custo": None, "condicao": "", "execucao": "", "qtd": "", "special": ""},
            "consume": {"amount": None, "mpMultiplier": False, "type": "", "target": ""}, "chatGif": "",
            "proficiencia": "natural", "proposito": "distancia" if ad else "corpo-a-corpo",
            "empunhadura": "leve", "size": "normal", "ataques": 0, "rolltags": [], "automationtags": [],
            "enableAutoUpgrades": True},
        "effects": [], "flags": {}, "sort": 100000 + i}


def poder(h, cid, i):
    ex = norm(h.get("tipo", ""))
    exe = {"padrao": "action", "movimento": "move", "reacao": "reaction", "livre": "free",
           "completa": "full"}
    execucao = next((v for k, v in exe.items() if k in ex), "")
    custo = num(re.search(r"(\d+)\s*PM", h.get("tipo", "") + " " + h.get("descricao", "")).group(1)) \
        if re.search(r"(\d+)\s*PM", h.get("tipo", "") + " " + h.get("descricao", "")) else 0
    desc = f"<p><em>{html.escape(h.get('tipo',''))}</em></p><p>{html.escape(h.get('descricao',''))}</p>"
    return {
        "_id": gid(cid, "poder", str(i)), "name": h.get("nome", "Habilidade"), "type": "poder",
        "img": "icons/magic/symbols/runes-star-orange.webp",
        "system": {"description": {"value": desc, "unidentified": ""}, "source": "",
                   "ativacao": {"execucao": execucao, "custo": custo, "qtd": "", "condicao": "", "special": ""},
                   "duracao": {"value": 0, "units": "inst", "special": ""}, "range": {"value": None, "units": ""},
                   "efeito": "", "alcance": "none", "area": "",
                   "resistencia": {"pericia": "", "atributo": "", "bonus": 0, "txt": ""}, "rolls": [],
                   "tipo": "racial", "subtipo": "", "origin": "", "tags": [], "chatFlavor": "", "chatGif": "",
                   "rolltags": [], "automationtags": []},
        "effects": [], "flags": {}, "sort": 200000 + i}


def lista_txt(v):
    if isinstance(v, dict):
        return ", ".join(f"{k} {x}" for k, x in v.items())
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v or "")


def ator(c, pasta):
    cid = c["nome"]
    at = {k: num(c["atributos"].get(k, 0)) for k in ["for", "des", "con", "int", "sab", "car"]}
    half = metade_nivel(c["nd"])
    per = {k: pericia(k, 0, 0, 0) for k in PER_ATR}
    for k in per:  # destreinadas = atributo + metade do nivel (padrao do sistema)
        per[k]["outros"] = 0
    per["inic"] = pericia("inic", c["iniciativa"], at["des"], half)
    per["perc"] = pericia("perc", c["percepcao"], at["sab"], half)
    per["fort"] = pericia("fort", c["fortitude"], at["con"], half)
    per["refl"] = pericia("refl", c["reflexos"], at["des"], half)
    per["vont"] = pericia("vont", c["vontade"], at["sab"], half)
    melee = c.get("ataques_corpo_a_corpo") or []
    if melee:
        per["luta"] = pericia("luta", num(melee[0].get("ataque")), at["for"], half)
    rng = c.get("ataques_a_distancia") or []
    if rng:
        per["pont"] = pericia("pont", num(rng[0].get("ataque")), at["des"], half)
    for p in c.get("pericias") or []:
        m = re.match(r"(.+?)\s*([+-]\d+)", p)
        if not m: continue
        k = PERICIAS.get(m.group(1).strip().lower().split(" (")[0])
        if k: per[k] = pericia(k, num(m.group(2)), at[PER_ATR[k]], half)
    per["_pc0"] = dict(pericia("ofi0", 0, 0, 0), outros=0, custom=True)

    res = {k: resist_vazia() for k in ["perda", "acido", "corte", "eletricidade", "essencia", "fogo", "frio",
                                         "impacto", "luz", "psiquico", "perfuracao", "trevas", "dano"]}
    for k, v in (c.get("resistencias") or {}).items():
        dk = tipo_dano(k) or ("dano" if norm(k) in ("rd", "dano") else "")
        if not dk: continue
        if isinstance(v, (int, float)) or re.fullmatch(r"\d+", str(v)):
            res[dk]["value"] = int(v); res[dk]["base"] = int(v) if dk != "dano" else 0
        elif "absor" in norm(str(v)) or "imun" in norm(str(v)):
            res[dk]["imunidade"] = True
    for im in c.get("imunidades") or []:
        dk = tipo_dano(im)
        if dk and dk != "dano" and len(im) < 25: res[dk]["imunidade"] = True
    for vu in c.get("vulnerabilidades") or []:
        dk = tipo_dano(vu if isinstance(vu, str) else lista_txt(vu))
        if dk and dk != "dano": res[dk]["vulnerabilidade"] = True

    sent = norm(c.get("sentidos", ""))
    sentidos = [k for k, t in [("escuro", "escuro"), ("penumbra", "penumbra"), ("cegas", "cegas"), ("faro", "faro")] if t in sent]
    desl = c.get("deslocamento", "")
    walk = num(desl.split(",")[0]) if re.match(r"\s*\d", desl) else 9
    tam_txt = norm(c["tamanho"])
    tam = next((v for k, v in TAM.items() if norm(k) in tam_txt), "col")
    tipo = next((v for k, v in TIPO.items() if norm(k) in norm(c["tipo"])), "mon")
    pm = num(c.get("pontos_de_mana", 0))

    rd_txt = []
    if c.get("resistencias"): rd_txt.append("Resistências: " + lista_txt(c["resistencias"]))
    if c.get("imunidades"): rd_txt.append("Imunidades: " + lista_txt(c["imunidades"]))
    if c.get("vulnerabilidades"): rd_txt.append("Vulnerabilidades: " + lista_txt(c["vulnerabilidades"]))

    bio = [f"<p><strong>ND {html.escape(c['nd'])}</strong> — {html.escape(c['tipo'])} {html.escape(c['tamanho'])}</p>",
           f"<p>{html.escape(c.get('descricao',''))}</p>",
           f"<p><strong>Sentidos:</strong> {html.escape(c.get('sentidos',''))}. <strong>Deslocamento:</strong> {html.escape(desl)}.</p>"]
    if rd_txt: bio.append("<p>" + html.escape(" | ".join(rd_txt)) + "</p>")
    if c.get("pericias"): bio.append("<p><strong>Perícias:</strong> " + html.escape(", ".join(c["pericias"])) + "</p>")
    if c.get("equipamento"): bio.append("<p><strong>Equipamento:</strong> " + html.escape(", ".join(c["equipamento"])) + "</p>")

    fmt = lambda xs: "; ".join(f"{a.get('arma')} {a.get('ataque')} ({a.get('dano')}, {a.get('critico')})" for a in xs)
    items = [arma(a, False, cid, i) for i, a in enumerate(melee)] + \
            [arma(a, True, cid, 50 + i) for i, a in enumerate(rng)] + \
            [poder(h, cid, i) for i, h in enumerate(c.get("habilidades_especiais") or [])]
    for it in items:
        it["_key"] = f"!actors.items!{gid(cid)}.{it['_id']}"
    nd = nd_num(c["nd"])
    img = "icons/svg/mystery-man.svg"
    return {
        "_id": gid(cid), "name": c["nome"], "type": "npc", "img": img, "folder": pasta,
        "system": {
            "atributos": {k: {"value": 0, "bonus": 0, "base": v, "racial": 0} for k, v in at.items()},
            "attributes": {
                "cd": 10 + half + max(at["int"], at["sab"], at["car"]),
                "pv": {"value": c["pontos_de_vida"], "min": -500, "max": c["pontos_de_vida"], "temp": 0},
                "pm": {"value": pm, "min": 0, "max": pm, "temp": 0},
                "movement": {"burrow": {"base": metros(desl, "escava"), "bonus": []},
                             "climb": {"base": metros(desl, "escala"), "bonus": []},
                             "fly": {"base": metros(desl, "voo"), "bonus": []},
                             "swim": {"base": metros(desl, "nata"), "bonus": []},
                             "walk": {"base": walk, "bonus": []}, "unit": "m", "hover": False, "tags": []},
                "defesa": {"base": c["defesa"] - at["des"], "value": 0, "outros": 0, "atributo": "des", "pda": 0,
                           "bonus": [], "condi": 0},
                "sentidos": {"value": sentidos, "custom": "" if set(sentidos) else c.get("sentidos", "")},
                "conjuracao": "int", "nivel": {"value": 1, "xp": {"value": 0, "pct": 0, "proximo": 0}},
                "nd": nd,
                "carga": {"value": 0, "base": 10, "bonus": [], "max": 0, "pct": 0, "encumbered": False,
                          "atributo": "for", "limit": 0}, "treino": 0},
            "detalhes": {"biography": {"value": "".join(bio)}, "raca": "", "tipo": tipo, "divindade": "",
                         "equipamento": ", ".join(c.get("equipamento") or []),
                         "resistencias": " | ".join(rd_txt), "tesouro": str(c.get("tesouro", "")),
                         "role": "solo", "origem": "", "ataquescac": fmt(melee), "movimento": desl,
                         "ataquesad": fmt(rng)},
            "tracos": {"tamanho": tam, "resistencias": res, "ic": {"value": [], "custom": ""},
                       "idiomas": {"value": ["comum"]}, "profArmaduras": {"value": []}, "profArmas": {"value": []}},
            "dinheiro": {"tl": 0, "to": 0, "tp": 0, "tc": 0},
            "pericias": per,
        },
        "items": items, "effects": [],
        "flags": {"tormenta20": {"version": "1.3.0.0"}, "ameacas-complementares-t20": {"nd": c["nd"]}},
        "prototypeToken": {"name": c["nome"], "actorLink": False, "disposition": -1, "displayBars": 20,
                           "displayName": 20, "bar1": {"attribute": "attributes.pv"},
                           "bar2": {"attribute": "attributes.pm"},
                           "width": {"peq": 1, "med": 1, "gra": 2, "eno": 3, "col": 4}.get(tam, 1),
                           "height": {"peq": 1, "med": 1, "gra": 2, "eno": 3, "col": 4}.get(tam, 1),
                           "texture": {"src": img}},
        "_key": "!actors!" + gid(cid),
    }


def main():
    os.makedirs(SRC, exist_ok=True)
    for f in glob.glob(os.path.join(SRC, "*.json")): os.remove(f)
    novos, pulados = [], []
    for f in sorted(glob.glob(os.path.join(RAIZ, "exports", "*.json"))):
        dados = json.load(open(f, encoding="utf-8"))
        pasta_nome = dados["categoria"].replace("Ameaças de Arton - ", "")
        pid = gid("pasta", pasta_nome)
        json.dump({"_id": pid, "name": pasta_nome, "type": "Actor", "folder": None, "sorting": "a", "sort": 0,
                   "color": None, "flags": {}, "_key": "!folders!" + pid},
                  open(os.path.join(SRC, f"_pasta_{pid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for c in dados["criaturas"]:
            if c["nome"] in JA_EXISTEM:
                pulados.append(c["nome"]); continue
            a = ator(c, pid)
            slug = re.sub(r"[^a-z0-9]+", "-", norm(c["nome"])).strip("-")[:50]
            json.dump(a, open(os.path.join(SRC, f"{slug}_{a['_id']}.json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            novos.append(c["nome"])
    print(len(novos), "novas;", len(pulados), "ja existentes")
    json.dump({"novas": novos, "puladas": pulados}, open(os.path.join(RAIZ, "build", "relatorio.json"), "w",
                                                          encoding="utf-8"), ensure_ascii=False, indent=1)


main()
