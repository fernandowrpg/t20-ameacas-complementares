# Ameaças Complementares (Tormenta20)

Módulo para Foundry VTT v13 (sistema Tormenta20) com um compendium de ameaças que não existem no sistema nem no Bestiário de Arton.

## Instalação

No Foundry: **Add-on Modules → Install Module**, cole o manifesto:

```
https://github.com/fernandowrpg/t20-ameacas-complementares/releases/latest/download/module.json
```

## Extensão para Roll20

A pasta [`roll20/`](roll20/README.md) tem uma extensão para Chrome e Firefox que importa estas e as demais ameaças dos livros para fichas de ameaça do Roll20. São 927 ameaças:

| Fonte | Ameaças |
|---|---:|
| Ameaças de Arton | 426 |
| Bestiário de Arton | 181 |
| Ameaças Complementares (este módulo) | 92 |
| Tormenta20 Jogo do Ano (livro básico) | 80 |
| Deuses de Arton | 72 |
| Revista Tormenta20 #13 a #20 | 76 |

As ameaças do livro básico são extraídas do PDF por `roll20/ferramentas/pdf_ameacas.py`. A lista completa, com ND, tipo, PV, Defesa e página, está em [`roll20/catalogo/`](roll20/catalogo/ameacas-t20.md).

## Estrutura

- `exports/`: ameaças exportadas (JSON de origem)
- `build/gerar.py`: converte as exportações em fichas do Tormenta20 (`src/ameacas/`). Para ignorar as criaturas que já existem em outros módulos, use a lista `JA_EXISTEM`.
- `.github/workflows/release.yml`: ao criar uma tag `vX.Y.Z`, gera as fichas, empacota o compendium e publica a release.

## Nova versão

```
git tag v1.0.1
git push origin v1.0.1
```
