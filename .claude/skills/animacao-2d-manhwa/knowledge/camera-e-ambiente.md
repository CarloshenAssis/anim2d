# Câmera e placas de cenário

Faça um mapa superior com A, B, a linha que os une e a posição da câmera. Num conjunto com A à esquerda olhando para a direita, mantenha a câmera no mesmo semiplano ao cortar para o close de B. Verifique em miniatura para que lado cada pupila aponta e quanto espaço existe à frente do olhar. Para cruzar o eixo dos 180°, planeje um movimento contínuo legível, um plano neutro ou um plano de reorientação. Marque a decisão de direção no corte.

## Construção do ambiente

Desenhe primeiro o horizonte e os pontos de contato com o chão. Separe céu, montanhas, chão e primeiro plano em placas com sobreposição suficiente. Pinte a parte da montanha que hoje está atrás do personagem se ela ficará visível durante o pan. Remova o personagem da placa antes de aplicar o recorte com alpha para evitar uma segunda silhueta.

| Trilha | Exemplo de parallax | Revisão |
|---|---:|---|
| Céu distante | 0,05 | Horizonte e luz permanecem contínuos |
| Montanha | 0,35 | A lateral continua pintada ao fim do pan |
| Chão e personagens | 1,0 | A sola acompanha o ponto de apoio |
| Galho próximo | 1,3 | A oclusão atravessa o quadro no momento planejado |

Um pan de 40 px com fator 0,35 revela 14 px adicionais na direção horizontal antes do zoom. Reserve ao menos essa margem no lado revelado e teste os extremos com tremor. Um zoom a partir da origem também desloca o assunto na tela. Compense com pan para manter o rosto no enquadramento. Se a câmera passa a enxergar uma face nova de um edifício, desenhe outra placa para a nova perspectiva.

## Conferência de continuidade

Trave cada asset de cenário na sua trilha. Faça uma passagem com câmera parada e efeitos desligados, depois uma passagem com o movimento definitivo. Em projeto, o QC pode recompor as placas com a câmera do quadro e medir a região visível. Em WebP achatado, forneça uma máscara do céu ou da montanha que os atores não atravessam. Se houver corte, revise cada plano separadamente. Um movimento planejado de câmera produz diferença global mesmo que a pintura da placa esteja intacta.
