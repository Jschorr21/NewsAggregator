import { 
  Newspaper, 
  TrendingUp, 
  Briefcase, 
  Cpu, 
  Heart, 
  Globe,
  FileText,
  Sparkles
} from 'lucide-react'

const categories = [
  { id: 'all', name: 'All News', icon: Newspaper },
  { id: 'trending', name: 'Trending', icon: TrendingUp },
  { id: 'business', name: 'Business', icon: Briefcase },
  { id: 'technology', name: 'Technology', icon: Cpu },
  { id: 'health', name: 'Health', icon: Heart },
  { id: 'world', name: 'World', icon: Globe },
]

function Sidebar({ isOpen, activeCategory, onCategoryChange, onGenerateNewsletter }) {
  return (
    <aside className={`sidebar ${isOpen ? 'open' : 'closed'}`}>
      <nav className="sidebar-nav">
        <div className="nav-section">
          <h3 className="nav-section-title">Categories</h3>
          <ul className="nav-list">
            {categories.map(({ id, name, icon: Icon }) => (
              <li key={id}>
                <button
                  className={`nav-item ${activeCategory === id ? 'active' : ''}`}
                  onClick={() => onCategoryChange(id)}
                >
                  <Icon size={18} />
                  <span>{name}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="nav-section">
          <h3 className="nav-section-title">Actions</h3>
          <ul className="nav-list">
            <li>
              <button className="nav-item action-button" onClick={onGenerateNewsletter}>
                <Sparkles size={18} />
                <span>Generate Newsletter</span>
              </button>
            </li>
          </ul>
        </div>
      </nav>

      <div className="sidebar-footer">
        <p className="version">v1.0.0</p>
      </div>
    </aside>
  )
}

export default Sidebar
