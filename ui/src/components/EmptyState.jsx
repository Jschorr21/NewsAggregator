import { Newspaper, Search } from 'lucide-react'

function EmptyState() {
  return (
    <div className="empty-state">
      <div className="empty-state-icon">
        <Newspaper size={64} strokeWidth={1} />
      </div>
      <h3 className="empty-state-title">No news yet</h3>
      <p className="empty-state-description">
        Search for topics you're interested in or generate a personalized newsletter
      </p>
      <div className="empty-state-suggestions">
        <span className="suggestion-label">Try searching for:</span>
        <div className="suggestion-tags">
          <span className="suggestion-tag">AI technology</span>
          <span className="suggestion-tag">Stock market</span>
          <span className="suggestion-tag">Climate change</span>
          <span className="suggestion-tag">Space exploration</span>
        </div>
      </div>
    </div>
  )
}

export default EmptyState
