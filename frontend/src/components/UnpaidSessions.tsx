import { useEffect, useState } from 'react'
import { fetchUnpaidSessions, payUnpaidSessions, type UnpaidSession } from '../api'

type Props = { onDone: () => void }

const NOTHING_OWED_MESSAGE = 'You have no unpaid sessions'

function UnpaidSessions({ onDone }: Props) {
  const [sessions, setSessions] = useState<UnpaidSession[] | null>(null)
  const [total, setTotal] = useState(0)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchUnpaidSessions()
      .then((summary) => {
        setSessions(summary.sessions)
        setTotal(summary.total)
        setMessage(summary.message)
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : 'Could not load unpaid sessions'),
      )
  }, [])

  async function handlePay() {
    try {
      const result = await payUnpaidSessions(total)
      setSessions(result.sessions)
      setTotal(result.total)
      setMessage(result.message)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not pay')
    }
  }

  if (sessions === null) {
    return error ? <p role="alert">{error}</p> : null
  }

  if (message === NOTHING_OWED_MESSAGE) {
    return (
      <section>
        <h2>Unpaid Sessions</h2>
        <p>{message}</p>
        <button onClick={onDone}>Back</button>
      </section>
    )
  }

  return (
    <section>
      <h2>Unpaid Sessions</h2>
      {message && <p role="alert">{message}</p>}
      {error && <p role="alert">{error}</p>}
      <table>
        <tbody>
          {sessions.map((s, index) => (
            <tr key={`${s.date}-${index}`}>
              <td>{s.date}</td>
              <td>{s.cost.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>Total owed: {total.toFixed(2)}</p>
      <button onClick={handlePay}>Pay</button>
      <button onClick={onDone}>Back</button>
    </section>
  )
}

export default UnpaidSessions
