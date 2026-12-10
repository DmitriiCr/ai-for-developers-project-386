import { Outlet, type RouteObject } from 'react-router'
import { GuestLayout } from './layouts/GuestLayout'
import { OwnerProfileProvider } from './OwnerProfileProvider'
import { EventTypeCatalog } from './pages/EventTypeCatalog'
import { HomePage } from './pages/HomePage'

// Один массив маршрутов: точка входа строит из него браузерный маршрутизатор,
// тесты — маршрутизатор в памяти.
export const routes: RouteObject[] = [
  {
    // Провайдер над всеми страницами: переходы его не пересоздают,
    // поэтому профиль владельца запрашивается один раз.
    element: (
      <OwnerProfileProvider>
        <Outlet />
      </OwnerProfileProvider>
    ),
    children: [
      {
        element: <GuestLayout />,
        children: [
          { path: '/', element: <HomePage /> },
          { path: '/book', element: <EventTypeCatalog /> },
        ],
      },
    ],
  },
]
