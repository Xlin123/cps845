import { useState, type FormEvent } from 'react'
import { signIn, type SignInResult } from '../api'

type Props = { onSignedIn: (result: SignInResult) => void; onCreateProfile: () => void }

function SignIn({ onSignedIn, onCreateProfile }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      const result = await signIn(email, password)
      onSignedIn(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed')
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2>Sign in</h2>
      <label>
        Email address
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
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
      <div className="form-actions">
        <button type="submit" className="btn-primary">
          Sign in
        </button>
        <button type="button" className="btn-secondary" onClick={onCreateProfile}>
          Create a profile
        </button>
      </div>
      {error && (
        <p role="alert" className="message message-error">
          {error}
        </p>
      )}
    </form>
  )
}

export default SignIn
