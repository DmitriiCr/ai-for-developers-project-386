// Список типов встреч из `GET /api/event-types` в порядке создания: его читают и гость
// (Каталог типов встреч), и владелец (Типы встреч владельца).
// docs/product-rules.md, «Каталог типов встреч», «Типы встреч владельца».
import { useCallback, useEffect, useState } from 'react'
import { api } from './api/client'
import type { components } from './api/schema'
import { errorText, GENERIC_ERROR_TEXT } from './error-text'

type EventType = components['schemas']['EventType']

export type EventTypesState =
  | { status: 'loading' }
  | { status: 'failed'; text: string }
  | { status: 'loaded'; eventTypes: EventType[] }

/**
 * Загружает список при открытии страницы. `reload` запрашивает его заново,
 * а до ответа на экране остаётся прежний список.
 */
export function useEventTypes(): { state: EventTypesState; reload: () => void } {
  const [state, setState] = useState<EventTypesState>({ status: 'loading' })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    // Ответ, пришедший после ухода со страницы или после нового запроса, не применяется.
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
  }, [version])

  const reload = useCallback(() => setVersion((current) => current + 1), [])
  return { state, reload }
}
