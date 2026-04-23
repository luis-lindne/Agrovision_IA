# AgroVision AI

Painel de monitoramento com visao computacional em tempo real usando YOLO, FastAPI e um agente local integrado ao Ollama.

## O que o projeto faz

- Captura video da camera local ou de outra fonte configurada
- Executa deteccao de objetos com YOLO
- Salva eventos e evidencias em SQLite
- Exibe um dashboard web com feed ao vivo e historico recente
- Permite consultar um agente local que analisa os eventos recentes via Ollama

## Requisitos

- Python 3.11
- Ambiente virtual Python
- Ollama instalado localmente

## Instalacao

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Modelo do Ollama

Inicie o servico do Ollama em um terminal separado:

```bash
ollama serve
```

Baixe um modelo recomendado para maquinas mais leves:

```bash
ollama pull llama3.2:1b
```

## Como rodar

Na raiz do projeto:

```bash
source .venv/bin/activate
uvicorn app:app --reload
```

Abra no navegador:

```text
http://127.0.0.1:8000
```

## Configuracao opcional

Voce pode definir variaveis de ambiente antes de iniciar a aplicacao:

```bash
export CAMERA_SOURCE=0
export OLLAMA_URL=http://127.0.0.1:11434/api/chat
export OLLAMA_MODEL=llama3.2:1b
uvicorn app:app --reload
```

Notas:

- `CAMERA_SOURCE=0` usa a webcam padrao
- `CAMERA_SOURCE` tambem pode receber uma URL RTSP/HTTP ou caminho de arquivo de video

## Endpoints principais

- `/` dashboard principal
- `/health` status geral da aplicacao
- `/events` lista de eventos recentes
- `/frame` ultimo frame disponivel
- `/video_feed` stream MJPEG da camera
- `/api/chat` consulta simples ao agente
- `/api/chat/stream` resposta em stream do agente
- `/api/ollama/status` status do Ollama

## Estrutura resumida

```text
app.py
services/
  config.py
  event_repository.py
  monitoring_agent.py
  ollama_service.py
  schemas.py
templates/
static/
dataset_agro/
```

## Publicacao no GitHub

O repositório pode ser publicado normalmente no GitHub. Para outra pessoa executar o projeto, ela precisara:

- instalar as dependencias Python
- iniciar o `ollama serve`
- baixar o modelo configurado
- ter uma fonte de camera disponivel

Arquivos locais e gerados em execucao, como `.venv`, `events.db` e `static/captures/`, estao ignorados no `.gitignore`.
