import { useEffect, useState } from 'react'
import { fetchTeamView, type TeamView as TeamViewData } from '../api'

type Props = { onDone: () => void }

const TEAM_SIZE = 6
const NO_SESSION_MESSAGE = 'There is no session in progress right now'

function TeamView({ onDone }: Props) {
  const [team, setTeam] = useState<TeamViewData | null | undefined>(undefined)
  const [error, setError] = useState<string | null>(null)

  function load() {
    setError(null)
    fetchTeamView()
      .then(setTeam)
      .catch((err) => setError(err instanceof Error ? err.message : 'Could not load the team'))
  }

  useEffect(() => {
    fetchTeamView()
      .then(setTeam)
      .catch((err) => setError(err instanceof Error ? err.message : 'Could not load the team'))
  }, [])

  if (team === undefined && !error) {
    return null
  }

  if (error) {
    return (
      <section>
        <h2>Team</h2>
        <p role="alert">{error}</p>
        <div className="form-actions">
          <button className="btn-secondary" onClick={load}>
            Refresh
          </button>
          <button className="btn-secondary" onClick={onDone}>
            Back
          </button>
        </div>
      </section>
    )
  }

  if (team === null) {
    return (
      <section>
        <h2>Team</h2>
        <p>{NO_SESSION_MESSAGE}</p>
        <div className="form-actions">
          <button className="btn-secondary" onClick={load}>
            Refresh
          </button>
          <button className="btn-secondary" onClick={onDone}>
            Back
          </button>
        </div>
      </section>
    )
  }

  const onCourt = team.players.slice(0, TEAM_SIZE)
  const more = team.players.slice(TEAM_SIZE)

  return (
    <section>
      <h2>Team</h2>
      <div className="team-grid">
        {Array.from({ length: TEAM_SIZE }, (_, i) => {
          const name = onCourt[i]
          return (
            <div
              key={i}
              className={name ? 'team-circle team-circle-filled' : 'team-circle team-circle-empty'}
            >
              {name && (
                <>
                  <span className="team-circle-initial">{name.charAt(0)}</span>
                  <span className="team-circle-name">{name}</span>
                </>
              )}
            </div>
          )
        })}
      </div>
      <p>
        {onCourt.length} of {TEAM_SIZE} checked in
      </p>
      {more.length > 0 && (
        <p>
          +{more.length} more: {more.join(', ')}
        </p>
      )}
      <div className="form-actions">
        <button className="btn-secondary" onClick={load}>
          Refresh
        </button>
        <button className="btn-secondary" onClick={onDone}>
          Back
        </button>
      </div>
    </section>
  )
}

export default TeamView
