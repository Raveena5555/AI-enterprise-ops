import React from 'react'

const MODES = [['light', '☀️ Light'], ['dark', '🌙 Dark']]

export default function ThemeControls({ theme, setTheme }) {
  return (
    <div className="theme-controls">
      <div className="seg" role="group" aria-label="Colour mode">
        {MODES.map(([key, label]) => (
          <button key={key} className={theme === key ? 'active' : ''}
                  aria-pressed={theme === key} onClick={() => setTheme(key)}>{label}</button>
        ))}
      </div>
    </div>
  )
}
