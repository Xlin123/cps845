import { useEffect, useRef, useState, type FormEvent } from 'react'
import { fetchDemoAccounts, signIn, type DemoAccounts, type SignInResult } from '../api'

type Props = { onSignedIn: (result: SignInResult) => void; onCreateProfile: () => void }

function SignIn({ onSignedIn, onCreateProfile }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [demoAccounts, setDemoAccounts] = useState<DemoAccounts | null>(null)
  const demoFetchTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    // Deferred so this optional fetch never blocks or races the sign-in form's own calls.
    demoFetchTimer.current = setTimeout(() => {
      fetchDemoAccounts()
        .then(setDemoAccounts)
        .catch(() => setDemoAccounts(null))
    }, 0)
    return () => {
      if (demoFetchTimer.current !== null) clearTimeout(demoFetchTimer.current)
    }
  }, [])

  // Cancelled synchronously, before the demo-accounts fetch's deferred timer can
  // fire, so it never lands between a sign-in request and that screen's own fetch.
  function cancelPendingDemoFetch() {
    if (demoFetchTimer.current !== null) {
      clearTimeout(demoFetchTimer.current)
      demoFetchTimer.current = null
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    cancelPendingDemoFetch()
    setError(null)
    try {
      const result = await signIn(email, password)
      onSignedIn(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed')
    }
  }

  async function handleDemoSignIn(demoEmail: string) {
    if (demoAccounts === null) return
    cancelPendingDemoFetch()
    setError(null)
    try {
      const result = await signIn(demoEmail, demoAccounts.password)
      onSignedIn(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed')
    }
  }

  return (
    <>
      <form onSubmit={handleSubmit}>
        <h2>Sign in</h2>
        <label>
          Email address
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <button type="submit">Sign in</button>
        {error && <p role="alert">{error}</p>}
        <button type="button" onClick={onCreateProfile}>
          Create a profile
        </button>
      </form>
      {demoAccounts !== null && (
        <section>
          {demoAccounts.accounts.map((account) => (
            <button key={account.email} onClick={() => handleDemoSignIn(account.email)}>
              {`Sign in as ${account.name} (${account.role})`}
            </button>
          ))}
        </section>
      )}
    </>
  )
}

export default SignIn
