# 🎨 AegisFlow UI Setup Guide

Complete guide to set up the modern web interface for AegisFlow.

## 📋 Prerequisites

Before starting, ensure you have:

1. **Node.js 16+** - [Download Node.js](https://nodejs.org/)
2. **npm** - Comes with Node.js
3. **AegisFlow Backend** - Running on http://localhost:8000

## 🚀 Quick Setup (Recommended)

### Option 1: Using Setup Scripts

**Windows:**
```bash
# Run the Windows setup script
start-ui.bat
```

**Mac/Linux:**
```bash
# Make the script executable and run
chmod +x start-ui.sh
./start-ui.sh
```

### Option 2: Manual Setup

```bash
# Navigate to UI directory
cd ui

# Install dependencies
npm install

# Start development server
npm run dev
```

### Option 3: Using Make

```bash
# Install UI dependencies
make ui-install

# Start UI development server
make ui-start

# Or do both at once
make ui
```

## 🌐 Access Points

Once running, access the application at:

- **🎨 Web UI**: http://localhost:3000
- **🔌 Backend API**: http://localhost:8000
- **📚 API Documentation**: http://localhost:8000/docs
- **💚 Health Check**: http://localhost:8000/health

## 🎯 UI Features

### Dashboard Overview
- **System Status**: Real-time health monitoring
- **Ticket Metrics**: Total counts and statistics
- **AI Processing**: Model status and capabilities
- **Version Info**: Current platform version

### Ticket Management
- **Live Data**: Real-time ticket updates
- **Multi-Source**: Unified view from Jira, Zendesk, Zoho
- **Filtering**: Search and filter capabilities
- **Status Tracking**: Visual status indicators

### Interactive Elements
- **Responsive Design**: Works on desktop, tablet, mobile
- **Modern UI**: Clean, professional interface
- **Smooth Animations**: Subtle transitions and effects
- **Dark Mode Ready**: Easy theme switching

## 🛠️ Development

### Project Structure
```
ui/
├── src/
│   ├── components/
│   │   └── ui/          # Reusable UI components
│   ├── App.jsx             # Main application
│   ├── main.jsx            # Entry point
│   └── index.css           # Global styles
├── package.json              # Dependencies and scripts
├── vite.config.js           # Vite configuration
├── tailwind.config.js       # Tailwind CSS config
└── postcss.config.js        # PostCSS configuration
```

### Available Scripts

```bash
npm run dev      # Start development server
npm run build    # Build for production
npm run preview  # Preview production build
```

### Customization

- **Colors**: Modify `tailwind.config.js`
- **Components**: Edit files in `src/components/ui/`
- **Styles**: Update `src/index.css`
- **Layout**: Modify `src/App.jsx`

## 🔧 Configuration

The UI automatically connects to the AegisFlow backend. To configure:

1. **Backend URL**: Default is `http://localhost:8000`
2. **API Endpoints**: Uses `/health`, `/api/v1/status`, `/api/v1/demo/tickets`
3. **Real-time Updates**: Auto-refreshes every 30 seconds

## 📱 Browser Support

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+
- ✅ Mobile Safari/Chrome

## 🚀 Production Deployment

### Build for Production

```bash
cd ui
npm run build
```

The built files will be in `dist/` directory.

### Serve with Web Server

```bash
# Using any web server
npx serve dist

# Or with Python
python -m http.server 8080

# Or with Node
npx http-server dist -p 8080
```

### Docker Deployment (Advanced)

Create a `Dockerfile` for the UI:

```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "run", "preview"]
```

## 🔍 Troubleshooting

### Common Issues

**"Cannot connect to backend"**
- Ensure AegisFlow backend is running: `python src/simple_main.py`
- Check backend is accessible: http://localhost:8000/health
- Verify no firewall blocking port 8000

**"npm install fails"**
- Check Node.js version: `node --version` (should be 16+)
- Clear npm cache: `npm cache clean --force`
- Delete node_modules: `rm -rf node_modules package-lock.json`

**"UI not loading"**
- Check browser console for errors
- Verify all dependencies installed: `npm list`
- Try hard refresh: Ctrl+F5

### Getting Help

- **UI Issues**: Check browser console and network tab
- **Backend Issues**: Check terminal output of backend server
- **Integration Issues**: Verify API endpoints in browser Network tab

## 🎨 Design System

The UI uses a modern design system:

- **Colors**: Professional blue/gray palette
- **Typography**: Inter font family
- **Spacing**: Consistent 8px grid system
- **Components**: Reusable, accessible components
- **Responsive**: Mobile-first design approach

Enjoy your modern AegisFlow web interface! 🎉
