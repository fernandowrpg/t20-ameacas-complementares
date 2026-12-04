# Ameaças T20 para Roll20 (extensão Chrome e Firefox)

Extensão que importa para o Roll20 as 847 ameaças de Tormenta20 reunidas dos repositórios locais. Ela preenche a ficha **"Tormenta20 - Jogo do Ano"** no modo ameaça (`cstype = 1`).

| Fonte | Ameaças |
|---|---:|
| Ameaças de Arton | 426 |
| Bestiário de Arton | 181 |
| Ameaças Complementares (homebrew, `exports/`) | 92 |
| Deuses de Arton | 72 |
| Revista Tormenta20 #13 a #20 | 76 |

## Uso

Na sala do Roll20, o botão vermelho **Ameaças T20** (arrastável) abre o painel:

- busca por nome, filtro por fonte e por ND (`5` ou `3-8`);
- **Criar ficha nova** ou **Importar em ficha existente** (com opções de substituir as listas e renomear a ficha);
- **Baixar JSON (Grimório)**: a ficha no formato do importador do Grimório do Tormenta20.

Criar ficha nova exige ser Mestre da campanha.

## Instalação

Gere os pacotes com `python ferramentas/empacotar.py`. Eles ficam em `dist/`.

- **Chrome:** `chrome://extensions` → Modo do desenvolvedor → **Carregar sem compactação** → pasta `dist/chrome`.
- **Firefox:** `about:debugging` → Este Firefox → **Carregar extensão temporária** → `dist/ameacas-t20-roll20-firefox-<versão>.xpi`. Para instalar de forma permanente, assine como "não listada" no AMO.

## Atualizar os dados

Os scripts leem os repositórios irmãos (`t20-galrasia`, `ascensao`, `duelo-de-dragoes`, `t20-avatares-de-arton`) e o `exports/` deste repositório. A pasta dos repositórios é, por padrão, a que contém o `t20-exports`; dá para trocar com a variável `T20_REPOS`.

```
python ferramentas/gerar_dados.py   # extensao/data.js (+ saida/threats.json e problemas.txt)
python ferramentas/catalogo.py      # catalogo/ameacas-t20.{csv,json,md}
python ferramentas/empacotar.py     # dist/: .xpi (Firefox, MV2) e .zip (Chrome, MV3)
```

Suba `version` em `extensao/manifest.json` a cada nova versão.

## Estrutura

- `extensao/`: código da extensão (`manifest.json` base, `content.js`, `page.js`, `data.js` gerado, ícones).
- `ferramentas/t20lib.py`: monta a ficha do Roll20 a partir do texto da ficha (perícias pelo total do livro, ataques, habilidades, magias, campos `menace_*`).
- `ferramentas/gerar_dados.py`: lê notas `[!t20-ameaca]` dos vaults, o JSON homebrew e os avatares do Foundry.
- `ferramentas/empacotar.py`: gera ícones e os manifestos de cada navegador.
- `catalogo/`: lista de todas as ameaças com ND, tipo, PV, Defesa, fonte e arquivo de origem.
