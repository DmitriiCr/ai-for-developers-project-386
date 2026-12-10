import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { components } from './api/schema'
import { routes } from './routes'

type EventType = components['schemas']['EventType']
type OwnerProfile = components['schemas']['OwnerProfile']

const PROFILE: OwnerProfile = { name: 'Дмитрий', timeZone: 'Europe/Moscow' }

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<RouterProvider router={router} />)
}

// Сеть подменяется только на границе `fetch`: клиент API и страницы настоящие.
// Ответ — функция пути и самого запроса; неизвестный путь роняет тест.
function stubApi(respond: (path: string, request: Request) => Response | Promise<Response>) {
  const fetchMock = vi.fn(async (request: Request) =>
    respond(new URL(request.url).pathname, request),
  )
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

// Ответы API по умолчанию: профиль владельца и список типов встреч.
function apiResponses({
  eventTypes = [],
  profile = () => Response.json(PROFILE),
}: {
  eventTypes?: EventType[]
  profile?: () => Response
} = {}) {
  return (path: string) => {
    switch (path) {
      case '/api/profile':
        return profile()
      case '/api/event-types':
        return Response.json(eventTypes)
      default:
        throw new Error(`Неожиданный запрос ${path}`)
    }
  }
}

// Даёт обработать ответы, которые уже пришли: для проверок, что на экране чего-то нет.
async function settleRequests() {
  await act(() => new Promise((resolve) => setTimeout(resolve, 0)))
}

function requestsTo(fetchMock: ReturnType<typeof stubApi>, path: string) {
  return fetchMock.mock.calls.filter(([request]) => new URL(request.url).pathname === path)
}

beforeEach(() => {
  stubApi(apiResponses())
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('Главная', () => {
  it('объясняет сервис и ведёт в каталог типов встреч', () => {
    renderAt('/')

    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
    expect(screen.getByText(/без регистрации/)).toBeDefined()
    expect(screen.getByRole('link', { name: 'Записаться' }).getAttribute('href')).toBe('/book')
  })

  it('по ссылке «Записаться» открывает каталог, а «На главную» возвращает обратно', async () => {
    const user = userEvent.setup()
    renderAt('/')

    await user.click(screen.getByRole('link', { name: 'Записаться' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Каталог типов встреч' })).toBeDefined()
    expect(await screen.findByText('Владелец пока не добавил типы встреч')).toBeDefined()

    await user.click(screen.getByRole('link', { name: 'На главную' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
  })
})

describe('Шапка гостя', () => {
  it('показывает имя владельца на Главной и в каталоге, а профиль запрашивается один раз', async () => {
    const fetchMock = stubApi(apiResponses())
    const user = userEvent.setup()
    renderAt('/')

    expect(await screen.findByText('Дмитрий · запись на звонок')).toBeDefined()

    await user.click(screen.getByRole('link', { name: 'Записаться' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Каталог типов встреч' })).toBeDefined()
    expect(screen.getByText('Дмитрий · запись на звонок')).toBeDefined()
    expect(requestsTo(fetchMock, '/api/profile')).toHaveLength(1)
  })
})

describe('Главная без профиля', () => {
  it.each([
    [
      'сервер ответил ошибкой',
      () =>
        Response.json({ code: 'internal_error', message: 'Внутренняя ошибка' }, { status: 500 }),
    ],
    [
      'сеть не ответила',
      () => {
        throw new TypeError('Failed to fetch')
      },
    ],
  ])('работает без имени и без сообщения об ошибке, если %s', async (_reason, profile) => {
    const fetchMock = stubApi(apiResponses({ profile }))
    renderAt('/')

    // Текст и переход в каталог видны сразу, не дожидаясь профиля.
    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
    expect(screen.getByRole('link', { name: 'Записаться' }).getAttribute('href')).toBe('/book')

    await waitFor(() => expect(requestsTo(fetchMock, '/api/profile')).toHaveLength(1))
    await settleRequests()

    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
    expect(screen.getByRole('link', { name: 'Записаться' })).toBeDefined()
    expect(screen.queryByText(/Дмитрий/)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByText('Что-то пошло не так. Попробуйте ещё раз')).toBeNull()
  })
})

describe('Каталог типов встреч', () => {
  it('открывается по прямой ссылке /book', () => {
    renderAt('/book')

    expect(screen.getByRole('heading', { level: 1, name: 'Каталог типов встреч' })).toBeDefined()
    expect(screen.getByRole('link', { name: 'На главную' }).getAttribute('href')).toBe('/')
  })

  it('показывает название, описание и длительность каждого типа встречи', async () => {
    const fetchMock = stubApi(
      apiResponses({
        eventTypes: [
          {
            id: 'consultation',
            title: 'Консультация',
            description: 'Разберём ваш вопрос',
            durationMinutes: 30,
          },
          { id: 'review', title: 'Разбор проекта', description: '', durationMinutes: 60 },
        ],
      }),
    )
    renderAt('/book')

    const consultation = await screen.findByRole('link', { name: 'Консультация' })
    expect(consultation.getAttribute('href')).toBe('/book/consultation')
    expect(screen.getByText('Разберём ваш вопрос')).toBeDefined()
    expect(screen.getByText('30 минут')).toBeDefined()
    expect(screen.getByRole('link', { name: 'Разбор проекта' }).getAttribute('href')).toBe(
      '/book/review',
    )
    expect(screen.getByText('60 минут')).toBeDefined()
    expect(screen.queryByText('Владелец пока не добавил типы встреч')).toBeNull()
    expect(requestsTo(fetchMock, '/api/event-types')).toHaveLength(1)
  })

  it('без типов встреч говорит, что владелец их ещё не добавил', async () => {
    renderAt('/book')

    expect(await screen.findByText('Владелец пока не добавил типы встреч')).toBeDefined()
  })

  it('при ошибке загрузки показывает общий текст об ошибке', async () => {
    stubApi(() =>
      Response.json({ code: 'internal_error', message: 'Внутренняя ошибка' }, { status: 500 }),
    )
    renderAt('/book')

    expect(await screen.findByText('Что-то пошло не так. Попробуйте ещё раз')).toBeDefined()
    expect(screen.queryByText('Владелец пока не добавил типы встреч')).toBeNull()
  })

  it('при ошибке с кодом, которого нет в контракте, показывает общий текст', async () => {
    stubApi(() => Response.json({ code: 'brand_new_code', message: 'Новый код' }, { status: 503 }))
    renderAt('/book')

    expect(await screen.findByText('Что-то пошло не так. Попробуйте ещё раз')).toBeDefined()
  })

  it('при ответе-ошибке не в формате API показывает общий текст', async () => {
    stubApi(() => new Response('<html>Bad Gateway</html>', { status: 502 }))
    renderAt('/book')

    expect(await screen.findByText('Что-то пошло не так. Попробуйте ещё раз')).toBeDefined()
  })

  it('при сетевом сбое показывает общий текст об ошибке', async () => {
    stubApi(() => {
      throw new TypeError('Failed to fetch')
    })
    renderAt('/book')

    expect(await screen.findByText('Что-то пошло не так. Попробуйте ещё раз')).toBeDefined()
  })
})

describe('Навигация между гостем и Разделом владельца', () => {
  it('в шапке гостя есть ссылка «Для владельца» на /owner', () => {
    renderAt('/')

    expect(screen.getByRole('link', { name: 'Для владельца' }).getAttribute('href')).toBe('/owner')
  })

  it('/owner открывает Предстоящие встречи', async () => {
    const router = createMemoryRouter(routes, { initialEntries: ['/owner'] })
    render(<RouterProvider router={router} />)

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Предстоящие встречи' }),
    ).toBeDefined()
    expect(router.state.location.pathname).toBe('/owner/bookings')
  })

  it('в шапке Раздела владельца вкладки и ссылка «К записи», а шапки гостя нет', async () => {
    const user = userEvent.setup()
    renderAt('/')

    await user.click(screen.getByRole('link', { name: 'Для владельца' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Предстоящие встречи' }),
    ).toBeDefined()
    expect(screen.getByRole('link', { name: 'Предстоящие встречи' }).getAttribute('href')).toBe(
      '/owner/bookings',
    )
    expect(screen.getByRole('link', { name: 'К записи' }).getAttribute('href')).toBe('/')
    expect(screen.queryByRole('link', { name: 'Для владельца' })).toBeNull()

    await user.click(screen.getByRole('link', { name: 'Типы встреч' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Типы встреч владельца' })).toBeDefined()

    await user.click(screen.getByRole('link', { name: 'К записи' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
  })
})
