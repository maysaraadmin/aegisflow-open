# AegisFlow UI

Modern web interface for the AegisFlow Open Source Automation Platform.

## 🚀 Quick Start

### Prerequisites
- Node.js 16+ 
- npm or yarn

### Installation

```bash
cd ui
npm install
```

### Development

```bash
npm run dev
```

The UI will be available at http://localhost:3000

### Build for Production

```bash
npm run build
```

## 🎨 Features

- **Modern Design**: Built with React 18 and Tailwind CSS
- **Responsive Layout**: Works on desktop, tablet, and mobile
- **Real-time Updates**: Live status and ticket updates
- **Interactive Dashboard**: Charts and metrics visualization
- **Dark Mode Ready**: Easy theme switching
- **Component Library**: Reusable UI components

## 📁 Project Structure

```
ui/
├── src/
│   ├── components/
│   │   └── ui/          # Reusable UI components
│   ├── App.jsx             # Main application component
│   ├── main.jsx            # Application entry point
│   └── index.css           # Global styles
├── package.json
├── vite.config.js
├── tailwind.config.js
└── postcss.config.js
```

## 🔧 Configuration

The UI connects to the AegisFlow API running on `http://localhost:8000`. Make sure the backend is running before starting the UI.

## 🎯 Available Features

- **Dashboard Overview**: System status and metrics
- **Ticket Management**: View and filter tickets from multiple sources
- **Real-time Updates**: Automatic refresh of ticket data
- **Health Monitoring**: Service status and connectivity checks
- **API Integration**: Full integration with AegisFlow backend

## 🎨 Customization

The UI uses Tailwind CSS for styling. You can customize the theme by modifying:

- `tailwind.config.js` - Color scheme and design tokens
- `src/index.css` - Custom CSS and component styles
- Component files in `src/components/ui/` - Individual component styles

## 📱 Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Android Chrome)

## 🚀 Deployment

For production deployment, build the UI and serve the static files:

```bash
npm run build
# Serve the dist/ folder with your preferred web server
```
