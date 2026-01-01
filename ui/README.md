# News Aggregator UI

A modern, clean React-based UI for the News Aggregator workflow.

## Features

- 🌓 **Dark/Light Mode** - Automatic theme detection with manual toggle
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile
- 🔍 **Smart Search** - Search for news topics with real-time streaming
- 📰 **News Cards** - Beautiful card-based layout for news articles
- ✨ **Newsletter Generation** - AI-powered newsletter creation
- 🎨 **Modern UI** - Clean design with smooth animations

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn

### Installation

```bash
cd ui
npm install
```

### Development

Start the development server:

```bash
npm run dev
```

The app will be available at `http://localhost:3000`.

### Production Build

```bash
npm run build
npm run preview
```

## Project Structure

```
ui/
├── public/
│   └── favicon.svg
├── src/
│   ├── components/
│   │   ├── EmptyState.jsx      # Empty state placeholder
│   │   ├── Header.jsx          # Top navigation bar
│   │   ├── LoadingState.jsx    # Loading skeleton
│   │   ├── NewsCard.jsx        # Individual news article card
│   │   ├── NewsFeed.jsx        # Grid of news cards
│   │   ├── SearchBar.jsx       # Search input component
│   │   ├── Sidebar.jsx         # Category navigation
│   │   └── StreamingOutput.jsx # AI response streaming
│   ├── context/
│   │   └── ThemeContext.jsx    # Dark/light mode context
│   ├── hooks/
│   │   └── useNewsApi.js       # API integration hook
│   ├── styles/
│   │   └── index.css           # Global styles
│   ├── App.jsx                 # Main app component
│   └── main.jsx                # Entry point
├── index.html
├── package.json
└── vite.config.js
```

## API Integration

The UI is designed to work with the FastAPI backend. The Vite dev server proxies `/api` requests to `http://localhost:8000`.

### Expected Endpoints

- `POST /search` - Search for news articles
- `POST /newsletter` - Generate a newsletter

### Response Format

The API should return streaming responses. For structured news data:

```json
{
  "articles": [
    {
      "id": "1",
      "title": "Article Title",
      "summary": "Brief summary...",
      "source": "News Source",
      "url": "https://...",
      "publishedAt": "2024-12-30T10:00:00Z",
      "category": "technology",
      "imageUrl": "https://..."
    }
  ]
}
```

## Customization

### Theme Colors

Edit the CSS variables in `src/styles/index.css`:

```css
:root {
  --accent-primary: #6366f1;
  --accent-secondary: #8b5cf6;
  /* ... */
}
```

### Categories

Edit the categories array in `src/components/Sidebar.jsx` to customize navigation.

## License

MIT
