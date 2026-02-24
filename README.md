# 🚀 Motor de Processamento Assíncrono Distribuído

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)](https://www.rabbitmq.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%23326ce5.svg?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io/)

Um mecanismo de processamento assíncrono, distribuído e de alta performance, projetado para lidar com grandes volumes de carga em filas. Este sistema substitui soluções legadas de processamento em lote (batch) por uma arquitetura moderna de produtor-consumidor, alcançando reduções significativas no tempo de processamento.

---

## 🏗️ Arquitetura

O sistema segue o padrão produtor-consumidor distribuído, utilizando um broker de mensagens para garantir confiabilidade e escalabilidade horizontal.

```mermaid
graph TD;
    Client[Serviços Externos] -->|HTTP POST /jobs| API[FastAPI Gateway]
    API -->|Salva Estado do Job| DB[(PostgreSQL)]
    API -->|Publica Tarefa| Broker((RabbitMQ))
    Broker -->|Consome Tarefa| Worker1[Async Worker 1]
    Broker -->|Consome Tarefa| Worker2[Async Worker 2]
    Worker1 -->|Atualiza Status| DB
    Worker2 -->|Atualiza Status| DB
```

### Componentes Principais
- **Camada de API**: FastAPI gerencia a ingestão de jobs e rastreamento de status.
- **Broker de Mensagens**: RabbitMQ gerencia a distribuição e persistência das tarefas.
- **Workers Assíncronos**: Workers escaláveis construídos com `asyncio` e `aio-pika` para execução não bloqueante.
- **Persistência**: PostgreSQL armazena metadados, estados e resultados dos jobs.

---

## 🛠️ Stack Tecnológica

- **Backend**: Python 3.11+, FastAPI, Uvicorn
- **Mensageria**: RabbitMQ, aio-pika
- **Banco de Dados**: PostgreSQL, SQLAlchemy (Async), asyncpg
- **Gerenciamento de Dependências**: Poetry
- **Testes**: Pytest, Pytest-cov, Pytest-mock
- **Infraestrutura**: Docker, Docker Compose, Kubernetes

---

## 🚀 Como Começar

### Pré-requisitos
- [Python 3.11+](https://www.python.org/)
- [Poetry](https://python-poetry.org/)
- [Docker & Docker Compose](https://www.docker.com/) (Opcional para desenvolvimento local)

### Configuração Local com Poetry
1. **Clone o repositório**:
   ```bash
   git clone <url-do-repo>
   cd "Motor de Processamento Assíncrono"
   ```

2. **Instale as dependências**:
   ```bash
   poetry install
   ```

3. **Configure as variáveis de ambiente**:
   Crie um arquivo `.env` ou exporte as variáveis:
   ```env
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=postgres
   POSTGRES_SERVER=localhost
   RABBITMQ_HOST=localhost
   ```

4. **Inicie a API**:
   ```bash
   poetry run uvicorn api.main:app --reload
   ```

5. **Inicie o Worker**:
   ```bash
   PYTHONPATH=. poetry run python worker/main.py
   ```

### Executando com Docker Compose
A maneira mais fácil de subir todo o ambiente:
```bash
docker-compose up -d --build
```
Isso iniciará a API, os Workers (2 réplicas), PostgreSQL e RabbitMQ.

---

## 🛣️ Endpoints da API

### Jobs
- `POST /jobs/`: Submete um novo job de processamento.
  - Body: `{"payload": {"data": "input", "processing_time": 5}}`
- `GET /jobs/{job_id}`: Recupera o status e o resultado do job.
- `GET /health`: Check de integridade do sistema.

---

## 🧪 Testes

O projeto mantém alta qualidade de código com testes automatizados e relatórios de cobertura.

```bash
# Executar todos os testes
poetry run pytest

# Executar com relatório de cobertura (coverage)
poetry run pytest --cov=api --cov=core --cov=worker --cov-report=term-missing
```

---

## ☸️ Implantação em Kubernetes

Implante no cluster usando os manifestos fornecidos:
```bash
kubectl apply -f k8s/
```
Inclui:
- Deployments para API e Workers
- StatefulSets para PostgreSQL e RabbitMQ
- Horizontal Pod Autoscaler (HPA) para os workers

---

## 📊 Cobertura de Testes

| Componente | Linhas | Cobertura |
|------------|--------|-----------|
| API | 22 | 64% |
| Core | 55 | 84% |
| Worker | 72 | 50% |
| **Total** | **149** | **69%** |

---

### Feito com ❤️ e ☕ por Wellyson Balbino Feitosa