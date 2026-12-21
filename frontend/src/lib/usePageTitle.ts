import { useEffect } from 'react'

/** Sets the browser tab title, e.g. "Lookbook · TryTheLook". */
export function usePageTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} · TryTheLook` : 'TryTheLook'
  }, [title])
}
