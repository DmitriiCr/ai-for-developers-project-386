import type { RouteObject } from 'react-router'
import { EventTypeCatalog } from './pages/EventTypeCatalog'
import { HomePage } from './pages/HomePage'

// Один массив маршрутов: точка входа строит из него браузерный маршрутизатор,
// тесты — маршрутизатор в памяти.
export const routes: RouteObject[] = [
  { path: '/', element: <HomePage /> },
  { path: '/book', element: <EventTypeCatalog /> },
]
