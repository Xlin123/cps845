import { useState } from 'react'
import { sendSessionCreatedNotices, sendSessionDeletedNotices } from '../api'
import SessionsNotPaid from './SessionsNotPaid'

type Props = { role: string; onDone: () => void }
type View = 'menu' | 'warnings'

const PERMISSION_MESSAGE = 'You do not have permission to do that'

function NotifyMembers({ role, onDone }: Props) {
  const [view, setView] = useState<View>('menu')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  function backToMenu() {
    setView('menu')
  }

  function handleWarnings() {
    setMessage(null)
    setError(null)
    if (role !== 'treasurer') {
      setMessage(PERMISSION_MESSAGE)
      return
    }
    setView('warnings')
  }

  async function handleSend(kind: 'created' | 'deleted') {
    setMessage(null)
    setError(null)
    if (role !== 'coach') {
      setMessage(PERMISSION_MESSAGE)
      return
    }
    try {
      const result =
        kind === 'created' ? await sendSessionCreatedNotices() : await sendSessionDeletedNotices()
      setMessage(result.message)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send notices')
    }
  }

  if (view === 'warnings') {
    return <SessionsNotPaid onDone={backToMenu} />
  }

  return (
    <section>
      <h2>Notify Members</h2>
      {error && <p role="alert">{error}</p>}
      {message && <p>{message}</p>}
      <button onClick={handleWarnings}>Send email warnings about sessions unpaid for</button>
      <button onClick={() => handleSend('created')}>
        Send email notifications about sessions created
      </button>
      <button onClick={() => handleSend('deleted')}>
        Send email notifications about sessions deleted
      </button>
      <button onClick={onDone}>Back</button>
    </section>
  )
}

export default NotifyMembers
