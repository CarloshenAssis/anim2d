# Limites de mudança por tomada

Registre os valores escolhidos antes do lote. A tabela oferece pontos de partida para revisão em 1080p com câmera fixa. Calibre com um par de quadros aceito e uma falha conhecida do mesmo plano. Um close ocupa mais pixels do que uma figura em plano geral para o mesmo gesto.

| Tipo de cena | Área total alterada | Deslocamento de referência por quadro | Região protegida | Verificação artística |
|---|---:|---:|---|---|
| Hold pintado sem FX | 0% | 0 px | Placa e personagem inteiros | Mesmo desenho e mesmo tempo de exposição |
| Olhar em close | até 2% | até 4 px na pupila | Exterior da máscara dos olhos idêntico | Franja, tamanho da íris e direção do olhar |
| Respiração em plano médio | até 5% | até 4 px na gola | Chão e placa visível idênticos | A raiz do cabelo acompanha a cabeça |
| Gesto em arco | até 25% | até 32 px no marco escolhido | Placa visível idêntica | Espaçamento cresce ou diminui de forma planejada |
| Giro com contato | calibrar por vista | contato até 3 px equivalentes | Placa e apoio travados | Seguir cada braço através da oclusão |
| Smear ou corte | rever individualmente | usar o arco e os extremos | Máscara de proteção do plano | Ler a chegada sem o efeito |

Uma diferença de um nível de cor dentro de uma máscara de cenário explícita já indica alteração do pixel. Com WebP/JPEG sem máscara, a compressão pode introduzir pequenas diferenças. O QC usa as faixas laterais como amostra e tolera diferenças de até 12 níveis por canal nessa estimativa. Leia a área total, a área de cenário e o mapa de diff em conjunto.

Use PNG RGBA isolado para comparar silhueta. Dois quadros totalmente opacos ocultam o contorno do personagem no alpha. O histograma global pode permanecer igual quando duas cores trocam de lugar. Confira a gola e a faixa por material em recortes equivalentes. Para contato, converta a medida de cena em px equivalentes multiplicando por 1080/altura. Exemplo: 2 px em 720p correspondem a 3 px equivalentes. Uma medida geométrica dentro da tolerância ainda requer revisão visual do apoio.

Se só o queixo falhar, recorte uma máscara interna e recomponha em nova versão. Compare o exterior pixel a pixel, veja a transição em zoom e volte a 1× para conferir a expressão. Ajuste uma tolerância quando houver uma razão de direção documentada para aquele trecho.
