import { useEffect, useState } from 'react'
import {
  fetchUnpaidWarnings,
  sendUnpaidWarnings,
  type UnpaidWarningCustomer,
} from '../api'

type Props = { onDone: () => void }

function SessionsNotPaid({ onDone }: Props) {
  const [customers, setCustomers] = useState<UnpaidWarningCustomer[] | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchUnpaidWarnings()
      .then((result) => {
        setCustomers(result.customers)
        setMessage(result.message)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Could not load the list'))
  }, [])

  async function handleSendWarnings() {
    try {
      await sendUnpaidWarnings()
      onDone()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send warnings')
    }
  }

  if (customers === null) {
    return error ? <p role="alert">{error}</p> : null
  }

  if (message !== null) {
    return (
      <section>
        <h2>Sessions not paid</h2>
        <p>{message}</p>
        <button onClick={onDone}>Back</button>
      </section>
    )
  }

  return (
    <section>
      <h2>Sessions not paid</h2>
      {error && <p role="alert">{error}</p>}
      <ul>
        {customers.map((c) => (
          <li key={c.email}>
            {c.name} owes {c.owed.toFixed(2)}
          </li>
        ))}
      </ul>
      <button onClick={handleSendWarnings}>Send Warnings</button>
      <button onClick={onDone}>Back</button>
    </section>
  )
}

export default SessionsNotPaid
