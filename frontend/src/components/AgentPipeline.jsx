import React from 'react'

const AGENT_LABELS = {
  planner: { icon: '🧠', label: 'Planner' },
  jira_agent: { icon: '🎫', label: 'Jira Agent' },
  knowledge_agent: { icon: '📚', label: 'Knowledge' },
  analytics_agent: { icon: '📊', label: 'Analytics' },
  reporting_agent: { icon: '📝', label: 'Reporting' },
}

export default function AgentPipeline({ agentsNeeded = [], agentsDone = [], running = false }) {
  const allAgents = ['planner', ...agentsNeeded]

  return (
    <div className="pipeline">
      {allAgents.map((agent, i) => {
        const isDone = agentsDone.includes(agent)
        const isActive = running && !isDone && (i === agentsDone.length)
        const isPending = !isDone && !isActive
        const info = AGENT_LABELS[agent] || { icon: '🤖', label: agent }

        return (
          <div key={agent} className="pipeline-step">
            <div className={`agent-chip ${isDone ? 'done' : isActive ? 'active' : 'pending'}`}>
              <span>{info.icon}</span>
              <span>{info.label}</span>
              {isDone && <span>✓</span>}
              {isActive && <span style={{ fontSize: '0.65rem' }}>●</span>}
            </div>
            {i < allAgents.length - 1 && <span className="pipeline-arrow">›</span>}
          </div>
        )
      })}
    </div>
  )
}
