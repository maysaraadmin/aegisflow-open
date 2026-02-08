#!/bin/bash
# AegisFlow UI Setup Script

echo "🚀 Setting up AegisFlow UI..."
echo ""

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 16+ first."
    echo "Visit: https://nodejs.org/"
    exit 1
fi

# Check Node.js version
NODE_VERSION=$(node --version | cut -d'v' -f2)
echo "✅ Node.js version: $NODE_VERSION"

# Navigate to UI directory
cd ui

# Install dependencies
echo "📦 Installing UI dependencies..."
npm install

if [ $? -eq 0 ]; then
    echo "✅ UI dependencies installed successfully!"
else
    echo "❌ Failed to install UI dependencies"
    exit 1
fi

echo ""
echo "🎨 AegisFlow UI is ready to start!"
echo ""
echo "To start the development server:"
echo "  cd ui && npm run dev"
echo ""
echo "The UI will be available at: http://localhost:3000"
echo ""
echo "Make sure the backend is running first:"
echo "  python src/simple_main.py"
echo ""
echo "Then access:"
echo "  🌐 Web UI: http://localhost:3000"
echo "  🔌 API: http://localhost:8000"
echo "  📚 API Docs: http://localhost:8000/docs"
