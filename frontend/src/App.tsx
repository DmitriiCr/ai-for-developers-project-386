import { useEffect, useState } from 'react'
import { api } from './api/client'
import type { components } from './api/schema'

type EventType = components['schemas']['EventType']

function App() {
  const [eventTypes, setEventTypes] = useState<EventType[]>([])

  useEffect(() => {
    api.GET('/api/event-types').then(({ data }) => {
      if (data) setEventTypes(data)
    })
  }, [])

  return (
    <main>
      <h1>Календарь звонков</h1>
      <p>Типов встреч: {eventTypes.length}</p>
    </main>
  )
}

export default App
