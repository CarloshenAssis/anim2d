# Relatório de construção da v1

Entrega local em 18/12/2026, Linux, Python 3.13.5. Instalação editável em `.venv` com os extras MCP e dev. **27 testes pytest passaram, sem falhas ou skips.** A sequência da pedra apresentou o primeiro alerta de cenário no quadro 08. Em primeiro contato, as onze transições apresentaram alerta.

## Implementação e evidências

| Área | Entrega | Evidência |
|---|---|---|
| X-sheet e storyboard | JSON/YAML, tempos inclusivos, blanks, holds por trilha, referências, âncoras, câmera e compilação editorial | “O desvio” compilou em 96 quadros a 24 fps, 1920×1080, três planos e nove painéis com arte pendente. S02 vai de 25 a 72. O toque começa em 40 e termina em 52 |
| Camadas e movimento | Placas com ID travado, assinatura RGBA opcional, z discreto, personagens e FX com alpha, pivô, curvas, arcos, Bézier, pan, zoom, parallax e shake determinístico | Testes de composição em luz linear, pixels de cenário, curvas, transformação de ponto e alteração de um pixel de placa assinada |
| Edição e geração | Recorte alpha/chroma/threshold, integração opcional com rembg por ONNX local, correção por máscara, exportação/importação manual, mock e Gemini REST limitado | Verificação exata do exterior RGBA, rejeição de no-op, round-trip de PNG manual, HTTP simulado com duas referências, erro 429, dry-run e recusa antes do envio acima do teto |
| QC | Métricas por quadro, máscaras, contato, diffs, onion, folha de contato, GIF/MP4, JSON e Markdown | Dois punhos coincidem em (960,540) e depois (970,540) no contact-mini. Um desvio injetado de 8 px falha somente nas exposições alteradas. Duas pastas reais analisadas em resolução original |
| Exportação | Pasta nova por render, PNG numerado, H.264 yuv420p com padding para dimensão par, GIF e spritesheet com atlas | MP4 de entrada ímpar 33×25 exportado em 34×26 no teste. Exemplo com 12 PNGs, MP4, GIF e atlas |
| CLI, MCP e skill | Nove subcomandos CLI, sete ferramentas MCP sobre os mesmos serviços, raiz restrita e dry-run MCP padrão. Skill em pt-BR com quatro fichas práticas | Cliente oficial realizou initialize, tools/list e tools/call por stdio. Travessia com dois pontos, caminho absoluto externo e link simbólico externo foram recusados. Skill validada e cópia Claude conferida |

## Comandos executados

Comandos relativos à raiz do repositório. Os equivalentes abaixo usam o venv ativado.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[mcp,dev]"
pip check
pytest -q
anim2d --help
anim2d doctor
anim2d validate tests/fixtures/storyboard.json --json
anim2d plan tests/fixtures/storyboard.json --json
python examples/placas.py /tmp/anim2d_exemplo_v1
anim2d render /tmp/anim2d_exemplo_v1 --out /tmp/anim2d_exemplo_v1/renders --format mp4 --format gif --format spritesheet
anim2d qc /tmp/anim2d_exemplo_v1 --out /tmp/anim2d_exemplo_v1/qc-final --video
anim2d generate --provider gemini --prompt teste --dry-run --out /tmp/anim2d_exemplo_v1/sem-envio
anim2d qc --frames /workspace/animacao_carlos/01-pedra --out /tmp/anim2d_qc_pedra
anim2d qc --frames /workspace/animacao_carlos/03-primeiro-contato --out /tmp/anim2d_qc_contato
claude mcp add --help
codex mcp add --help
```

Pillow 13.0.0, NumPy 2.5.5, PyYAML 6.0.5, MCP 1.30.0, pytest 9.2.0 e FFmpeg 7.1.6. O pip confirmou dependências consistentes. No exemplo sintético, o QC registrou zero alertas. O ffprobe com contagem de quadros decodificados confirmou H.264, yuv420p, 160×90, 24/1 fps, 12 quadros e duração de 0,500 s. O dry-run de Gemini retornou um desenho previsto e teto 10. O teste de HTTP usou exclusivamente respostas em memória.

## QC dos WebPs reais

Cada pasta contém 12 imagens. O primeiro quadro inicia a referência. O percentual abaixo mede pixels com diferença superior a 12 níveis em pelo menos um canal nas faixas de 10% à esquerda e à direita. Um alerta de cenário aparece acima de 2% nessa região.

| Entrada | Transições | Medição nas bordas | Resultado |
|---|---|---:|---|
| 01-pedra | 01→02 até 06→07 | 0 a 0,00020% | Seis transições estáveis. A área alterada na imagem inteira ficou entre 0,050% e 0,137% |
| 01-pedra | 07→08 | 39,201% | Primeiro alerta de cenário no quadro 08 |
| 01-pedra | 08→09 até 11→12 | 43,015% a 76,534% | Alertas também nos quadros 09–12 |
| 03-primeiro-contato | 01→02 até 11→12 | 58,283% a 89,413% | Alertas nos quadros 02–12 |

As duas saídas incluem onze mapas de diferença, onze onions, folha de contato, GIF e os relatórios `qc.json` e `qc.md`. Os resultados ficam em `/tmp/anim2d_qc_pedra` e `/tmp/anim2d_qc_contato`. Os WebPs originais continuam fora da distribuição.

## Limitações e pendências

- O storyboard é um rascunho textual. As nove artes e a aprovação humana da atuação continuam pendentes. Guias de contato, correção de máscara e métricas de paleta/silhueta contam como verificações técnicas.
- Nos quadros achatados, a estimativa de cenário pode reagir a câmera, corte ou passagem de personagem pelas bordas. Uma máscara de cenário conhecida permite medição exata. Sem alpha ou marcos anotados, o movimento interno dos personagens requer revisão visual.
- O pacote foi exercitado neste ambiente Linux. Os exemplos de configuração dos clientes estão no README. A prova de interoperabilidade executada usa o cliente Python oficial via stdio. Os aplicativos gráficos, Muse Code, outras versões do Python e Windows não foram ensaiados aqui.
- A integração rembg requer pesos externos fornecidos pelo operador. Os testes cobriram os recortes locais e o fallback sem rembg. A chamada Gemini real e o processamento por pesos ONNX ficaram sem ensaio ao vivo. Nenhum modelo foi baixado e nenhum serviço pago foi acionado.
- A fonte da skill e a cópia em `.claude/skills/` passaram pelo validador. A raiz `.agents` é somente leitura neste ambiente. O README documenta o comando de instalação em `.agents/skills/`, conforme a alternativa prevista para a entrega.
- O verificador externo `python refs/verificar.py` para ao tentar abrir `refs/referencias/indice.json`, ausente no pacote fornecido. As pranchas e catálogos que ele verifica também não estão na pasta. Os testes da v1 usam os JSONs leves em `tests/fixtures/` e independem de `refs/`. As duas fixtures do Carlos foram conferidas byte a byte com seus originais.
- A distribuição contém código, documentação e fixtures leves. `refs/`, venv, caches e saídas geradas estão excluídos pelo gitignore. A execução não fez commit, push ou publicação.
