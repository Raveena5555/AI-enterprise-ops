import { useState, useEffect } from 'react'

const THEME_KEY = 'ops-theme' // 'light' | 'dark'

export function applyTheme(theme) {
  document.documentElement.dataset.theme = theme
}

export function useTheme() {
  // Light is the default; the choice is remembered in the browser.
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem(THEME_KEY)
    return saved === 'dark' ? 'dark' : 'light'
  })

  useEffect(() => {
    localStorage.setItem(THEME_KEY, theme)
    applyTheme(theme)
  }, [theme])

  return { theme, setTheme }
}
