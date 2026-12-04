# Ameaças Complementares (Tormenta20)

Módulo para Foundry VTT v13 (sistema Tormenta20) com um compendium de ameaças que não existem no sistema nem no Bestiário de Arton.

## Instalação

No Foundry: **Add-on Modules → Install Module**, cole o manifesto:

```
https://github.com/fernandowrpg/t20-ameacas-complementares/releases/latest/download/module.json
```

## Extensão para Roll20

A pasta [`roll20/`](roll20/README.md) tem uma extensão para Chrome e Firefox que importa estas e as demais ameaças dos livros para fichas de ameaça do Roll20.

## Estrutura

- `exports/`: ameaças exportadas (JSON de origem)
- `build/gerar.py`: converte as exportações em fichas do Tormenta20 (`src/ameacas/`). Para ignorar as criaturas que já existem em outros módulos, use a lista `JA_EXISTEM`.
- `.github/workflows/release.yml`: ao criar uma tag `vX.Y.Z`, gera as fichas, empacota o compendium e publica a release.

## Nova versão

```
git tag v1.0.1
git push origin v1.0.1
```
