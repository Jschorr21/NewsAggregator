import { useState, useCallback } from 'react'
import Header from './components/Header'
import Sidebar from './components/Sidebar'
import SearchBar from './components/SearchBar'
import NewsFeed from './components/NewsFeed'
import StreamingOutput from './components/StreamingOutput'
import { useNewsApi } from './hooks/useNewsApi'
import { ThemeProvider } from './context/ThemeContext'

function AppContent() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [activeCategory, setActiveCategory] = useState('all')
  const { 
    news, 
    loading, 
    streamingContent, 
    isStreaming,
    error, 
    searchNews, 
    generateNewsletter,
    clearNews 
  } = useNewsApi()

  const handleSearch = useCallback((query) => {
    searchNews(query)
  }, [searchNews])

  const handleGenerateNewsletter = useCallback(() => {
    generateNewsletter(activeCategory)
  }, [generateNewsletter, activeCategory])

  const handleClear = useCallback(() => {
    clearNews()
  }, [clearNews])

  return (
    <div className="app">
      <Header 
        onMenuToggle={() => setSidebarOpen(!sidebarOpen)} 
        sidebarOpen={sidebarOpen}
      />
      
      <div className="app-container">
        <Sidebar 
          isOpen={sidebarOpen}
          activeCategory={activeCategory}
          onCategoryChange={setActiveCategory}
          onGenerateNewsletter={handleGenerateNewsletter}
        />
        
        <main className={`main-content ${sidebarOpen ? '' : 'sidebar-closed'}`}>
          <div className="content-wrapper">
            <SearchBar onSearch={handleSearch} loading={loading} />
            
            {error && (
              <div className="error-banner">
                <span>{error}</span>
              </div>
            )}

            {(isStreaming || streamingContent) && (
              <StreamingOutput 
                content={streamingContent} 
                isStreaming={isStreaming} 
                onClear={handleClear}
              />
            )}
            
            <NewsFeed 
              news={news} 
              loading={loading} 
              category={activeCategory}
            />
          </div>
        </main>
      </div>
    </div>
  )
}

function App() {
  return (
    <ThemeProvider>
      <AppContent />
    </ThemeProvider>
  )
}

export default App
