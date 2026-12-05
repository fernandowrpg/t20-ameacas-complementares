# Ameaças T20 para Roll20 (extensão Chrome e Firefox)

Extensão que importa para o Roll20 as ameaças de Tormenta20 reunidas dos repositórios locais e do livro básico. Ela preenche a ficha **"Tormenta20 - Jogo do Ano"** no modo ameaça (`cstype = 1`).

| Fonte | Ameaças |
|---|---:|
| Ameaças de Arton | 426 |
| Bestiário de Arton | 181 |
| Ameaças Complementares (homebrew, `exports/`) | 92 |
| Deuses de Arton | 72 |
| Revista Tormenta20 #13 a #20 | 76 |
| Tormenta20 Jogo do Ano (livro básico, PDF) | 80 |

## Novidades da 2.2.4

- **A janela abre sempre.** Antes, se o mouse mexia um pouco durante o clique, a extensão entendia que você estava arrastando o botão e a janela não abria. Agora só conta como arrasto a partir de 5 px de movimento.
- **Os botões de importar ficam sempre visíveis**, mesmo em telas baixas (ex.: notebook 1366×768). Quando falta espaço, a lista de resultados encolhe e, depois, os filtros, que rolam dentro da caixa deles.
- A janela volta para dentro da tela quando cresce depois de aberta (ao escolher uma ameaça ou **Importar em ficha existente**) e não começa mais acima do topo da tela.

Versões anteriores e os pacotes de cada uma estão nas [releases](https://github.com/fernandowrpg/t20-ameacas-complementares/releases) com tag `roll20-v…`.

## Uso

Na sala do Roll20, o botão **Ameaças T20** (arrastável) abre o painel:

- janela arrastável pelo título (não passa por cima do chat; duplo clique no título a devolve para junto do botão);
- busca por nome e filtros em botões liga/desliga por **Fonte**, **Tipo**, **Subtipo** (mostra só os subtipos dos tipos marcados), **Categoria** (Solo, Especial, Lacaio) e **ND** (faixa com mínimo e máximo; cada filtro ocupa uma linha que rola para os lados);
- tema claro/escuro igual ao do Roll20, com chave no cabeçalho para trocar;
- **Criar ficha nova** ou **Importar em ficha existente** (com opções de substituir as listas e renomear a ficha);
- **Baixar JSON (Grimório)**: a ficha no formato do importador do Grimório do Tormenta20.

Criar ficha nova exige ser Mestre da campanha.

## Instalação

Baixe os pacotes da [última release da extensão](https://github.com/fernandowrpg/t20-ameacas-complementares/releases/tag/roll20-v2.2.4): `ameacas-t20-roll20-chrome-<versão>.zip` (extraia numa pasta) e `ameacas-t20-roll20-firefox-<versão>.xpi`.

Para gerar os pacotes a partir do repositório, eles ficam em `roll20/dist/`. Rode, na raiz do repositório:

```powershell
python roll20/ferramentas/empacotar.py
```

### Chrome

1. Abra `chrome://extensions`.
2. Ligue **Modo do desenvolvedor**, no canto superior direito.
3. Clique em **Carregar sem compactação** e escolha a pasta extraída do `.zip` (ou `roll20/dist/chrome`). Escolha a pasta, não o `.zip`.
4. Abra ou recarregue a sala no Roll20. O botão **Ameaças T20** aparece no canto inferior esquerdo.

A extensão continua instalada quando você fecha o Chrome. Para atualizar, troque os arquivos da pasta pelos da versão nova e clique em **↻ Recarregar** no cartão da extensão em `chrome://extensions`.

### Firefox

#### Para testar (até fechar o Firefox)

1. Abra `about:debugging`.
2. Clique em **Este Firefox** e depois em **Carregar extensão temporária…**.
3. Escolha o arquivo `roll20/dist/ameacas-t20-roll20-firefox-<versão>.xpi`.
4. Abra ou recarregue a sala no Roll20.

A extensão some quando o Firefox fecha. Isso acontece porque ela não tem a assinatura da Mozilla.

#### Para deixar instalada de vez

Escolha uma destas opções:

- **Assinar como "não listada"** no site de extensões da Mozilla (addons.mozilla.org). Envie o `.xpi`, escolha **Por conta própria**, baixe o `.xpi` assinado e arraste para uma janela do Firefox. Ela não fica pública e funciona no Firefox comum. Essa é a melhor opção.
- **Usar o Firefox Developer Edition ou o Nightly.** Em `about:config`, mude `xpinstall.signatures.required` para `false` e arraste o `.xpi` para a janela.

### Nos dois navegadores

- Criar ficha nova exige ser Mestre da campanha.
- Se o botão não aparecer, recarregue a página da sala. A extensão só funciona nas páginas `app.roll20.net/editor`.
- Se a janela não abrir ou os botões de importar não aparecerem, confira se a versão instalada é a 2.2.4 ou mais nova (em `chrome://extensions` ou `about:debugging`).
- Para devolver a janela para junto do botão, dê um duplo clique no título dela.

## Atualizar os dados

Os scripts leem os repositórios irmãos (`t20-galrasia`, `ascensao`, `duelo-de-dragoes`, `t20-avatares-de-arton`) e o `exports/` deste repositório. A pasta dos repositórios é, por padrão, a que contém o `t20-exports`; dá para trocar com a variável `T20_REPOS`.

O livro básico vem do PDF `jamboeditora-t20-jogo-do.pdf`, procurado em `Downloads` (ou na pasta da variável `T20_PDFS`). Os blocos extraídos ficam salvos em `fontes/pdf_blocos.json`, então o `gerar_dados.py` não precisa do PDF; só rode o `pdf_ameacas.py` de novo se mudar o PDF ou as correções em `pdf_config.json`.

```
python ferramentas/pdf_ameacas.py   # fontes/pdf_blocos.json, a partir dos PDFs de ferramentas/pdf_config.json (~2 min)
python ferramentas/gerar_dados.py   # extensao/data.js (+ saida/threats.json e problemas.txt)
python ferramentas/catalogo.py      # catalogo/ameacas-t20.{csv,json,md}
python ferramentas/empacotar.py     # dist/: .xpi (Firefox, MV2) e .zip (Chrome, MV3)
```

Suba `version` em `extensao/manifest.json` a cada nova versão.

## Estrutura

- `extensao/`: código da extensão (`manifest.json` base, `content.js`, `page.js`, `data.js` gerado, ícones).
- `ferramentas/t20lib.py`: monta a ficha do Roll20 a partir do texto da ficha (perícias pelo total do livro, ataques, habilidades, magias, campos `menace_*`).
- `ferramentas/gerar_dados.py`: lê notas `[!t20-ameaca]` dos vaults, o JSON homebrew e os avatares do Foundry.
- `ferramentas/pdf_ameacas.py` + `pdf_config.json`: extrai as fichas dos PDFs (extrator da skill) com as correções por ficha.
- `fontes/pdf_blocos.json`: blocos extraídos dos PDFs.
- `ferramentas/empacotar.py`: gera ícones e os manifestos de cada navegador.
- `catalogo/`: lista de todas as ameaças com ND, tipo, PV, Defesa, fonte e arquivo de origem.
