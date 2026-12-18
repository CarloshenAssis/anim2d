---
name: animacao-2d-manhwa
description: Planejar, animar e revisar animação 2D quadro a quadro em estilo manhwa pintado com a ferramenta anim2d (CLI ou MCP). Usar ao montar ou ler X-sheet, temporizar painéis em 1s/2s, compor personagens sobre placas de cenário travadas, fazer parallax, pan, zoom ou shake de câmera, gerar intermediários (in-betweens), recortar personagem, rodar QC, corrigir fervura (boiling), contato entre punhos/mãos ou ajustar olhos e expressão com máscara. Também quando o usuário disser "animar", "intermediários", "in-between", "cena de luta", "smear", "cenário mexendo" ou "QC da animação".
---

## Antes de começar

A skill depende do pacote `anim2d` (Python 3.10+). Confira nesta ordem:

1. **Ferramentas MCP disponíveis** (`plan_xsheet`, `run_qc`...): use-as. Os caminhos são relativos à raiz passada em `anim2d-mcp --root`.
2. **Sem MCP**: use a CLI equivalente com `--json`. Se `anim2d` não existir, instale numa venv a partir do repositório: `pip install -e ".[mcp,dev]"` (o extra `mcp` fixa `mcp<2`; o SDK 2.x quebra o servidor).
3. **Vídeo**: `anim2d doctor` precisa mostrar `ffmpeg`. Sem ele, renderize só `png`/`gif`/`spritesheet`.

| MCP | CLI |
|---|---|
| `plan_xsheet(project)` | `anim2d plan PROJ --json` |
| `validate_project(project)` | `anim2d validate PROJ --json` |
| `cutout_character(source, out, method)` | `anim2d cutout SRC --out OUT --method auto` |
| `generate_inbetweens(prompts, out, provider, references, max_images, dry_run)` | `anim2d generate --prompt "..." --ref REF --out OUT --provider manual --dry-run` |
| `render_preview(project, out, formats)` | `anim2d render PROJ --out OUT --format png --format mp4` |
| `run_qc(out, project, frames, mask, limits, video)` | `anim2d qc PROJ --out OUT [--mask M] [--limits '{...}'] [--video]` |
| `apply_mask_fix(base, candidate, mask, out)` | `anim2d fix --base B --candidate C --mask M --out OUT` |

Projeto novo: `anim2d init PROJ`. Formato da X-sheet (células, `keys`, `camera`, `constraints`): veja o README do repositório.

## Do painel à exposição

### 1. Planejar o tempo
- Rode `plan_xsheet`. Leia `frames`, `fps`, `timeline` e `pending_art` (arte ausente vira pendência com ID).
- Antes de pedir desenhos, marque: poses que mudam a leitura, instante de contato e holds.
- Um painel de 12 quadros pode ter vários desenhos ou um único desenho sustentado.
- Referência: [princípios aplicados à luta](knowledge/12-principios-luta.md).

### 2. Travar o espaço
- Fixe eixo (180°), lado do olhar, origem da câmera e ordem z das placas.
- Cada personagem em PNG com alpha; cada efeito em trilha própria; placas com `locked: true`.
- Margens para pan/zoom: [câmera e ambiente](knowledge/camera-e-ambiente.md).

### 3. Definir limites
- Por plano: o que pode mover, materiais a conservar, região protegida.
- Registre âncoras na arte de cada vista e o intervalo de contato em `constraints`.
- Tolerâncias por resolução/enquadramento: [limites de mudança](knowledge/limites-de-mudanca.md).

### 4. Ajustar movimento
- Mudar o tempo de uma pose → edite as células.
- Trajetória no plano da imagem → chaves de movimento (`keys`, `curve`, `arc`).
- Mão passando atrás do rosto → desenhe o breakdown que resolve a oclusão.
- Vista nova → peça desenho novo; compare com a ficha da mesma vista e os dois vizinhos antes de usar como referência.

### 5. Gerar intermediários
- Sempre faça primeiro o dry-run de `generate_inbetweens` e informe quantos desenhos inéditos serão criados.
- Padrão: `provider="manual"` (gera pacote com prompts e referências). Use `gemini` só se o animador pedir, com `max_images` finito.
- Cada prompt identifica: ficha do personagem, quadro anterior, pose alvo, partes protegidas.
- Exponha na X-sheet só o candidato escolhido.
- Efeito de um quadro: [smear e impacto](knowledge/smear-e-impacto.md).

### 6. Renderizar e revisar
- Rode `validate_project`, `render_preview` e `run_qc`.
- No QC, abra `qc.md`, `contact.png`, `preview.gif`, o diff e o onion do quadro sinalizado.
- Faixa inteira acesa nas montanhas → confira placa, câmera e corte.
- Dois contornos na manga podem ser espaçamento previsto, não erro.
- Revise em velocidade normal e quadro a quadro.

### 7. Corrigir só o defeito
- Para olhos/expressão: base PNG em resolução original, máscara em tons de cinza, candidato na mesma tela.
- `apply_mask_fix` sempre em arquivo novo (o exterior da máscara fica idêntico).
- Divida a célula da ocorrência para usar a nova arte, preservando as outras exposições.
- Compare borda, leitura dos olhos e vizinhos. Repita o QC do trecho.

### 8. Entregar
- Encaminhe o trecho e suas pendências para aprovação humana.
- Registre plano, desenho, versão e parecer do animador.
- Distância zero entre âncoras pode coexistir com uma mão visualmente desconectada do braço: o QC não substitui o olho.

## Como ler as saídas

`generate_inbetweens` em dry-run devolve só o plano, sem gerar nada:

```json
{"provider": "manual", "count": 3, "max_images": 10, "dry_run": true,
 "model": null, "references": ["ficha_A.png", "q14.png"]}
```

Sem dry-run, acrescenta `"output": ".../run"` com `manifest.json` (itens `drawing_0001`...), `candidates/` e, no manual, um `.txt` por prompt e `references/`.

`run_qc` devolve um resumo e grava `qc.json`, `qc.md`, `contact.png` e `preview.gif`:

```json
{"output": "/.../q", "frames": 24, "boiling_frames": [9, 10],
 "flagged_frames": [9, 10, 16]}
```

- `boiling_frames`: cenário mudou onde deveria estar parado (alerta `background_pct`). Prioridade máxima.
- `flagged_frames`: qualquer alerta (área, contato, cenário). Abra a linha do quadro em `qc.md` para ver `Área alterada %`, `Cenário alterado %` e quais alertas dispararam.
- A linha "Cenário —" diz como o fundo foi medido: máscara explícita, placas travadas recompostas ou estimativa pelas bordas (menos confiável; prefira passar `mask`).

## Erros de direção recorrentes

- **Rotação plana do rosto** mantém a mesma orelha visível na virada inteira. Desenhe a vista intermediária quando mudar o que se vê.
- **Máscara ampla demais** deixa repintar cabelo ao ajustar a sobrancelha. Encolha a região e reveja os fios que cruzam o olho.
- **Zoom começando no contato** esconde separação entre os punhos. Confira a tomada primeiro com câmera fixa e efeitos ocultos.
