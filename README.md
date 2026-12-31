# Data Pilot — painel de vendas com chat em linguagem natural

O Data Pilot é uma aplicação de análise de vendas desenvolvida em Python. Ela apresenta indicadores em um painel interativo e permite consultar os dados por meio de perguntas em português. O Streamlit exibe a aplicação, o pandas calcula as métricas e o modelo conectado pelo OpenRouter escolhe qual função Python deve ser executada e explica o resultado.

## O que a aplicação faz

- Exibe receita total, pedidos concluídos, ticket médio, clientes únicos e taxa de cancelamento.
- Permite filtrar os indicadores por categoria.
- Mostra a evolução mensal da receita em um gráfico Plotly.
- Apresenta as cinco cidades com maior receita.
- Oferece um chat que seleciona e executa funções Python por meio de chamadas de ferramentas (*tool calling*) do OpenRouter.

**Regra principal:** 

O Python calcula os indicadores. A IA escolhe a ferramenta e explica o retorno, sem criar números por conta própria.

## Dados utilizados

O arquivo `data/sales.csv` contém os 30 registros de vendas fornecidos para este projeto, com as colunas `pedido_id`, `data`, `produto`, `categoria`, `cliente_id`, `cidade`, `canal`, `quantidade`, `preco_unitario` e `status`.

Os dados são um conjunto fornecido para a atividade e não representam necessariamente o histórico completo de uma loja real.

### Tratamento dos dados

A preparação, implementada em `src/data.py`, realiza as seguintes etapas:

1. Lê `data/sales.csv` com pandas.
2. Remove linhas integralmente duplicadas.
3. Converte a coluna `data` para data e hora.
4. Padroniza variações de espaços, letras maiúsculas/minúsculas e acentos dos status, convertendo os valores reconhecidos para `concluido` ou `cancelado`.
5. Remove espaços excedentes de campos textuais, como produto, categoria, cidade, canal e identificadores.
6. Converte quantidade e preço unitário para números.
7. Cria `receita` multiplicando `quantidade` por `preco_unitario`.
8. Salva `data/sales_clean.csv` com `;` como separador e `,` como separador decimal e lê o arquivo tratado nesse mesmo formato.

**Tratamento da data inválida:** 

Um dos registros, `PED-0017`, apresenta `data-invalida` e está marcado como cancelado. Esse registro é mantido para não excluir um cancelamento dos indicadores gerais. Como não há uma data confiável, ele não aparece no gráfico mensal. O painel apresenta um aviso sobre esse registro.

### Resumo dos dados fornecidos

Após o tratamento, foram identificados:

| Indicador | Resultado |
|---|---:|
| Registros recebidos | 30 |
| Pedidos concluídos | 27 |
| Pedidos cancelados | 3 |
| Registros com data inválida | 1 |
| Clientes únicos em pedidos concluídos | 24 |
| Receita dos pedidos concluídos | R$ 64.515,93 |
| Ticket médio por pedido concluído | R$ 2.389,48 |
| Taxa de cancelamento | 10,00% |

A receita, a quantidade de pedidos concluídos, o ticket médio e os clientes únicos consideram somente pedidos concluídos. A taxa de cancelamento é calculada como pedidos cancelados divididos pelo total de pedidos distintos. O pedido cancelado com data inválida permanece no cálculo da taxa de cancelamento.

### Receita mensal calculada

| Mês | Receita |
|---|---:|
| Janeiro/2025 | R$ 146,90 |
| Fevereiro/2025 | R$ 5.777,62 |
| Março/2025 | R$ 712,23 |
| Maio/2025 | R$ 5.511,83 |
| Junho/2025 | R$ 1.786,82 |
| Julho/2025 | R$ 3.879,40 |
| Agosto/2025 | R$ 16.274,52 |
| Outubro/2025 | R$ 17.572,74 |
| Novembro/2025 | R$ 10.247,43 |
| Dezembro/2025 | R$ 2.606,44 |

Meses sem pedidos concluídos não aparecem na tabela. O registro com data inválida também não pode ser associado a um mês.

## Ferramentas disponíveis no chat

O modelo recebe as descrições das funções, escolhe qual delas utilizar e o código executa o cálculo em Python. O resultado é enviado ao modelo para elaboração da resposta.

| Ferramenta | Para que serve | Parâmetros |
|---|---|---|
| `consultar_resumo_vendas` | Receita total, pedidos concluídos, ticket médio, clientes únicos e taxa de cancelamento | `categoria` |
| `consultar_receita_mensal` | Receita por mês e evolução mensal | `categoria` |
| `consultar_top_cidades` | Ranking das cidades por receita | `limite`, `categoria` |

## Melhoria incluída

Além dos indicadores principais e do chat, o painel apresenta um gráfico das **cinco cidades com maior receita**. A mesma análise pode ser solicitada ao chat por meio da ferramenta `consultar_top_cidades`.

## Como instalar e executar

Recomenda-se Python 3.10 ou superior.

### 1. Baixar o projeto

Baixe o ZIP do projeto e extraia a pasta `data_pilot_project` no computador. Também é possível clonar o repositório depois de publicá-lo:

```bash
git clone https://github.com/BrunoTNR/data-pilot.git
cd data-pilot
```

### 2. Criar e ativar um ambiente virtual (recomendado)

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Preparar os dados

O arquivo `data/sales.csv` já acompanha o projeto. Para gerar o arquivo tratado:

```bash
python scripts/prepare_data.py
```

O comando cria `data/sales_clean.csv`, usando `;` como separador e `,` como separador decimal. O arquivo tratado é gerado localmente e está listado no `.gitignore`.

### 5. Configurar o OpenRouter

1. Crie uma conta e gere uma chave em [OpenRouter](https://openrouter.ai/).
2. Copie `.env.example` para um novo arquivo chamado `.env`.
3. Abra `.env` e substitua `cole_sua_chave_aqui` pela sua chave.
4. Mantenha `OPENROUTER_MODEL=openrouter/free` ou escolha um modelo que ofereça suporte a chamadas de ferramentas.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

**Nunca publique o arquivo `.env` ou sua chave de API.** O `.gitignore` já está configurado para ignorá-lo. Apenas `.env.example`, sem segredo, deve ser enviado ao GitHub.

### 6. Iniciar a aplicação

Execute a partir da pasta principal do projeto:

```bash
streamlit run app.py
```

A aplicação será aberta no navegador com os menus **Painel de vendas** e **Converse com os dados**.

## Exemplos de perguntas para o chat

- Qual foi a receita total e quantos pedidos foram concluídos?
- Qual foi a receita mensal da categoria Eletrônicos?
- Quais foram as cinco cidades com maior receita?
- Qual é a taxa de cancelamento da categoria Acessórios?

## Observações

- A taxa de cancelamento usa pedidos distintos como denominador.
- A receita é calculada por item (`quantidade × preço_unitário`) e somada somente para pedidos concluídos.
- O conjunto tem 30 registros, então os indicadores servem para demonstrar o funcionamento da aplicação e não devem ser interpretados como uma análise estatística de uma operação comercial ampla.
- A chamada real ao OpenRouter exige uma chave válida e depende de limites e disponibilidade do modelo escolhido. Se o modelo gratuito estiver indisponível ou não aceitar *tool calling*, selecione outro modelo compatível no OpenRouter.

## Capturas de tela

Depois de executar a aplicação, adicione aqui imagens do painel e de uma conversa respondida pelo chat.
