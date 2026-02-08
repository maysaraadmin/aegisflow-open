#!/bin/bash
# Environment setup script for AegisFlow

set -e

echo "🚀 Setting up AegisFlow environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data/{raw,processed,models}
mkdir -p logs
mkdir -p notebooks

# Copy environment file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before proceeding."
fi

# Create Python virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "🐍 Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment and install dependencies
echo "📦 Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements/base.txt
pip install -r requirements/ai.txt
pip install -r requirements/dev.txt

# Download NLTK data
echo "📚 Downloading NLTK data..."
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords'); nltk.download('wordnet')"

# Download spaCy model
echo "🧠 Downloading spaCy model..."
python -m spacy download en_core_web_sm

# Start infrastructure services
echo "🏗️  Starting infrastructure services..."
docker-compose up -d postgres redis minio

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check if services are running
echo "🔍 Checking service health..."

# PostgreSQL
if docker-compose exec -T postgres pg_isready -U postgres > /dev/null 2>&1; then
    echo "✅ PostgreSQL is ready"
else
    echo "❌ PostgreSQL is not ready"
fi

# Redis
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is ready"
else
    echo "❌ Redis is not ready"
fi

# MinIO
if curl -f http://localhost:9000/minio/health/live > /dev/null 2>&1; then
    echo "✅ MinIO is ready"
else
    echo "❌ MinIO is not ready"
fi

# Initialize database
echo "🗄️  Initializing database..."
if [ -f "scripts/init_database.py" ]; then
    python scripts/init_database.py
else
    echo "⚠️  Database initialization script not found, skipping..."
fi

# Create log files
echo "📝 Creating log files..."
touch logs/aegisflow.log
touch logs/pipeline.log
touch logs/api.log

# Set permissions
echo "🔐 Setting permissions..."
chmod +x scripts/*.sh
chmod 755 data logs notebooks

# Create systemd service files (optional)
if [ "$1" = "--systemd" ]; then
    echo "🔧 Creating systemd service files..."
    
    sudo tee /etc/systemd/system/aegisflow.service > /dev/null <<EOF
[Unit]
Description=AegisFlow Automation Platform
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$(pwd)
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable aegisflow
    echo "✅ Systemd service created and enabled"
fi

# Print next steps
echo ""
echo "🎉 AegisFlow environment setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys and configuration"
echo "2. Start the application: make run-local"
echo "3. Access the API: http://localhost:8000"
echo "4. View API docs: http://localhost:8000/docs"
echo ""
echo "Services running:"
echo "- PostgreSQL: localhost:5432"
echo "- Redis: localhost:6379"
echo "- MinIO: http://localhost:9000 (Console: http://localhost:9001)"
echo ""
echo "Useful commands:"
echo "- Start all services: make run"
echo "- Run tests: make test"
echo "- View logs: make logs"
echo "- Stop services: docker-compose down"
echo ""
echo "📚 For more information, see README.md"
