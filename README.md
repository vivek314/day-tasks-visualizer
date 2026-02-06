# Day Tasks Visualizer

A Chrome extension with AI-powered task tracking and productivity insights.

## Features

- 📝 **Task Logging**: Log tasks with time ranges
- 📊 **Histogram View**: See time spent per category
- 📈 **Timeline View**: Gantt-style day visualization
- 🤖 **AI Auto-Categorization**: Auto-bucket similar tasks (Groq AI)
- 💬 **AI Chatbot**: Progress analysis and suggestions
- 🎯 **Goal Tracking**: Daily, weekly, monthly progress

## Tech Stack

- **Extension**: Chrome Manifest V3, Vanilla JS
- **Backend**: Node.js, Express.js, SQLite
- **AI**: Groq API (GPT OSS 120b)
- **Charts**: Chart.js

## Project Structure

```
day-tasks-visualizer/
├── extension/       # Chrome Extension
│   ├── manifest.json
│   ├── popup.html/css/js
│   └── js/
├── backend/         # Node.js API
│   ├── server.js
│   ├── routes/
│   ├── models/
│   └── services/
└── README.md
```

## Getting Started

### Backend
```bash
cd backend
npm install
npm run dev
```

### Extension
1. Go to `chrome://extensions/`
2. Enable Developer Mode
3. Click "Load unpacked" → Select `extension/` folder

## License

MIT
