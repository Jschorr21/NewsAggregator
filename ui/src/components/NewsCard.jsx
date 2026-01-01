import { ExternalLink, Clock, Tag } from 'lucide-react'

function NewsCard({ article }) {
  const {
    title,
    summary,
    source,
    url,
    publishedAt,
    category,
    imageUrl
  } = article

  const formatDate = (dateString) => {
    if (!dateString) return ''
    const date = new Date(dateString)
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    })
  }

  return (
    <article className="news-card">
      {imageUrl && (
        <div className="card-image">
          <img src={imageUrl} alt={title} loading="lazy" />
        </div>
      )}
      
      <div className="card-content">
        <div className="card-meta">
          {source && <span className="card-source">{source}</span>}
          {publishedAt && (
            <span className="card-date">
              <Clock size={14} />
              {formatDate(publishedAt)}
            </span>
          )}
        </div>

        <h3 className="card-title">{title}</h3>
        
        {summary && (
          <p className="card-summary">{summary}</p>
        )}

        <div className="card-footer">
          {category && (
            <span className="card-tag">
              <Tag size={14} />
              {category}
            </span>
          )}
          
          {url && (
            <a 
              href={url} 
              target="_blank" 
              rel="noopener noreferrer"
              className="card-link"
            >
              Read more
              <ExternalLink size={14} />
            </a>
          )}
        </div>
      </div>
    </article>
  )
}

export default NewsCard
