---
name: animacao-2d-manhwa
description: Planejar e revisar animação quadro a quadro em estilo manhwa pintado com anim2d. Usar ao temporizar painéis, compor personagens sobre placas travadas, gerar intermediários ou corrigir fervura e contato entre desenhos.
---

## Do painel à exposição

1. Rode `plan_xsheet` e leia a duração de cada painel. Arte ausente vira pendência com ID. Antes de pedir desenhos, marque as poses que mudam a leitura, o instante de contato e o hold. Um painel de doze quadros pode conter vários desenhos ou sustentar um único desenho. Consulte [os princípios aplicados à luta](knowledge/12-principios-luta.md).
2. Fixe o eixo, o lado do olhar, a origem da câmera e a ordem das placas. Guarde cada personagem com alpha e cada efeito em trilha própria. Em [câmera e ambiente](knowledge/camera-e-ambiente.md), consulte a preparação das margens para pan e zoom.
3. Defina por plano o que pode mover, quais materiais conservar e a região protegida. Registre as âncoras na arte de cada vista e o intervalo de contato na X-sheet. Escolha tolerâncias coerentes com resolução e enquadramento em [limites de mudança](knowledge/limites-de-mudanca.md).
4. Para mudar o tempo de uma pose, ajuste as células. Para trajetórias no plano da imagem, use chaves de movimento. Quando a mão passa atrás do rosto, desenhe o breakdown que resolve a oclusão. Solicite novo desenho para uma vista nova. Compare-o com a ficha da mesma vista e com os dois vizinhos antes de usá-lo como referência.
5. Conte os desenhos inéditos no dry-run de `generate_inbetweens`. Prepare um pacote manual ou use o provedor escolhido pelo animador com teto finito. No prompt identifique ficha, quadro anterior, pose alvo e partes protegidas. Exponha só o candidato escolhido. Para um efeito de um quadro, consulte [smear e impacto](knowledge/smear-e-impacto.md).
6. Rode `render_preview` e `run_qc`. Abra o índice do quadro no relatório, o diff, o onion e a folha de contato. Uma faixa inteira acesa nas montanhas pede conferir placa, câmera e corte. Dois contornos na manga podem ser espaçamento previsto. Revise em velocidade normal e quadro a quadro.
7. Corrija só o defeito encontrado. Para uma mudança nos olhos, use base em PNG com resolução original, máscara em tons de cinza e um candidato na mesma tela. Aplique `apply_mask_fix` em arquivo novo. Divida a célula da ocorrência para associar a nova arte, preservando as outras exposições. Compare borda, leitura dos olhos e vizinhos. Repita o QC do trecho.
8. Encaminhe o trecho e suas pendências para aprovação humana. Registre plano, desenho, versão e parecer do animador. Distância zero entre duas âncoras pode coexistir com uma mão visualmente desconectada do braço.

## Erros de direção recorrentes

Uma rotação plana do rosto mantém visível a mesma orelha durante toda a virada. Desenhe a vista intermediária quando mudar o que se vê. Uma máscara ampla demais permite repintar cabelo ao ajustar a sobrancelha. Encolha a região e reveja os fios que cruzam o olho. Um zoom que começa no instante do contato pode esconder separação entre os punhos. Confira a tomada primeiro com câmera fixa e efeitos ocultos.
