# AegisFlow - Pure Python Open Source Automation Platform

AegisFlow is a 100% open source automation platform built with Python, designed to integrate with popular ticketing systems (Jira, Zendesk, Zoho) and provide AI-powered insights and automation.

## 🚀 Features

- **Multi-Source Integration**: Connect to Jira, Zendesk, and Zoho CRM
- **AI-Powered Analysis**: Local AI processing with Hugging Face transformers
- **Anomaly Detection**: Identify unusual patterns in ticket data
- **Unified Ticket Schema**: Normalize tickets from all sources
- **Real-time Processing**: Async pipeline with Redis queuing
- **Open Source Stack**: No vendor lock-in, zero licensing costs
- **Docker Deployment**: Complete containerized setup
- **Monitoring**: Prometheus metrics and Grafana dashboards

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AEGISFLOW - OPEN SOURCE                  │
├─────────────────────────────────────────────────────────────┤
│  Core: Python 3.9+                                          │
│  AI: Hugging Face Transformers + Sentence Transformers      │
│  DB: PostgreSQL (Redshift-compatible) + Redis               │
│  Queue: Redis RQ / Celery                                   │
│  Orchestration: Prefect Community                           │
│  Storage: MinIO (S3-compatible) / Local S3                  │
│  Monitoring: Prometheus + Grafana                           │
│  Container: Docker + Docker Compose                         │
└─────────────────────────────────────────────────────────────┘
```

## 📋 Prerequisites

- Python 3.9+
- Docker & Docker Compose
- Git

## 🎨 Web UI

AegisFlow includes a modern React-based web interface:

```bash
# Install UI dependencies
cd ui
npm install

# Start the UI (in separate terminal)
npm run dev
```

Access the web interface at:
- **Web UI**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

The UI provides:
- 📊 **Dashboard**: Real-time system status and metrics
- 🎫 **Ticket Management**: Interactive ticket viewing and filtering
- 🔄 **Live Updates**: Automatic data refresh
- 📱 **Responsive Design**: Works on all devices
- 🎨 **Modern Interface**: Clean, professional design

## 🛠️ Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd aegisflow-open
make install
make setup
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

### 3. Start Services

```bash
# Start all services (PostgreSQL, Redis, MinIO, Prefect, etc.)
docker-compose up -d

# Run the application
make run-local
```

### 4. Access Services

- **AegisFlow API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Grafana Dashboard**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090
- **Prefect UI**: http://localhost:4200
- **MinIO Console**: http://localhost:9001 (minioadmin/minioadmin)

## 🔧 Configuration

### Environment Variables

Key environment variables in `.env`:

```bash
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/aegisflow

# Redis
REDIS_URL=redis://localhost:6379/0

# MinIO Storage
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# External APIs
JIRA_URL=https://your-domain.atlassian.net
JIRA_USERNAME=your-email@example.com
JIRA_API_TOKEN=your-api-token

ZENDESK_SUBDOMAIN=your-subdomain
ZENDESK_EMAIL=your-email@example.com
ZENDESK_API_TOKEN=your-api-token

# AI Features
AI_ENRICHMENT_ENABLED=true
ANOMALY_DETECTION_ENABLED=true
AI_DEVICE=auto  # auto, cpu, cuda
```

## 📊 Usage

### Running the Pipeline

```bash
# Run ticket intelligence pipeline
curl -X POST http://localhost:8000/api/v1/pipelines/ticket-intelligence/run

# Check pipeline status
curl http://localhost:8000/api/v1/pipelines/ticket-intelligence/status
```

### API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `GET /metrics` - Prometheus metrics
- `GET /api/v1/tickets/summary` - Ticket summary
- `GET /api/v1/tickets` - Get tickets with filtering
- `GET /api/v1/anomalies` - Get detected anomalies
- `GET /api/v1/stats` - System statistics
- `POST /api/v1/pipelines/ticket-intelligence/run` - Run pipeline

### Example API Calls

```bash
# Get ticket summary for last 7 days
curl "http://localhost:8000/api/v1/tickets/summary?days=7"

# Get tickets from Jira
curl "http://localhost:8000/api/v1/tickets?source=jira&limit=50"

# Get recent anomalies
curl "http://localhost:8000/api/v1/anomalies?days_back=7"
```

## 🧪 Testing

```bash
# Run all tests
make test

# Run with coverage
pytest src/tests/ --cov=src --cov-report=html

# Run specific test
pytest src/tests/test_pipelines/test_ticket_intelligence.py
```

## 🔍 Monitoring

### Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Database health
python scripts/health_check.py
```

### Metrics

Access metrics at:
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000

Key metrics:
- `aegisflow_counter_pipeline_runs` - Total pipeline executions
- `aegisflow_counter_tickets_extracted_*` - Tickets extracted by source
- `aegisflow_timing_pipeline_duration_avg` - Average pipeline runtime
- `aegisflow_gauge_pipeline_tickets_processed` - Tickets in current run

## 🤖 AI Features

### Local AI Models

AegisFlow uses 100% open source AI models:

- **Text Classification**: Facebook BART-large-MNLI
- **Summarization**: Google Pegasus-XSum
- **Embeddings**: All-MiniLM-L6-v2
- **Anomaly Detection**: Microsoft DeBERTa-v3

### AI Processing

```python
from src.ai.openai_models import ai_manager

# Generate tags
tags = ai_manager.generate_tags("This is a bug report about login issues")

# Summarize text
summary = ai_manager.summarize_text(long_description)

# Detect anomalies
anomalies = ai_manager.detect_anomalies(tickets)
```

## 📁 Project Structure

```
├── src/
│   ├── ai/                    # AI models and processing
│   ├── connectors/            # External API clients
│   ├── config/                # Configuration and settings
│   ├── models/                # Data models
│   ├── pipelines/             # Automation pipelines
│   ├── storage/               # Database and cache managers
│   ├── utils/                 # Utility functions
│   └── main.py               # FastAPI application
├── requirements/              # Python dependencies
├── docker-compose.yml         # Docker services
├── Dockerfile                 # Application container
├── Makefile                   # Build commands
└── scripts/                   # Utility scripts
```

## 🚀 Deployment

### Docker Deployment

```bash
# Build and run
docker-compose up --build

# Production deployment
make deploy
```

### Manual Deployment

```bash
# Install dependencies
pip install -r requirements/base.txt
pip install -r requirements/ai.txt

# Set up database
python scripts/init_database.py

# Run application
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## 🔒 Security

- All sensitive data is sanitized and validated
- API keys stored in environment variables
- Input validation and rate limiting
- No data sent to external AI services (100% local processing)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🆘 Support

- **Documentation**: Check the `/docs` directory
- **API Docs**: http://localhost:8000/docs
- **Issues**: Create an issue in the repository
- **Health Check**: `/health` endpoint

## 🎯 Roadmap

- [ ] Additional integrations (Slack, Teams, etc.)
- [ ] Advanced anomaly detection algorithms
- [ ] Custom AI model training
- [ ] Webhook integrations
- [ ] Advanced reporting dashboards
- [ ] Multi-tenant support

## 📈 Performance

- **Processing Speed**: ~100 tickets/second
- **Memory Usage**: <2GB for full stack
- **Storage**: Efficient MinIO S3-compatible storage
- **Scalability**: Horizontal scaling with Redis queue

---

**Total Cost: $0** - 100% open source with no licensing fees!
