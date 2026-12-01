import { useState, type FormEvent } from 'react'
import { lowerFunds } from '../api'

type Props = { funds: number; onExit: (newFunds?: number) => void }

function LowerFunds({ funds, onExit }: Props) {
  const [amount, setAmount] = useState('')
  const [note, setNote] = useState('')
  const [currentFunds, setCurrentFunds] = useState(funds)
  const [message, setMessage] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setMessage(null)
    try {
      const result = await lowerFunds(amount, note, currentFunds)
      if (result.withdrawn) {
        onExit(result.funds)
        return
      }
      setCurrentFunds(result.funds)
      setMessage(result.message)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not lower the funds')
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2>Lower Funds</h2>
      <p>Funds: {currentFunds.toFixed(2)}</p>
      <label>
        Amount
        <input
          type="number"
          step="0.01"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          required
        />
      </label>
      <label>
        Note
        <input type="text" value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      <button type="submit">Lower Funds</button>
      <button type="button" onClick={() => onExit()}>
        Exit
      </button>
      {message && <p role="alert">{message}</p>}
    </form>
  )
}

export default LowerFunds
