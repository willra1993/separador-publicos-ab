# Separador de Públicos A/B

Aplicativo desktop em Python para dividir uma base em públicos A e B de forma
reprodutível, estratificar a divisão por variáveis de comparabilidade e localizar,
para cada registro de B, o registro mais semelhante de A.

## O que o projeto faz

- importa arquivos `.xlsx`, `.csv` e `.txt`;
- permite escolher chaves/IDs, variáveis de similaridade e variáveis de
  comparabilidade obrigatória;
- respeita a proporção global informada para A e B;
- distribui B proporcionalmente entre os estratos de comparabilidade;
- normaliza variáveis numéricas e codifica variáveis categóricas sem atribuir
  uma ordem artificial às categorias;
- usa vizinho mais próximo para encontrar o match de A de cada registro de B;
- aceita uma semente aleatória para reproduzir exatamente a divisão;
- exporta um Excel com as abas `publicos_ab`, `resumo` e
  `balanco_numerico`.

> Este aplicativo prepara públicos. Ele não calcula tamanho de amostra,
> significância estatística ou o efeito causal do teste A/B.

## Instalação

Requer Python 3.10 ou superior.

```bash
git clone https://github.com/willra1993/separador-publicos-ab.git
cd separador-publicos-ab
python -m venv .venv
```

Ative o ambiente virtual:

```powershell
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

```bash
# Linux/macOS
source .venv/bin/activate
```

Instale o projeto:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

## Como executar

```bash
python -m separador_publicos_ab
```

Também é possível executar o lançador compatível com o arquivo original:

```bash
python teste_ab_com_GUI.py
```

Na interface:

1. selecione uma base;
2. informe as proporções A/B e uma semente;
3. escolha ao menos uma coluna de chave e uma de similaridade;
4. opcionalmente, escolha colunas de comparabilidade (por exemplo: praça ou
   faixa de cliente);
5. clique em **Separar Públicos e Exportar** e escolha o destino do Excel.

Há uma base fictícia em [`examples/exemplo_publico.csv`](examples/exemplo_publico.csv)
para experimentar a aplicação.

## Como interpretar a saída

- `Grupo_AB`: grupo atribuído ao registro;
- `Match_A_<chave>`: chave do registro de A mais próximo do registro de B;
- `Distancia_ao_Match`: distância euclidiana no espaço de variáveis preparado;
- `Status_Match`: informa se um match elegível foi encontrado;
- `Semente_AB`: semente usada na divisão.

Quando há variáveis de comparabilidade, um registro de B só pode receber um
match de A com valores idênticos nessas colunas. Estratos com apenas um lado da
divisão ficam claramente marcados como `Sem par elegível`.

Detalhes técnicos e limitações estão em
[`docs/METODOLOGIA.md`](docs/METODOLOGIA.md).

## Desenvolvimento

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
```

O código segue o layout `src/`: a regra de negócio fica isolada da interface,
permitindo testes automatizados sem abrir janelas.

## Privacidade

O processamento acontece localmente. A aplicação não envia a base carregada
para serviços externos.

## Licença

Distribuído sob a licença MIT. Consulte [`LICENSE`](LICENSE).

