import { useEffect, useState } from 'react'
import { apiRequest } from './api.js'

export function useMqttStatus() {
  const [status, setStatus] = useState(null)

  useEffect(() => {
    let active = true
    const refresh = async () => {
      try {
        const next = await apiRequest('/mqtt/status')
        if (active) setStatus(next)
      } catch {
        if (active) setStatus({ enabled: false, connected: false, state: 'unavailable' })
      }
    }
    refresh()
    const timer = window.setInterval(refresh, 5000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [])

  return status
}
