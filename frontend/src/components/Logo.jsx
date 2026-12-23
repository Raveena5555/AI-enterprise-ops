import React from 'react'

// Custom mark: one central "planner" node linked to three agent nodes.
// Uses currentColor, so it follows whatever colour its parent sets.
export default function Logo({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <g stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" fill="none">
        <path d="M16 16 8.5 9M16 16l7.5-7M16 16v9" />
      </g>
      <g fill="currentColor">
        <circle cx="16" cy="16" r="3.4" />
        <circle cx="8.5" cy="9" r="2.4" />
        <circle cx="23.5" cy="9" r="2.4" />
        <circle cx="16" cy="25" r="2.4" />
      </g>
    </svg>
  )
}
