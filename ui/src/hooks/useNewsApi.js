import { useState, useCallback } from 'react'

const API_BASE = '/api'

export function useNewsApi() {
  const [news, setNews] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [streamingContent, setStreamingContent] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)

  const searchNews = useCallback(async (query) => {
    if (!query.trim()) return
    
    setLoading(true)
    setError(null)
    setStreamingContent('')
    setIsStreaming(true)

    try {
      const response = await fetch(`${API_BASE}/search`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query }),
      })

      if (!response.ok) {
        throw new Error(`Failed to fetch news: ${response.status}`)
      }

      // Handle streaming response
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let content = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        const chunk = decoder.decode(value, { stream: true })
        content += chunk
        setStreamingContent(content)
      }

      // Keep the markdown content as-is for display
      // The StreamingOutput component will render it
      
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
      setIsStreaming(false)
    }
  }, [])

  const generateNewsletter = useCallback(async (topic, category = 'all') => {
    setLoading(true)
    setError(null)
    setStreamingContent('')
    setIsStreaming(true)

    try {
      const response = await fetch(`${API_BASE}/newsletter`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          topic: topic || category,
          category,
          days: 7
        }),
      })

      if (!response.ok) {
        throw new Error(`Failed to generate newsletter: ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let content = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        const chunk = decoder.decode(value, { stream: true })
        content += chunk
        setStreamingContent(content)
      }
      
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
      setIsStreaming(false)
    }
  }, [])

  const clearNews = useCallback(() => {
    setNews([])
    setStreamingContent('')
    setError(null)
  }, [])

  return {
    news,
    loading,
    error,
    streamingContent,
    isStreaming,
    searchNews,
    generateNewsletter,
    clearNews,
  }
}
