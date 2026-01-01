import NewsCard from './NewsCard'
import EmptyState from './EmptyState'
import LoadingState from './LoadingState'

function NewsFeed({ news, loading, category }) {
  if (loading && news.length === 0) {
    return <LoadingState />
  }

  if (!loading && news.length === 0) {
    return <EmptyState />
  }

  return (
    <div className="news-feed">
      <div className="feed-header">
        <h2 className="feed-title">
          {category === 'all' ? 'Latest News' : category.charAt(0).toUpperCase() + category.slice(1)}
        </h2>
        <span className="feed-count">{news.length} articles</span>
      </div>
      
      <div className="news-grid">
        {news.map((article, index) => (
          <NewsCard key={article.id || index} article={article} />
        ))}
      </div>
    </div>
  )
}

export default NewsFeed
