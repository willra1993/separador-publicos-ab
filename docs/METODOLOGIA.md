# Metodologia

## 1. Alocação A/B

O total de registros de B é calculado a partir do percentual informado e
arredondado para o inteiro mais próximo. O aplicativo sempre mantém pelo menos
um registro em cada grupo.

Quando há variáveis de comparabilidade, a base é dividida em estratos formados
pelas combinações exatas dessas variáveis. A quantidade total de B é distribuída
entre os estratos pelo método dos maiores restos. Isso preserva a proporção
global solicitada e aproxima, tanto quanto os números inteiros permitem, a
composição dos dois públicos.

A seleção dentro de cada estrato é aleatória e controlada pela semente. A mesma
base, configuração, ordem das linhas e semente produzem a mesma divisão.

## 2. Preparação das variáveis

- variáveis numéricas: valores ausentes são substituídos pela mediana e as
  colunas são padronizadas para média zero e desvio padrão unitário;
- variáveis categóricas: valores ausentes recebem uma categoria explícita e as
  categorias são transformadas em colunas indicadoras (one-hot encoding).

Essa preparação evita que uma variável com escala numericamente maior domine a
distância e evita impor ordem inexistente entre categorias.

## 3. Pareamento

Para cada registro de B, o algoritmo de vizinho mais próximo procura o registro
de A com menor distância euclidiana nas variáveis de similaridade preparadas.
Se houver comparabilidade, a busca ocorre somente dentro do mesmo estrato.

O pareamento é feito com reposição: um registro de A pode ser o melhor match de
mais de um registro de B. Essa escolha permite proporções diferentes de 50/50.

## 4. Diagnóstico

A aba `balanco_numerico` apresenta, para cada variável numérica de similaridade,
as médias de A e B e a diferença média padronizada (B menos A). Valores absolutos
mais próximos de zero sugerem maior equilíbrio, mas não substituem uma análise
estatística adequada ao experimento.

## Limitações

- estratos muito pequenos podem ficar sem um registro elegível de A;
- distância euclidiana pode não representar adequadamente todo problema de
  negócio;
- o aplicativo não estima poder estatístico, tamanho de amostra ou efeito do
  tratamento;
- alterações na ordem ou no conteúdo da base podem alterar a divisão, mesmo com
  a mesma semente.

