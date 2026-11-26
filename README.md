# Credit Chat Agent

![Conversational Credit AI Backend project banner](assets/project-banner.png)


A modular FastAPI backend for a credit-assistance conversational agent. The source includes API routes and controllers for chat, credit reports, data ingestion, evaluation, fine-tuning workflows, metadata, logs, and user management. It also includes service modules for agent execution, vectorization, QA generation, and evaluation.

## Features in the source

- FastAPI application with modular route/controller layers.
- Chat and WebSocket chat endpoints.
- Credit-report extraction and processing modules.
- Data-ingestion workflows.
- QA generation and evaluation services.
- Fine-tuning orchestration modules.
- Pinecone vectorization integration.
- MongoDB repository and persistence layers.
- Authentication middleware and helper utilities.
- Dockerfile and Docker Compose configuration.

## Architecture

```mermaid
flowchart TD
    A[Client] --> B[FastAPI application]
    B --> C[Authentication middleware]
    C --> D[API routes]
    D --> E[Controllers]
    E --> F[Agent and domain services]
    F --> G[Pinecone]
    F --> H[MongoDB]
    F --> I[LLM APIs]
    E --> J[Repositories]
    J --> H
    F --> K[Response]
```

## Project structure

```text
.
├── app/
│   ├── attribute_selector/
│   ├── controllers/
│   ├── db/
│   ├── dependencies/
│   ├── middleware/
│   ├── repositories/
│   ├── routes/
│   ├── schemas/
│   ├── services/
│   └── utils/
├── docs/                 # Workflow diagrams
├── Dockerfile
├── docker-compose.yml
├── main.py
├── requirements.txt
└── README.md
```

## Tech stack

- Python
- FastAPI and Uvicorn
- LangChain and LangGraph
- OpenAI API
- Pinecone
- MongoDB / PyMongo
- Pydantic
- Docker

## Setup

```bash
git clone https://github.com/<your-username>/credit-chat-agent.git
cd credit-chat-agent

python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create `.env.dev` from `.env.dev.example`, then configure the required API keys, database connection, vector index, and application settings. Keep `.env.dev` local and never commit it.

## Run locally

The FastAPI entry point is `main.py`. After configuring the environment:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Confirm the exported ASGI application name in `main.py` before running. If the source uses a different object name or startup configuration, adjust the command accordingly.

## API documentation

When the server is running, FastAPI commonly exposes interactive documentation at `/docs` and OpenAPI schema at `/openapi.json`, subject to the app configuration.

Inspect `app/routes/` for available endpoints and request schemas.

## Configuration

The example environment file documents settings for:
- Application name, version, port, timezone, upload path, and logging.
- OpenAI chat and audio models.
- Pinecone API key, index name, embedding model, and vector dimension.
- Database connection.
- Array API integration.
- Chat-history and usage limits.

## Security and responsible data use

Credit reports and customer conversations can contain sensitive financial and identity information. Use synthetic/demo data in public examples, protect stored data, and implement access controls before deployment. Do not commit API credentials, `.env` files, uploaded customer files, logs, or database dumps.

## Project status

This is a cleaned snapshot of the supplied codebase. Integrations require external credentials and configured services. Runtime behavior has not been independently validated in this packaging step.

## License

Add a license only after confirming you have permission to publish the source and diagrams.
