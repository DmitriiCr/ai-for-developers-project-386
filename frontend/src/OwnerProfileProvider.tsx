import { useEffect, useState, type ReactNode } from 'react'
import { api } from './api/client'
import { OwnerProfileContext, type OwnerProfileState } from './owner-profile'

/** Запрашивает профиль владельца один раз и отдаёт его страницам через `useOwnerProfile`. */
export function OwnerProfileProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<OwnerProfileState>({ status: 'loading' })

  useEffect(() => {
    // Ответ, пришедший после размонтирования, не применяется.
    let active = true
    api.GET('/api/profile').then(
      ({ data }) => {
        if (active) {
          setState(data === undefined ? { status: 'failed' } : { status: 'loaded', profile: data })
        }
      },
      () => {
        if (active) {
          setState({ status: 'failed' })
        }
      },
    )
    return () => {
      active = false
    }
  }, [])

  return <OwnerProfileContext value={state}>{children}</OwnerProfileContext>
}
