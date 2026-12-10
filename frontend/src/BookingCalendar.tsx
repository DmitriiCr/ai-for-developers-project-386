// Календарь Страницы типа встречи: дни окна записи из API и выбранный день в `?date=`.
// docs/product-rules.md, «Страница типа встречи», «Окно записи», «Показ слотов».
// «Сегодня» календарь не вычисляет: дни окна отдаёт сервер.
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { api } from './api/client'
import type { components } from './api/schema'
import { errorText, GENERIC_ERROR_TEXT } from './error-text'
import { formatDay } from './time-format'

type BookingWindowDay = components['schemas']['BookingWindowDay']

type WindowDaysState =
  | { status: 'loading' }
  | { status: 'failed'; text: string }
  | { status: 'loaded'; days: BookingWindowDay[] }

const DATE_PARAM = 'date'

/** Дни окна записи типа встречи. Компонент пересоздаётся с новым `eventTypeId`. */
export function BookingCalendar({ eventTypeId }: { eventTypeId: string }) {
  const state = useWindowDays(eventTypeId)
  const [searchParams, setSearchParams] = useSearchParams()

  switch (state.status) {
    case 'loading':
      return <p>Загружаем дни…</p>
    case 'failed':
      return <p role="alert">{state.text}</p>
    case 'loaded': {
      // День из адреса, которого нет среди дней окна, считается невыбранным.
      const requested = searchParams.get(DATE_PARAM)
      const selected = state.days.find(({ date }) => date === requested)?.date
      return (
        <>
          <h2>Выберите день</h2>
          <ul aria-label="Дни окна записи">
            {state.days.map(({ date, hasFreeSlots }) => (
              <li key={date}>
                {/* Причину неактивности (выходной или всё занято) гость не видит. */}
                <button
                  type="button"
                  disabled={!hasFreeSlots}
                  aria-pressed={date === selected}
                  onClick={() => setSearchParams({ [DATE_PARAM]: date })}
                >
                  {formatDay(date)}
                </button>
              </li>
            ))}
          </ul>
        </>
      )
    }
  }
}

function useWindowDays(eventTypeId: string): WindowDaysState {
  const [state, setState] = useState<WindowDaysState>({ status: 'loading' })

  useEffect(() => {
    // Ответ, пришедший после ухода со страницы, не применяется.
    let active = true
    api.GET('/api/event-types/{eventTypeId}/days', { params: { path: { eventTypeId } } }).then(
      ({ data, error }) => {
        if (active) {
          setState(
            data === undefined
              ? { status: 'failed', text: errorText(error.code) }
              : { status: 'loaded', days: data },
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
  }, [eventTypeId])

  return state
}
