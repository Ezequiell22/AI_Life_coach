# AI Life Coach — Assistente de Evolução Pessoal

Uma API leve em FastAPI que ajuda pessoas a evoluírem em metas de saúde, carreira, finanças e estudos. Ela:
- Cria metas e transforma em planos estruturados
- Quebra metas em micro‑tarefas diárias
- Gera planos personalizados
- Acompanha progresso
- Oferece motivação diária e ajustes conforme a jornada

## Tecnologias
- FastAPI + Pydantic
- Providers LLM: `mock` (offline) e `ollama` (modelos open‑source: LLaMA 3, Mistral, Phi‑3, Gemma 2)
- Docker para empacotamento

## Arquitetura
- `app/main.py`: servidor e endpoints
- `app/schemas.py`: modelos de entrada/saída (Pydantic)
- `app/llm.py`: camada de IA com seleção de provedor (`mock`, `ollama`) e fallback
- Armazenamento em memória para planos e histórico diário (adequado para dev)

## Requisitos
- Python 3.11+
- `pip` para instalar dependências
- Opcional: Docker e Ollama

## Instalação
```bash
pip install -r requirements.txt
```

## Executar (local)
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Acesse `http://localhost:8000/` para status do serviço. A documentação interativa estará em `http://localhost:8000/docs`.

## Docker
```bash
docker build -t ai-life-coach .
docker run -p 8000:8000 ai-life-coach
```

## Configuração de LLM
- Padrão: `mock` (não requer internet nem modelos)
- Ollama (opcional):
  1. Instale e rode: `ollama serve`
  2. Baixe um modelo: `ollama pull llama3`
  3. Execute com variáveis de ambiente:
     ```bash
     LLM_PROVIDER=ollama LLM_MODEL=llama3 uvicorn app.main:app --host 0.0.0.0 --port 8000
     ```
  - `LLM_MODEL` pode ser `llama3`, `mistral`, `phi3`, `gemma2` (ou outro disponível no Ollama)
  - Se houver erro ou resposta não‑JSON, o sistema faz fallback para `mock`

## Endpoints
### 1) Criar meta → plano
`POST /goals`
Request:
```json
{
  "title": "Correr 5km",
  "category": "saude",
  "description": "Sair do sedentarismo em 8 semanas"
}
```
Response (exemplo):
```json
{
  "goal_id": "<uuid>",
  "plan": {
    "goal_id": "<uuid>",
    "title": "Correr 5km",
    "category": "saude",
    "created_at": "2025-01-01T00:00:00Z",
    "milestones": [ { "name": "Definir metas mensuráveis" } ],
    "daily_tasks": [ { "task": "Planejamento do dia" } ],
    "metrics": ["consistencia", "aprendizado", "resultado"]
  }
}
```

### 2) Obter plano
`GET /plan/{goal_id}`
```bash
curl http://localhost:8000/plan/<goal_id>
```

### 3) Check‑in diário
`POST /daily-check`
Request:
```json
{
  "goal_id": "<uuid>",
  "energy": 2,
  "progress_notes": "Cansado hoje",
  "blockers": ["chuva", "dor no joelho"]
}
```
Response (exemplo):
```json
{
  "motivation": "Tudo bem desacelerar hoje. Foque no essencial.",
  "adjustments": [
    { "action": "reduzir_carga", "detail": "Reduzir tempo das tarefas para 15 min" },
    { "action": "foco_unico", "detail": "Selecionar 1 tarefa essencial" }
  ],
  "overload_alert": true,
  "suggested_focus": ["tarefa_essencial", "reflexao_rapida"]
}
```

### 4) Reflexão
`POST /reflection`
Request:
```json
{ "text": "Me sinto grato mas ainda ansioso sobre o futuro" }
```
Response (exemplo):
```json
{
  "emotions": [
    { "label": "positividade", "score": 0.8 },
    { "label": "tensao", "score": 0.8 }
  ],
  "summary": "Reflexão processada",
  "recommendation": "Escolha uma ação pequena e concreta para amanhã"
}
```

## Notas de desenvolvimento
- O armazenamento é em memória para facilitar o protótipo. Em produção, use um banco (SQLite/Postgres) e persistência transacional.
- As respostas do LLM via Ollama são parseadas como JSON; prompts incluem instruções para resposta estrita em JSON.
- Estrutura de dados em `app/schemas.py` pode ser estendida com campos de métricas e calendário.

## Estrutura do projeto
```
.
├── app
│   ├── llm.py
│   ├── main.py
│   └── schemas.py
├── Dockerfile
├── README.md
└── requirements.txt
```

## Licença
Este projeto é disponibilizado para fins educacionais e de prototipagem.