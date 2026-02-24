# 🚀 Motor de Processamento Assíncrono Distribuído

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)](https://www.rabbitmq.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%23326ce5.svg?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io/)

Um mecanismo de processamento assíncrono, distribuído e de alta performance, projetado para lidar com grandes volumes de carga em filas. Este sistema substitui soluções legadas de processamento em lote (batch) por uma arquitetura moderna de produtor-consumidor, alcançando reduções significativas no tempo de processamento.

---

## 🔄 Fluxo Ponta a Ponta (End-to-End Flow)

O ciclo de vida completo de uma requisição ocorre da seguinte forma:

1. **Ingestão (API Layer)**: O cliente envia um payload de dados via HTTP POST para a API FastAPI.
2. **Registro (PostgreSQL)**: A API cria imediatamente um registro do *Job* no banco de dados com o status `PENDING` (Pendente) e recebe um ID único gerado.
3. **Enfileiramento (RabbitMQ)**: O ID do Job e seu respectivo payload são publicados em uma fila persistente no RabbitMQ. A API retorna o ID do Job para o cliente.
4. **Consumo (Worker Layer)**: Um worker assíncrono escuta a fila de mensagens e retira a tarefa (consumo concorrente escalável).
5. **Processamento Assíncrono**:
   - O worker verifica no banco de dados se a tarefa realmente está `PENDING` (garantia de **idempotência**).
   - O status da tarefa no banco de dados muda para `PROCESSING`.
   - A carga de trabalho principal é executada (simulado por uma rotina não bloqueante `asyncio`).
6. **Conclusão (PostgreSQL)**:
   - Em caso de **Sucesso**, os resultados da transformação de dados são salvos no banco, e o status vaza para `COMPLETED`.
   - Em caso de **Falha**, o erro é capturado, o status vai para `FAILED`, e opcionalmente a mensagem pode ser colocada numa *Dead Letter Queue* ou tentar novamente (Retry).

---

## 🏗️ Arquitetura e Diagramas

O sistema segue o padrão produtor-consumidor distribuído:

### Diagrama de Arquitetura de Alto Nível
```mermaid
graph TD;
    Client[Serviços Externos] -->|HTTP POST /jobs/| API[FastAPI Gateway]
    Client -->|HTTP GET /jobs/ID| API
    
    API -->|Salva/Consulta Estado| DB[(PostgreSQL)]
    API -->|Publica Tarefa| Broker((RabbitMQ))
    
    Broker -->|Consome Tarefa| Worker1[Async Worker 1]
    Broker -->|Consome Tarefa| Worker2[Async Worker n...]
    
    Worker1 -->|Atualiza Status| DB
    Worker2 -->|Atualiza Status| DB
    
    subgraph Orquestração Docker / Kubernetes
    API
    DB
    Broker
    Worker1
    Worker2
    end
```

### Diagrama de Sequência (Fluxo Padrão)
```mermaid
sequenceDiagram
    participant Cliente
    participant API
    participant PostgreSQL
    participant RabbitMQ
    participant Worker

    Cliente->>API: POST /jobs/ (payload)
    API->>PostgreSQL: INSERT Job (Status PENDING)
    PostgreSQL-->>API: Job ID Retornado
    API->>RabbitMQ: Push message (Job ID, payload)
    RabbitMQ-->>API: Ack (Confirmação persistência)
    API-->>Cliente: 201 Created (retorna Job ID)
    
    RabbitMQ->>Worker: Envia mensagem ao Worker livre
    Worker->>PostgreSQL: SELECT Job (Verifica Idempotência)
    Worker->>PostgreSQL: UPDATE Job (Status PROCESSING)
    Worker->>Worker: Executa Trabalho Assíncrono
    Worker->>PostgreSQL: UPDATE Job (Status COMPLETED + Resultados)
```

---

## ⚙️ Descrição do Fluxo Assíncrono Interno

- **Publicação (RabbitMQ)**: A API atua como o Produtor. As mensagens utilizam a propriedade `delivery_mode=PERSISTENT`, garantindo que, caso o broker reinicie, as requisições não se percam.
- **Consumo (aio-pika & prefetch)**: O Worker aplica uma regra de "Qualidade de Serviço" (QoS) `prefetch_count=10`. Isso impede que o RabbitMQ sobrecarregue um único worker, permitindo que a infraestrutura balanceie carga horizontalmente para as outras réplicas de worker.
- **Safeguardas e Idempotência**: O worker sempre consulta o banco de dados antes de executar uma ação (verificando se o status é `PENDING`). Se receber a mensagem duplicada ou tentar processar algo já resolvido, ele ignora.
- **Tolerância a Falhas (Retries)**: Se ocorre uma pane temporária e o Worker lança uma Exception sem fazer o "Ack", a lógica da biblioteca aio-pika permite o tratamento de `Nack` (negative acknowledgment), o que instrui o RabbitMQ a recolocar a mensagem na fila para reprocessamento.
- **Escalabilidade (Kubernetes HPA)**: As réplicas do Worker crescem baseadas na utilização de CPU, o que garante total escalonamento sob demanda severa de jobs na fila.

---

## 📁 Estrutura do Projeto

A lógica de código usa modularidade e "Clean Architecture":

```bash
Motor de Processamento Assíncrono/
├── api/             # Camada de Ingestão de Requisições
│   ├── main.py      # Entrypoint principal do FastAPI
│   └── routers/     # Agrupamento rotas de api (jobs.py)
├── core/            # Configurações Essenciais, Modelos e Conexões
│   ├── config.py    # Variáveis de ambiente validadas pelo pydantic-settings
│   ├── db.py        # Configuração transacional async do SQLAlchemy
│   ├── models.py    # Definição de schemas do DB
│   └── rabbitmq.py  # Abstração de publicação via aio-pika
├── worker/          # Camada de Consumo em Background
│   ├── main.py      # Entrypoint do Daemon assíncrono do RabbitMQ
│   └── tasks.py     # Lógica de negócio pesada ou demorada
├── tests/           # Fixtures e Automação de Testes
├── k8s/             # Kubernetes Resource Definitions (StatefulSets, Deployments)
├── docker-compose.yml 
├── pyproject.toml   # Gerenciador de Dependências (Poetry)
└── Dockerfile.*     # Imagens minimalistas do docker
```

---

## 🛣️ Documentação da API e Exemplos de Uso

Abaixo os detalhes de operações de ponta a ponta disponíveis.

### 1. Submeter um Novo Job
**Endpoint**: `POST /jobs/`

Inicia o ciclo de vida e cria um novo processamento em Background.

**Regras e Validações**:
- `payload` (obrigatório, dict): Um objeto JSON contendo os dados do seu job. Campos internos do payload são genéricos e dependem da lógica do `worker/tasks.py`.
- **Status Codes**: 
  - `201 Created`: Requisição validada, persistida e enviada pro Broker.
  - `422 Unprocessable Entity`: Formato JSON inválido ou esquema rejeitado.
  - `500 Internal Server Error`: Falha de conexão com a fila do RabbitMQ.

**Exemplo de Requisição (curl)**:
```bash
curl -X POST "http://localhost:8000/jobs/" \
     -H "Content-Type: application/json" \
     -d '{
           "payload": {
               "data": "hello world",
               "processing_time": 5
           }
         }'
```

**Exemplo de Resposta (201 Created)**:
```json
{
  "id": "e45dc1b3-4f9e-4c7b-b3f4-0b81e8093d9a",
  "status": "PENDING",
  "payload": {
    "data": "hello world",
    "processing_time": 5
  },
  "error_message": null,
  "result": null
}
```

### 2. Verificar o Status de um Job
**Endpoint**: `GET /jobs/{job_id}`

Permite checar o estado de um trabalho na infraestrutura via Polling ou recuperação posterior de resultados computados.

**Exemplo de Requisição (curl)**:
```bash
curl -X GET "http://localhost:8000/jobs/e45dc1b3-4f9e-4c7b-b3f4-0b81e8093d9a"
```

**Exemplo de Resposta quando Concluído (200 OK)**:
```json
{
  "id": "e45dc1b3-4f9e-4c7b-b3f4-0b81e8093d9a",
  "status": "COMPLETED",
  "payload": {
    "data": "hello world",
    "processing_time": 5
  },
  "error_message": null,
  "result": {
    "processed": true,
    "original_data": "hello world",
    "transformed_data": "dlrow olleh",
    "time_taken_seconds": 5
  }
}
```

- **Status Codes**: 
  - `200 OK`: Encontrou a tarefa, mostrando o estágio corrente.
  - `404 Not Found`: ID do Job inexistente no sistema.

---

## 🚀 Como Começar (Setup Local)

### Pré-requisitos
- [Python 3.11+](https://www.python.org/)
- [Poetry](https://python-poetry.org/)
- [Docker & Docker Compose](https://www.docker.com/)

### Executando com Docker Compose (Forma mais fácil)
Para provisionar a stack completa simulando um ambiente produtivo:
1. Clone o repositório.
2. Na raiz onde o `docker-compose.yml` reside, execute:
```bash
docker-compose up -d --build
```
Isso fará setup de `postgres` (5432), `rabbitmq` (5672), `api` (8000) e iniciará os `worker` de acordo com a replicação estabelecida.  
Você poderá acessar a documentação online interativa no endpoint: `http://localhost:8000/docs`.

### Executando via Bash (Para Desenvolvimento)
1. Instalar bibliotecas locais com `poetry install`.
2. Preparar sub-recursos (RabbitMQ / BD) garantindo instâncias ativas. Exemplo de inicialização individual: `docker-compose up -d postgres rabbitmq`.
3. Em um terminal iniciar a web proxy FastAPI:
   ```bash
   poetry run uvicorn api.main:app --reload
   ```
4. Abrir outro prompt / process e iniciar o Worker Daemon:
   ```bash
   PYTHONPATH=. poetry run python worker/main.py
   ```

---

## ☸️ Implantação em Kubernetes

Pode ser implantado em instâncias como EKS, GKE ou On-Prem via manifestos inclusos.

1. Conecte-se ao contexto do Kubernetes via terminal (`kubectl config`).
2. Implemente na fila do Cluster a arquitetura (statefulsets, deployments, services):
   ```bash
   kubectl apply -f k8s/
   ```

---

## 🛠️ Stack Tecnológica Completa

- **Backend / API**: Python 3.11+, FastAPI, Uvicorn (ASGI)
- **Mensageria Distrib**: RabbitMQ, aio-pika
- **Camada de Dados**: PostgreSQL, SQLAlchemy, asyncpg
- **Testes de Integração**: Pytest, Pytest-cov, Pytest-mock, Httpx Async Client
- **Gerenciador de Dependência**: Poetry
- **Operação Infra**: Docker, Docker Compose, manifests Kubernetes
---

### Feito com ❤️ e ☕ por Wellyson Balbino Feitosa