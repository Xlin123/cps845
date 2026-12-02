import { useEffect, useState } from 'react'
import { checkIn, fetchSessionsAttended } from '../api'
import CreateSession from './CreateSession'
import DeleteSession from './DeleteSession'
import NotifyMembers from './NotifyMembers'
import TeamView from './TeamView'
import UnpaidSessions from './UnpaidSessions'

type Props = { role: string }
type Message = { text: string; kind: 'success' | 'error' }

function MainMenu({ role }: Props) {
  const [creatingSession, setCreatingSession] = useState(false)
  const [deletingSession, setDeletingSession] = useState(false)
  const [viewingUnpaidSessions, setViewingUnpaidSessions] = useState(false)
  const [notifyingMembers, setNotifyingMembers] = useState(false)
  const [viewingTeam, setViewingTeam] = useState(false)
  const [sessionsAttended, setSessionsAttended] = useState<number | null>(null)
  const [message, setMessage] = useState<Message | null>(null)

  useEffect(() => {
    fetchSessionsAttended()
      .then(setSessionsAttended)
      .catch(() => setSessionsAttended(null))
  }, [])

  async function handleCheckIn() {
    setMessage(null)
    try {
      const result = await checkIn()
      setSessionsAttended(result.sessionsAttended)
      setMessage({
        text:
          result.price > 0
            ? `Checked in. You owe ${result.price.toFixed(2)} for this session.`
            : 'Checked in.',
        kind: 'success',
      })
    } catch (err) {
      setMessage({ text: err instanceof Error ? err.message : 'Could not check in', kind: 'error' })
    }
  }

  if (creatingSession) {
    return <CreateSession onDone={() => setCreatingSession(false)} />
  }

  if (deletingSession) {
    return <DeleteSession onDone={() => setDeletingSession(false)} />
  }

  if (viewingUnpaidSessions) {
    return <UnpaidSessions onDone={() => setViewingUnpaidSessions(false)} />
  }

  if (notifyingMembers) {
    return <NotifyMembers role={role} onDone={() => setNotifyingMembers(false)} />
  }

  if (viewingTeam) {
    return <TeamView onDone={() => setViewingTeam(false)} />
  }

  return (
    <section>
      <h2>Main menu</h2>
      {sessionsAttended !== null && <p>Sessions attended: {sessionsAttended}</p>}
      {message && (
        <p role="alert" className={`message message-${message.kind}`}>
          {message.text}
        </p>
      )}
      <div className="menu-grid">
        {role === 'coach' && (
          <>
            <button className="menu-card" onClick={() => setCreatingSession(true)}>
              <span className="menu-card-title">Create Session</span>
              <p className="menu-card-description" aria-hidden="true">
                Schedule a new session for the club.
              </p>
            </button>
            <button className="menu-card" onClick={() => setDeletingSession(true)}>
              <span className="menu-card-title">Delete Session</span>
              <p className="menu-card-description" aria-hidden="true">
                Cancel one or more upcoming sessions.
              </p>
            </button>
            <button className="menu-card" onClick={() => setViewingTeam(true)}>
              <span className="menu-card-title">Team</span>
              <p className="menu-card-description" aria-hidden="true">
                See who has checked in to the session in progress.
              </p>
            </button>
          </>
        )}
        {role === 'customer' && (
          <button className="menu-card" onClick={() => setViewingUnpaidSessions(true)}>
            <span className="menu-card-title">Unpaid Sessions</span>
            <p className="menu-card-description" aria-hidden="true">
              See your unpaid sessions and pay for them.
            </p>
          </button>
        )}
        <button className="menu-card" onClick={handleCheckIn}>
          <span className="menu-card-title">Check In</span>
          <p className="menu-card-description" aria-hidden="true">
            Check in to the session in progress.
          </p>
        </button>
        <button className="menu-card" onClick={() => setNotifyingMembers(true)}>
          <span className="menu-card-title">Notify Members</span>
          <p className="menu-card-description" aria-hidden="true">
            Send queued session and payment notices to members.
          </p>
        </button>
      </div>
    </section>
  )
}

export default MainMenu
