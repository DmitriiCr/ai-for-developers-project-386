// Календарь Страницы типа встречи: дни окна записи из API, выбранный день в `?date=`
// и под календарём слоты выбранного дня.
// docs/product-rules.md, «Страница типа встречи», «Окно записи», «Показ слотов».
// «Сегодня» календарь не вычисляет: дни окна отдаёт сервер.
import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { api } from './api/client'
import type { components } from './api/schema'
import { DaySlots } from './DaySlots'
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
  const { state, reload } = useWindowDays(eventTypeId)
  const [searchParams, setSearchParams] = useSearchParams()

  // День вышел из окна, пока страница была открыта: дни запрашиваются заново,
  // а выбор дня снимается без сообщения об ошибке.
  function deselectDayOutsideWindow() {
    reload()
    setSearchParams(
      (current) => {
        const next = new URLSearchParams(current)
        next.delete(DATE_PARAM)
        return next
      },
      { replace: true },
    )
  }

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
          {selected !== undefined && (
            <DaySlots
              key={selected}
              eventTypeId={eventTypeId}
              date={selected}
              onOutsideWindow={deselectDayOutsideWindow}
            />
          )}
        </>
      )
    }
  }
}

/**
 * Дни окна записи типа встречи. `reload` запрашивает их заново,
 * а до ответа на экране остаются прежние дни.
 */
function useWindowDays(eventTypeId: string): { state: WindowDaysState; reload: () => void } {
  const [state, setState] = useState<WindowDaysState>({ status: 'loading' })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    // Ответ, пришедший после ухода со страницы или после нового запроса, не применяется.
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
  }, [eventTypeId, version])

  const reload = useCallback(() => setVersion((current) => current + 1), [])
  return { state, reload }
}
