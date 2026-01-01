import { Menu, X, Sun, Moon, Newspaper } from 'lucide-react'
import { useTheme } from '../context/ThemeContext'

function Header({ onMenuToggle, sidebarOpen }) {
  const { theme, toggleTheme } = useTheme()

  return (
    <header className="header">
      <div className="header-left">
        <button 
          className="icon-button menu-toggle"
          onClick={onMenuToggle}
          aria-label="Toggle sidebar"
        >
          {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
        
        <div className="logo">
          <Newspaper className="logo-icon" size={28} />
          <span className="logo-text">NewsAggregator</span>
        </div>
      </div>

      <div className="header-right">
        <button 
          className="icon-button theme-toggle"
          onClick={toggleTheme}
          aria-label="Toggle theme"
        >
          {theme === 'light' ? <Moon size={20} /> : <Sun size={20} />}
        </button>
      </div>
    </header>
  )
}

export default Header
