import { useState, type FormEvent } from 'react'
import { signUp } from '../api'

type Props = { onDone: () => void }

type FieldErrors = {
  name?: string
  email?: string
  phone?: string
  password?: string
  coachCode?: string
}

function fieldErrorFor(message: string): { fieldErrors: FieldErrors; formError: string | null } {
  if (message.includes('name')) return { fieldErrors: { name: message }, formError: null }
  if (message.includes('email')) return { fieldErrors: { email: message }, formError: null }
  if (message.includes('password')) return { fieldErrors: { password: message }, formError: null }
  if (message.includes('phone')) return { fieldErrors: { phone: message }, formError: null }
  if (message.includes('coach code')) return { fieldErrors: { coachCode: message }, formError: null }
  return { fieldErrors: {}, formError: message }
}

function CreateProfile({ onDone }: Props) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [coachCode, setCoachCode] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setFieldErrors({})
    setFormError(null)
    try {
      const result = await signUp({ name, email, phone, password, coachCode })
      setMessage(result)
    } catch (err) {
      const text = err instanceof Error ? err.message : 'Could not create the profile'
      const { fieldErrors: nextFieldErrors, formError: nextFormError } = fieldErrorFor(text)
      setFieldErrors(nextFieldErrors)
      setFormError(nextFormError)
    }
  }

  if (message) {
    return (
      <section>
        <h2>Create a profile</h2>
        <p>{message}</p>
        <button className="btn-secondary" onClick={onDone}>
          Back to sign in
        </button>
      </section>
    )
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <h2>Create a profile</h2>
      <label>
        Name
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      {fieldErrors.name && (
        <p role="alert" className="message message-error">
          {fieldErrors.name}
        </p>
      )}
      <label>
        Email address
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
      </label>
      {fieldErrors.email && (
        <p role="alert" className="message message-error">
          {fieldErrors.email}
        </p>
      )}
      <label>
        Phone number
        <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} required />
      </label>
      {fieldErrors.phone && (
        <p role="alert" className="message message-error">
          {fieldErrors.phone}
        </p>
      )}
      <label>
        Password
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
      </label>
      {fieldErrors.password && (
        <p role="alert" className="message message-error">
          {fieldErrors.password}
        </p>
      )}
      <label>
        Coach code (optional)
        <input type="text" value={coachCode} onChange={(e) => setCoachCode(e.target.value)} />
      </label>
      {fieldErrors.coachCode && (
        <p role="alert" className="message message-error">
          {fieldErrors.coachCode}
        </p>
      )}
      <div className="form-actions">
        <button type="submit" className="btn-primary">
          Create a profile
        </button>
        <button type="button" className="btn-secondary" onClick={onDone}>
          Cancel
        </button>
      </div>
      {formError && (
        <p role="alert" className="message message-error">
          {formError}
        </p>
      )}
    </form>
  )
}

export default CreateProfile
