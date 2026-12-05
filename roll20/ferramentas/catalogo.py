"""Catálogo (CSV/JSON/MD) de todas as ameaças de Tormenta20 dos repositórios locais e dos PDFs extraídos (fontes/pdf_blocos.json)."""
import csv, glob, json, os, re, sys
from fractions import Fraction

# pasta que contém os repositórios (t20-exports, t20-galrasia, ascensao...): padrão = pai deste repositório
AQUI = os.path.dirname(os.path.abspath(__file__))
GIT = os.environ.get("T20_REPOS", os.path.abspath(os.path.join(AQUI, "..", "..", "..")))
OUT = os.path.join(AQUI, "..", "catalogo"); os.makedirs(OUT, exist_ok=True)

def nd_num(nd):
    s = str(nd or "").strip().upper()
    if s == "S": return 21
    if s == "S+": return 22
    try: return float(Fraction(s))
    except Exception: return 99

def frontmatter(path):
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---", txt, re.S)
    if not m: return None
    fm = {}
    for line in m.group(1).splitlines():
        mm = re.match(r'^([\w_]+):\s*(.*)$', line)
        if mm:
            fm[mm.group(1)] = mm.group(2).strip().strip('"')
    return fm

rows = []

# 1) Notas de vault (tipo_nota: ameaca)
for vault in ["t20-galrasia", "ascensao", "duelo-de-dragoes"]:
    for p in glob.glob(f"{GIT}/{vault}/**/*.md", recursive=True):
        if "Templates" in p or "_modelos" in p: continue
        fm = frontmatter(p)
        if not fm or not fm.get("tipo_nota", "").startswith("amea"): continue
        rel = os.path.relpath(p, f"{GIT}/{vault}").replace("\\", "/")
        rows.append(dict(
            nome=fm.get("nome") or os.path.splitext(os.path.basename(p))[0],
            nd=fm.get("nd", ""), tipo=fm.get("tipo", ""), tamanho=fm.get("tamanho", ""),
            papel=fm.get("papel", ""), pv=fm.get("pv", ""), defesa=fm.get("defesa", ""),
            categoria=fm.get("categoria", ""), fonte=fm.get("fonte", ""), pagina=fm.get("pagina", ""),
            repo=vault, arquivo=rel))

# 2) t20-exports (ameaças complementares, JSON de origem)
for f in sorted(glob.glob(f"{GIT}/t20-exports/exports/*.json")):
    d = json.load(open(f, encoding="utf-8"))
    for c in d["criaturas"]:
        rows.append(dict(nome=c["nome"], nd=c.get("nd", ""), tipo=c.get("tipo", ""),
            tamanho=c.get("tamanho", ""), papel=c.get("papel", ""), pv=c.get("pontos_de_vida", ""),
            defesa=c.get("defesa", ""), categoria=d.get("categoria", ""),
            fonte="Ameaças Complementares (homebrew)", pagina="",
            repo="t20-exports", arquivo="exports/" + os.path.basename(f)))

# 3) t20-avatares-de-arton (fichas Foundry)
for f in sorted(glob.glob(f"{GIT}/t20-avatares-de-arton/src/avatares/*.json")):
    d = json.load(open(f, encoding="utf-8")); s = d["system"]; det = s.get("detalhes", {})
    bio = det.get("biography", {}).get("value", "")
    nd = (re.search(r"ND ([\w/+]+)", bio) or [None, ""])[1]
    pg = (re.search(r"p\. (\d+)", bio) or [None, ""])[1]
    rows.append(dict(nome=d["name"], nd=nd, tipo=det.get("tipo", ""), tamanho="",
        papel=det.get("role", ""), pv=s["attributes"]["pv"]["max"],
        defesa=s["attributes"].get("defesa", {}).get("value", ""), categoria="Avatares",
        fonte="Deuses de Arton", pagina=pg, repo="t20-avatares-de-arton",
        arquivo="src/avatares/" + os.path.basename(f)))

# 4) Livros em PDF (hoje o livro básico): blocos extraídos por pdf_ameacas.py
TAMANHOS = ("Minúsculo", "Minúscula", "Pequeno", "Pequena", "Médio", "Média", "Grande", "Enorme", "Colossal")
pdf = os.path.join(AQUI, "..", "fontes", "pdf_blocos.json")
if os.path.exists(pdf):
    d = json.load(open(pdf, encoding="utf-8"))
    for b in d["blocos"]:
        get = lambda pre: next((e for e in b["entries"] if e.startswith(pre)), "")
        pv = (re.search(r"[\d.]+", get("Pontos de Vida")) or [""])[0].replace(".", "")
        df = (re.search(r"Defesa (\d+)", get("Defesa")) or [None, ""])[1]
        tipo, tam = b["tipo"], ""
        mt = re.match(r"^(.*?)\s+(%s)$" % "|".join(TAMANHOS), tipo)
        if mt: tipo, tam = mt.groups()
        rows.append(dict(nome=b["nome"], nd=b["nd"], tipo=tipo, tamanho=tam, papel=" · ".join(b["icons"]), pv=pv,
            defesa=df, categoria="Livro básico", fonte=d["labels"].get(b["src"], b["src"]), pagina=b["page"],
            repo="t20-exports", arquivo="roll20/fontes/pdf_blocos.json"))

for r in rows: r["nd_num"] = nd_num(r["nd"])

# Únicas: mesmo nome + fonte conta uma vez (vaults galrasia/ascensao repetem o compêndio)
uniq = {}
for r in rows:
    k = (r["nome"].lower(), r["fonte"].lower())
    if k in uniq: uniq[k]["repos"].add(r["repo"])
    else: uniq[k] = dict(r, repos={r["repo"]})
uniq = sorted(uniq.values(), key=lambda r: (r["fonte"], r["nd_num"], r["nome"]))
for r in uniq: r["repos"] = ", ".join(sorted(r["repos"]))

cols = ["nome", "nd", "tipo", "tamanho", "papel", "pv", "defesa", "categoria", "fonte", "pagina", "repos", "repo", "arquivo"]
with open(f"{OUT}/ameacas-t20.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", delimiter=";"); w.writeheader(); w.writerows(uniq)
json.dump(uniq, open(f"{OUT}/ameacas-t20.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

# Markdown agrupado por fonte
from collections import defaultdict, Counter
by = defaultdict(list)
for r in uniq: by[r["fonte"] or "(sem fonte)"].append(r)
md = ["# Ameaças de Tormenta20 nos repositórios", "",
      f"{len(uniq)} ameaças únicas ({len(rows)} arquivos no total, contando cópias entre repositórios).", "",
      "| Fonte | Ameaças | Repositórios |", "|---|---:|---|"]
for fonte, lst in sorted(by.items()):
    md.append(f"| {fonte} | {len(lst)} | {', '.join(sorted({x for r in lst for x in r['repos'].split(', ')}))} |")
for fonte, lst in sorted(by.items()):
    md += ["", f"## {fonte} ({len(lst)})", "", "| Nome | ND | Tipo | Papel | PV | Def | Categoria | Pág. |", "|---|---|---|---|---:|---:|---|---:|"]
    for r in lst:
        md.append(f"| {r['nome']} | {r['nd']} | {r['tipo']} | {r['papel']} | {r['pv']} | {r['defesa']} | {r['categoria']} | {r['pagina']} |")
open(f"{OUT}/ameacas-t20.md", "w", encoding="utf-8").write("\n".join(md) + "\n")

print("arquivos:", len(rows), "únicas:", len(uniq))
print(Counter(r["repo"] for r in rows))
for fonte, lst in sorted(by.items()): print(f"  {fonte}: {len(lst)}")
