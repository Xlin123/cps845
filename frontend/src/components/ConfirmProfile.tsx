import { useEffect, useState } from 'react'
import { confirmProfile } from '../api'

function ConfirmProfile() {
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get('token') ?? ''
    confirmProfile(token)
      .then(setMessage)
      .catch((err) => setError(err instanceof Error ? err.message : 'Could not confirm your profile'))
  }, [])

  return (
    <section>
      <h2>Confirm your profile</h2>
      {message && (
        <>
          <p>{message}</p>
          <a href="/">Sign in</a>
        </>
      )}
      {error && (
        <p role="alert" className="message message-error">
          {error}
        </p>
      )}
    </section>
  )
}

export default ConfirmProfile
