import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import type { components } from '../api/schema'
import { errorText, GENERIC_ERROR_TEXT } from '../error-text'

type EventType = components['schemas']['EventType']

type CatalogState =
  | { status: 'loading' }
  | { status: 'failed'; text: string }
  | { status: 'loaded'; eventTypes: EventType[] }

// Каталог типов встреч: docs/product-rules.md, «Каталог типов встреч».
export function EventTypeCatalog() {
  const state = useEventTypes()

  return (
    <main>
      <h1>Каталог типов встреч</h1>
      <CatalogContent state={state} />
      <Link to="/">На главную</Link>
    </main>
  )
}

function CatalogContent({ state }: { state: CatalogState }) {
  switch (state.status) {
    case 'loading':
      return <p>Загружаем типы встреч…</p>
    case 'failed':
      return <p role="alert">{state.text}</p>
    case 'loaded':
      if (state.eventTypes.length === 0) {
        return <p>Владелец пока не добавил типы встреч</p>
      }
      return (
        <ul>
          {state.eventTypes.map((eventType) => (
            <li key={eventType.id}>
              <h2>
                <Link to={`/book/${eventType.id}`}>{eventType.title}</Link>
              </h2>
              {/* Длительность кратна 15, поэтому форма слова всегда «минут». */}
              <p>{eventType.durationMinutes} минут</p>
              {eventType.description !== '' && <p>{eventType.description}</p>}
            </li>
          ))}
        </ul>
      )
  }
}

function useEventTypes(): CatalogState {
  const [state, setState] = useState<CatalogState>({ status: 'loading' })

  useEffect(() => {
    // Ответ, пришедший после ухода со страницы, не применяется.
    let active = true
    api.GET('/api/event-types').then(
      ({ data, error }) => {
        if (active) {
          setState(
            data === undefined
              ? { status: 'failed', text: errorText(error.code) }
              : { status: 'loaded', eventTypes: data },
          )
        }
      },
      () => {
        if (active) {
          // Сеть не ответила: кода ошибки нет.
          setState({ status: 'failed', text: GENERIC_ERROR_TEXT })
        }
      },
    )
    return () => {
      active = false
    }
  }, [])

  return state
}
