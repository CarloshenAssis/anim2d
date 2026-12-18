# anim2d

Ferramenta local de animação quadro a quadro para manter a pintura do cenário entre exposições. Cada trilha expõe um desenho por um intervalo. Céu, montanhas, chão, personagens e efeitos avançam independentemente. A câmera move a composição. Um ajuste de expressão gera um novo PNG com os pixels externos à máscara preservados.

## Instalar e experimentar

Requer Python 3.10 ou superior. A composição e o QC rodam em CPU. Para MP4, instale FFmpeg com o encoder libx264 e coloque o executável no PATH. O extra MCP instala o SDK Python oficial.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[mcp,dev]"
anim2d doctor
pytest -q
python examples/placas.py /tmp/meu-plano
anim2d validate /tmp/meu-plano --json
anim2d render /tmp/meu-plano --out renders --format mp4 --format gif --format spritesheet
anim2d qc /tmp/meu-plano --out outputs/revisao --video
```

Use uma pasta nova para o exemplo. No Windows, ative o venv com `.venv\Scripts\Activate.ps1` no PowerShell e adapte os caminhos. Para usar só a CLI, instale com `pip install -e .`.

## Projeto e movimento

`anim2d init meu-projeto` cria uma X-sheet com um blank explícito. Edite `xsheet.json` ou use `xsheet.yaml`. O leitor aceita o arquivo ou a pasta do projeto. Cada asset tem um caminho relativo à folha. A ordem z cresce do fundo para a frente. Cada célula tem a forma `[início, fim, asset ou null, x, y]`. Os quadros são inteiros, começam em 1 e incluem as duas pontas. Cada trilha cobre o plano inteiro. A 24 fps, um desenho em 2s ocupa dois quadros, ou 1/12 de segundo.

A folha mínima com dois atores e as âncoras dos punhos está em [contact-mini.json](tests/fixtures/contact-mini.json). Os arquivos de arte dessa fixture são criados pelo teste. Para um projeto já com arte sintética, use o script do exemplo acima.

| Campo | Uso |
|---|---|
| `size`, `fps`, `frames` | Largura/altura, taxa racional como `[24,1]` e número de quadros |
| `locked: true` na trilha | Fixa o ID da placa em todas as células. Pan, parallax e zoom continuam disponíveis |
| `pivot`, `keys` | Pivô no desenho e chaves com `frame`, deslocamentos `x/y`, `rotation` horária, `scale` positiva e `opacity` |
| `curve` na chave de chegada | `linear`, `ease_in`, `ease_out`, `ease_in_out` ou `overshoot`. Canais ausentes herdam o valor anterior |
| `arc` ou `controls` | Altura do arco em px, ou dois pontos de controle de Bézier cúbica no espaço de deslocamento. Um breakdown é uma chave no meio da trajetória |
| `z_keys` | Lista de objetos como `{"frame": 8, "z": 3}` para trocar a ordem no quadro exato |
| `camera.keys` | Pan em px de cena e `zoom` em torno da origem superior esquerda. O pan é multiplicado pelo `parallax` da placa |
| `camera.shake` | Objeto como `{"start":8,"end":10,"seed":9,"amplitude":2}`. Fora do intervalo, deslocamento adicional zero |
| `constraints` | Contato entre duas referências `trilha.âncora`, com `range` inclusivo e `tol1080` em px equivalentes a 1080p |

A transformação aplica pivô, escala, rotação, posição da célula, deslocamento e câmera. O compositor mistura as camadas em luz linear e alpha pré-multiplicado. Cada render cria seu próprio diretório com PNGs RGBA numerados desde `frame_000001.png`. O MP4 recebe fundo preto e padding à direita/embaixo quando a dimensão é ímpar. O spritesheet acompanha um atlas JSON com retângulos em ordem de exposição e taxa racional.

### Storyboard do Carlos

```bash
anim2d validate tests/fixtures/storyboard.json --json
anim2d plan tests/fixtures/storyboard.json --json
```

“O desvio” compila em nove painéis, 96 quadros a 24 fps e três planos. S02 ocupa 25–72. O contato ocupa 40–52 na montagem, ou 16–28 no plano. O resultado inclui células, intervalos locais e globais, eventos e `pending_art`. Os nove desenhos pendentes permitem planejar e bloqueiam o render até que os arquivos de arte sejam associados.

## Recorte e ajuste local

```bash
anim2d cutout personagem.png --method chroma --color '#00ff00' --tolerance 30 --out ator.png
anim2d fix --base original.png --candidate candidato.png --mask olhos.png --out rosto-v2.png
```

O recorte automático conserva alpha existente e usa chroma verde como alternativa para imagem opaca. `threshold` remove os pixels cuja luminância fica abaixo ou no limiar. Para segmentação opcional, instale `pip install "rembg[cpu]"` e forneça um U2Net ONNX já disponível com `--method rembg --model /caminho/modelo.onnx`. A sessão usa CPU e o arquivo indicado pelo operador.

Prepare base, candidato e máscara nas mesmas dimensões. Branco autoriza substituir, cinza mistura e preto conserva o RGBA original. O comando exige um nome de saída novo e rejeita edição sem efeito visível. Para aplicar a mudança só em uma ocorrência, associe o novo PNG à célula correspondente e divida o intervalo se necessário.

## Geração manual, mock e Gemini

Uma rodada recebe um `--prompt` por desenho. As opções `--ref` são cumulativas e preservam a ordem. Coloque primeiro a ficha e depois o quadro anterior revisado. Uma exposição repetida reutiliza o mesmo asset.

```bash
anim2d generate --provider manual --prompt "P02, baixar o olhar" --ref ficha.png --ref anterior.png --out outputs
anim2d generate --import-manual outputs/manual-EXEMPLO --out outputs
anim2d generate --provider mock --prompt "pose de passagem" --out outputs
anim2d generate --provider gemini --prompt "P02, baixar o olhar" --ref ficha.png --ref anterior.png --max-images 3 --dry-run --out outputs
```

No modo manual, abra o diretório retornado em `output`. Envie os textos e as referências copiadas ao ChatGPT ou Meta AI por conta própria. Salve os PNGs em `candidates/` com os nomes do manifesto e substitua `manual-EXEMPLO` pelo diretório real ao importar. A importação confere o formato e entrega cópias em um novo diretório para revisão.

No modo Gemini, defina `GEMINI_API_KEY` no ambiente do processo. No Bash, é possível fornecer a chave sem eco ou registro do valor no histórico:

```bash
read -rs -p 'Chave Gemini: ' GEMINI_API_KEY
export GEMINI_API_KEY
```

O dry-run informa a contagem e as referências sem chamada de rede. **Omitir `--dry-run` na CLI Gemini inicia o envio e pode gerar cobrança.** A trava `--max-images` vale para toda a rodada, tem padrão 10 e exige inteiro positivo. Um excesso é recusado antes do primeiro envio. O adaptador envia um pedido por prompt ao REST `:generateContent`, sem retentativas automáticas. Em falha parcial, confira o manifesto e os candidatos já gravados. O modelo padrão é `gemini-2.5-flash-image`. Escolha outro com `--model`, por exemplo `gemini-3.1-flash-image` ou `gemini-3-pro-image`, conforme disponibilidade na conta. [Documentação do Gemini](https://ai.google.dev/gemini-api/docs/image-generation)

## Revisão de uma pasta de imagens

```bash
anim2d qc --frames quadros --out outputs/qc
anim2d qc --frames quadros --mask cenario.png --limits '{"area_pct":12,"background_pct":0}' --video --out outputs/qc-mascara
```

PNG, WebP e JPEG entram em ordem numérica natural. Use um plano contínuo por pasta. Abra `qc.md` para localizar o primeiro alerta, `diff/` para ver onde a imagem mudou, `onion/` para sobrepor os vizinhos e `contact.png` para ler a sequência. `preview.gif` é uma prévia reduzida e `--video` também exporta MP4. O quadro 1 serve de referência. O relatório compara cada quadro seguinte ao anterior na resolução original. Para pastas soltas a taxa de prévia é 24 fps.

O JSON guarda métricas, limites e falhas por quadro. A área alterada conta diferenças superiores a 12 níveis em algum canal. A máscara explícita compara qualquer diferença na região branca. Em projeto com placas travadas, o QC recompõe o fundo esperado na câmera atual e compara onde as placas estão visíveis. Para detectar também uma substituição da fonte entre execuções, guarde no asset o campo opcional `rgba_sha256`, o SHA-256 dos bytes RGBA decodificados em ordem de linhas. A validação confere essa assinatura antes da composição. Em imagens achatadas, a estimativa pelas faixas laterais de 10% pode incluir um ator, corte ou pan. Forneça uma máscara quando precisar medir uma região conhecida.

Além de `area_pct` e `background_pct`, ajuste `palette_pct` (variação de histogramas RGB), `silhouette_pct` (área de diferença entre máscaras alpha) e `displacement_px`. Em projeto, deslocamento é o máximo entre origens e âncoras homólogas das trilhas antes da câmera. Em imagens isoladas, mede o deslocamento do centro da silhueta alpha. Numa imagem achatada opaca, o alpha cobre a tela e essa medida não identifica o movimento do ator. A restrição de contato usa a geometria anterior ao zoom e ao shake. O QC registra alertas para decisão humana.

## MCP local

Escolha a pasta dos projetos como raiz autorizada e coloque ali as entradas e os destinos. Os exemplos abaixo usam `/workspace/anim2d`; substitua pelo caminho absoluto da sua instalação e pela raiz desejada. No Windows, o executável costuma ser `.venv\Scripts\anim2d-mcp.exe`. O servidor usa stdio e envia logs a stderr. A geração MCP inicia com `dry_run=true`.

| Ferramenta | Operação |
|---|---|
| `plan_xsheet` / `validate_project` | Compilar o plano / conferir contratos e pendências |
| `cutout_character` / `apply_mask_fix` | Extrair alpha / recompor região autorizada |
| `generate_inbetweens` | Planejar ou executar rodada limitada |
| `render_preview` / `run_qc` | Exportar composição / medir sequência e contatos |

**Claude Code.** No projeto, registre o servidor e consulte `/mcp`. [Guia de MCP do Claude Code](https://code.claude.com/docs/en/mcp)

```bash
claude mcp add --transport stdio anim2d -- /workspace/anim2d/.venv/bin/anim2d-mcp --root /workspace/anim2d
```

**Claude Desktop.** Mescle a entrada abaixo em `claude_desktop_config.json` nas configurações de desenvolvedor e reinicie o cliente.

```json
{
  "mcpServers": {
    "anim2d": {
      "command": "/workspace/anim2d/.venv/bin/anim2d-mcp",
      "args": ["--root", "/workspace/anim2d"]
    }
  }
}
```

**Muse Code.** Em `~/.config/muse/settings.json` (ou `$XDG_CONFIG_HOME/muse/settings.json`), configure o servidor stdio e confira a conexão em `/mcp`. [Guia de MCP do Muse Code](https://meta-models.github.io/muse-code-sdk/next/guides/extend/mcp-servers/)

```json
{
  "schema_version": 1,
  "mcpServers": {
    "anim2d": {
      "type": "stdio",
      "command": "/workspace/anim2d/.venv/bin/anim2d-mcp",
      "args": ["--root", "/workspace/anim2d"]
    }
  }
}
```

**Codex.** Adicione a tabela em `~/.codex/config.toml` e confira com `codex mcp list`. Em todos os clientes, uma primeira chamada local é `validate_project` com `{"project":"tests/fixtures/storyboard.json"}` quando a raiz é este repositório. [MCP no Codex](https://developers.openai.com/codex/mcp)

```toml
[mcp_servers.anim2d]
command = "/workspace/anim2d/.venv/bin/anim2d-mcp"
args = ["--root", "/workspace/anim2d"]
```

## Skill de direção

A fonte está em [skills/animacao-2d-manhwa](skills/animacao-2d-manhwa/SKILL.md). A distribuição inclui a cópia de projeto em `.claude/skills/`. Para instalar no Codex, rode na raiz do projeto com permissão de escrita:

```bash
mkdir -p .agents/skills
cp -R skills/animacao-2d-manhwa .agents/skills/
```

As quatro fichas em `knowledge/` cobrem princípios de animação, smear e impacto, câmera e ambiente e tolerâncias de mudança. Os resultados dos ensaios da v1 estão em [BUILD_REPORT.md](BUILD_REPORT.md).
