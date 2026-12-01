import { useState } from 'react'
import SessionsNotPaid from './SessionsNotPaid'

type Props = { onSignOut: () => void }

function ClubFinances({ onSignOut }: Props) {
  const [sendingWarnings, setSendingWarnings] = useState(false)

  if (sendingWarnings) {
    return <SessionsNotPaid onDone={() => setSendingWarnings(false)} />
  }

  return (
    <section>
      <h2>Club Finances</h2>
      <button onClick={() => setSendingWarnings(true)}>
        Send email warnings about sessions unpaid for
      </button>
      <button onClick={onSignOut}>Sign out</button>
    </section>
  )
}

export default ClubFinances
