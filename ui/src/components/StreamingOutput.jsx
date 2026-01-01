import { Bot, Loader2, Copy, Check, X } from 'lucide-react'
import { useState, useEffect, useRef } from 'react'

// Simple markdown renderer for newsletter output
function renderMarkdown(text) {
  if (!text) return null
  
  // Split into lines for processing
  const lines = text.split('\n')
  const elements = []
  let inCodeBlock = false
  let codeContent = []
  let listItems = []
  let inList = false
  
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]
    
    // Code blocks
    if (line.startsWith('```')) {
      if (inCodeBlock) {
        elements.push(
          <pre key={`code-${i}`} className="markdown-code-block">
            <code>{codeContent.join('\n')}</code>
          </pre>
        )
        codeContent = []
        inCodeBlock = false
      } else {
        inCodeBlock = true
      }
      continue
    }
    
    if (inCodeBlock) {
      codeContent.push(line)
      continue
    }
    
    // Flush list if we hit a non-list line
    if (inList && !line.trim().startsWith('-') && !line.trim().startsWith('*') && !line.trim().match(/^\d+\./)) {
      elements.push(<ul key={`list-${i}`} className="markdown-list">{listItems}</ul>)
      listItems = []
      inList = false
    }
    
    // Headers
    if (line.startsWith('# ')) {
      elements.push(<h1 key={i} className="markdown-h1">{line.slice(2)}</h1>)
    } else if (line.startsWith('## ')) {
      elements.push(<h2 key={i} className="markdown-h2">{line.slice(3)}</h2>)
    } else if (line.startsWith('### ')) {
      elements.push(<h3 key={i} className="markdown-h3">{line.slice(4)}</h3>)
    } else if (line.startsWith('#### ')) {
      elements.push(<h4 key={i} className="markdown-h4">{line.slice(5)}</h4>)
    }
    // Horizontal rule
    else if (line.trim() === '---' || line.trim() === '***') {
      elements.push(<hr key={i} className="markdown-hr" />)
    }
    // List items
    else if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
      inList = true
      const content = line.trim().slice(2)
      listItems.push(<li key={`li-${i}`}>{renderInlineMarkdown(content)}</li>)
    }
    // Numbered list
    else if (line.trim().match(/^\d+\.\s/)) {
      inList = true
      const content = line.trim().replace(/^\d+\.\s/, '')
      listItems.push(<li key={`li-${i}`}>{renderInlineMarkdown(content)}</li>)
    }
    // Empty line
    else if (line.trim() === '') {
      elements.push(<div key={i} className="markdown-spacer" />)
    }
    // Regular paragraph
    else {
      elements.push(<p key={i} className="markdown-p">{renderInlineMarkdown(line)}</p>)
    }
  }
  
  // Flush remaining list
  if (listItems.length > 0) {
    elements.push(<ul key="final-list" className="markdown-list">{listItems}</ul>)
  }
  
  return elements
}

// Render inline markdown (bold, italic, links, code)
function renderInlineMarkdown(text) {
  if (!text) return text
  
  const parts = []
  let remaining = text
  let keyIndex = 0
  
  while (remaining.length > 0) {
    // Bold: **text** or __text__
    let match = remaining.match(/^(.*?)\*\*(.+?)\*\*(.*)$/)
    if (!match) match = remaining.match(/^(.*?)__(.+?)__(.*)$/)
    if (match) {
      if (match[1]) parts.push(match[1])
      parts.push(<strong key={keyIndex++}>{match[2]}</strong>)
      remaining = match[3]
      continue
    }
    
    // Inline code: `code`
    match = remaining.match(/^(.*?)`(.+?)`(.*)$/)
    if (match) {
      if (match[1]) parts.push(match[1])
      parts.push(<code key={keyIndex++} className="markdown-inline-code">{match[2]}</code>)
      remaining = match[3]
      continue
    }
    
    // Links: [text](url)
    match = remaining.match(/^(.*?)\[(.+?)\]\((.+?)\)(.*)$/)
    if (match) {
      if (match[1]) parts.push(match[1])
      parts.push(
        <a key={keyIndex++} href={match[3]} target="_blank" rel="noopener noreferrer" className="markdown-link">
          {match[2]}
        </a>
      )
      remaining = match[4]
      continue
    }
    
    // Plain URL detection
    match = remaining.match(/^(.*?)(https?:\/\/[^\s<>]+)(.*)$/)
    if (match) {
      if (match[1]) parts.push(match[1])
      parts.push(
        <a key={keyIndex++} href={match[2]} target="_blank" rel="noopener noreferrer" className="markdown-link">
          {match[2]}
        </a>
      )
      remaining = match[3]
      continue
    }
    
    // No more matches, add remaining text
    parts.push(remaining)
    break
  }
  
  return parts.length === 1 ? parts[0] : parts
}

function StreamingOutput({ content, isStreaming, onClear }) {
  const [copied, setCopied] = useState(false)
  const contentRef = useRef(null)
  
  // Auto-scroll to bottom while streaming
  useEffect(() => {
    if (isStreaming && contentRef.current) {
      contentRef.current.scrollTop = contentRef.current.scrollHeight
    }
  }, [content, isStreaming])
  
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
    }
  }
  
  if (!content) return null

  return (
    <div className="streaming-output">
      <div className="streaming-header">
        <div className="streaming-header-left">
          <Bot size={20} />
          <span>AI Newsletter Generator</span>
          {isStreaming && <Loader2 className="streaming-loader" size={16} />}
        </div>
        <div className="streaming-header-actions">
          <button 
            className="copy-button" 
            onClick={handleCopy}
            title="Copy to clipboard"
          >
            {copied ? <Check size={16} /> : <Copy size={16} />}
            {copied ? 'Copied!' : 'Copy'}
          </button>
          {!isStreaming && onClear && (
            <button 
              className="clear-button" 
              onClick={onClear}
              title="Clear output"
            >
              <X size={16} />
              Clear
            </button>
          )}
        </div>
      </div>
      <div className="streaming-content" ref={contentRef}>
        <div className="markdown-content">
          {renderMarkdown(content)}
        </div>
      </div>
    </div>
  )
}

export default StreamingOutput
