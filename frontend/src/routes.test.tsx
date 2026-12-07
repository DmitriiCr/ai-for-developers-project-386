import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it } from 'vitest'
import { routes } from './routes'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<RouterProvider router={router} />)
}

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
    expect(screen.getByText('Скоро здесь можно будет выбрать тип встречи')).toBeDefined()

    await user.click(screen.getByRole('link', { name: 'На главную' }))

    expect(screen.getByRole('heading', { level: 1, name: 'Календарь звонков' })).toBeDefined()
  })
})

describe('Каталог типов встреч', () => {
  it('открывается по прямой ссылке /book', () => {
    renderAt('/book')

    expect(screen.getByRole('heading', { level: 1, name: 'Каталог типов встреч' })).toBeDefined()
    expect(screen.getByRole('link', { name: 'На главную' }).getAttribute('href')).toBe('/')
  })
})
