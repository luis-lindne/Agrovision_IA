# AgroVision AI

Painel de monitoramento com visão computacional em tempo real usando YOLO, FastAPI e um agente local integrado ao Ollama.

## O que o projeto faz

- ✓ Captura vídeo da câmera local ou de outra fonte configurada
- ✓ Executa detecção de objetos com YOLO v8
- ✓ Salva eventos e evidências em SQLite
- ✓ Exibe um dashboard web com feed ao vivo e histórico recente
- ✓ Permite consultar um agente IA que analisa eventos via Ollama
- ✓ Coleta contexto climático público (Open-Meteo) para enriquecer análises

## Requisitos

- Python 3.11+
- Ollama instalado localmente (https://ollama.ai)

## ⚡ Quick Start

**Terminal 1 - Ollama (deixar rodando):**
```bash
ollama serve
# Em outro terminal:
ollama pull llama3.2:1b
```

**Terminal 2 - AgroVision:**
```bash
cd agrovision_ia
source .venv/bin/activate  # ou .venv\Scripts\Activate (Windows)
pip install -r requirements.txt
python app.py
```

**Abra no navegador:**
```
http://localhost:8000
```

**Testar saúde do sistema:**
```bash
curl http://localhost:8000/health | python -m json.tool
```



## ⚙️ Configuração (Opcional)

Defina variáveis de ambiente antes de iniciar:

```bash
export CAMERA_SOURCE=0                          # 0=webcam, "rtsp://..." para stream
export OLLAMA_MODEL=llama3.2:1b                # Modelo a usar
export WEATHER_LOCATION_NAME="Sao Paulo, BR"   # Localização do clima
export WEATHER_LATITUDE=-23.55
export WEATHER_LONGITUDE=-46.63
export WEATHER_CACHE_TTL_SECONDS=900            # Cache de clima: 15 minutos
```

Depois execute:
```bash
python app.py
```

## 📡 Endpoints Principais

| Endpoint | Descrição |
|----------|-----------|
| `GET /` | Dashboard principal |
| `GET /health` | Status geral do sistema |
| `GET /events` | Listagem de eventos recentes |
| `GET /api/external/weather` | Dados climáticos |
| `POST /api/chat` | Chat com agente IA |
| `GET /video_feed` | Stream MJPEG da câmera |



## 📁 Arquitetura do Projeto

```
agrovision_ia/
├── app.py                          # API FastAPI principal
├── requirements.txt                # Dependências
├── yolov8n.pt                      # Modelo YOLO
├── services/
│   ├── config.py                   # Configurações ENV
│   ├── event_repository.py         # Camada de BD (SQLite)
│   ├── ollama_service.py           # Integração com Ollama
│   ├── monitoring_agent.py         # Prompt e lógica do agente IA
│   ├── scraping_service.py         # Coleta de dados climáticos
│   └── schemas.py                  # Validação Pydantic
├── templates/
│   └── index.html                  # Dashboard
└── static/
    ├── dashboard.js
    └── dashboard.css
```

## 🌍 Camada de Web Scraping

O projeto possui um serviço integrado em `services/scraping_service.py` que:

- ✓ Coleta dados públicos de clima via **Open-Meteo**
- ✓ Implementa **cache em memória com TTL** (15 min padrão) para evitar excesso de requisições
- ✓ Trata erros com **fallback** para último dado em cache
- ✓ Retorna resposta **estruturada em JSON** com previsão de 3 dias
- ✓ Se houver detecção + tempestade prevista → agente IA alerta sobre visibilidade reduzida

**Justificativa**: Em contexto agrícola, detecção de pessoas/veículos à noite ou em neblina muda o nível de risco. O contexto climático enriquece a análise operacional.

## 🔒 Segurança

- ✓ **Sem credenciais no código**: Todas as configs via ENV variables
- ✓ **SQL Injection mitigado**: Parameterized queries em `event_repository.py`
- ✓ **Validação de entrada**: Schemas Pydantic com limites de tamanho
- ✓ **Rate limiting**: Cache automático de requisições externas
- ✓ **Tratamento seguro de erros**: HTTP status codes semânticos, sem expor stack traces

## 🤖 Tecnologias

- **FastAPI** — Framework web moderno
- **YOLO v8** — Detecção de objetos em tempo real
- **Ollama** — Agente IA local (LLM)
- **OpenCV** — Processamento de vídeo
- **SQLite** — Persistência de eventos
- **Open-Meteo API** — Dados climáticos públicos

## 📦 Publicação no GitHub

O repositório pode ser publicado normalmente no GitHub. Para outra pessoa executar o projeto, ela precisará:

1. Instalar as dependências Python (`pip install -r requirements.txt`)
2. Iniciar o `ollama serve` em terminal separado
3. Baixar o modelo configurado (`ollama pull llama3.2:1b`)
4. Ter uma fonte de câmera disponível

**Arquivos ignorados**: `.venv/`, `events.db`, `static/captures/` (gerados em execução)
