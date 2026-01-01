function LoadingState() {
  return (
    <div className="loading-state">
      <div className="loading-grid">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="loading-card">
            <div className="loading-image skeleton"></div>
            <div className="loading-content">
              <div className="loading-meta skeleton"></div>
              <div className="loading-title skeleton"></div>
              <div className="loading-summary">
                <div className="skeleton"></div>
                <div className="skeleton"></div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default LoadingState
