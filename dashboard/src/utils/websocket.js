export class ExecutionWebSocket {
  constructor(url, handlers = {}) {
    this.url = url
    this.handlers = {
      onOpen: handlers.onOpen || (() => {}),
      onMessage: handlers.onMessage || (() => {}),
      onClose: handlers.onClose || (() => {}),
      onError: handlers.onError || (() => {}),
      onRawMessage: handlers.onRawMessage || (() => {}),
    }
    this.ws = null
    this.messageBuffer = ''
    this.errorCount = 0
    this.maxErrors = 10
  }

  connect() {
    return new Promise((resolve, reject) => {
      try {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
        const wsUrl = this.url.startsWith('ws') ? this.url : `${protocol}//${window.location.host}${this.url}`
        
        console.log('[WebSocket] Connecting to:', wsUrl)
        this.ws = new WebSocket(wsUrl)

        this.ws.onopen = () => {
          console.log('[WebSocket] Connection established')
          this.errorCount = 0
          this.messageBuffer = ''
          this.handlers.onOpen()
          resolve()
        }

        this.ws.onmessage = (event) => {
          this.handlers.onRawMessage(event.data)
          this.safeParseMessage(event.data)
        }

        this.ws.onclose = (event) => {
          console.log('[WebSocket] Connection closed', event.code, event.reason)
          this.handlers.onClose(event)
        }

        this.ws.onerror = (error) => {
          console.error('[WebSocket] Connection error:', error)
          this.handlers.onError(error)
          if (!this.ws || this.ws.readyState === WebSocket.CLOSED) {
            reject(error)
          }
        }
      } catch (e) {
        console.error('[WebSocket] Failed to create connection:', e)
        reject(e)
      }
    })
  }

  safeParseMessage(rawData) {
    if (!rawData || typeof rawData !== 'string') {
      console.warn('[WebSocket] Received empty or invalid message')
      return
    }

    const trimmed = rawData.trim()
    if (!trimmed) {
      console.warn('[WebSocket] Received empty message')
      return
    }

    try {
      const data = JSON.parse(trimmed)
      this.errorCount = 0
      this.handlers.onMessage(data)
    } catch (e) {
      this.errorCount++
      console.warn(`[WebSocket] Parse error (${this.errorCount}/${this.maxErrors}):`, e.message)
      console.warn('[WebSocket] Raw data preview:', trimmed.substring(0, 200))

      if (this.messageBuffer) {
        try {
          const combined = this.messageBuffer + trimmed
          const data = JSON.parse(combined)
          console.log('[WebSocket] Successfully parsed buffered message')
          this.messageBuffer = ''
          this.errorCount = 0
          this.handlers.onMessage(data)
          return
        } catch (e2) {
          console.warn('[WebSocket] Combined parse also failed')
        }
      }

      if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
        this.messageBuffer = trimmed
        console.log('[WebSocket] Buffered partial message, waiting for continuation')
      } else {
        this.messageBuffer = ''
      }

      if (this.errorCount >= this.maxErrors) {
        console.error('[WebSocket] Too many parse errors, notifying handler')
        this.handlers.onError(new Error(`消息解析失败次数过多 (${this.maxErrors}次)`))
      }
    }
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      try {
        const jsonStr = JSON.stringify(data)
        this.ws.send(jsonStr)
        console.log('[WebSocket] Sent:', data.type || 'message')
        return true
      } catch (e) {
        console.error('[WebSocket] Failed to send message:', e)
        return false
      }
    } else {
      console.warn('[WebSocket] Cannot send, connection not open')
      return false
    }
  }

  close() {
    if (this.ws) {
      try {
        this.ws.close()
      } catch (e) {
        console.error('[WebSocket] Error closing connection:', e)
      }
      this.ws = null
      this.messageBuffer = ''
    }
  }

  isConnected() {
    return this.ws && this.ws.readyState === WebSocket.OPEN
  }
}
