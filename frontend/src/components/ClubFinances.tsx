import { useEffect, useState } from 'react'
import { fetchFunds, fetchMemberBalances, type MemberBalance } from '../api'
import MemberBalances from './MemberBalances'
import LowerFunds from './LowerFunds'
import NotifyMembers from './NotifyMembers'
import SessionsNotPaid from './SessionsNotPaid'

type Props = { onSignOut: () => void }
type View = 'main' | 'balances' | 'lower' | 'warnings' | 'notify'

const NO_MEMBERS_FALLBACK_MESSAGE = 'There are no members yet'

function ClubFinances({ onSignOut }: Props) {
  const [funds, setFunds] = useState<number | null>(null)
  const [view, setView] = useState<View>('main')
  const [balances, setBalances] = useState<MemberBalance[]>([])
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchFunds()
      .then(setFunds)
      .catch((err) => setError(err instanceof Error ? err.message : 'Could not load funds'))
  }, [])

  async function handleMemberBalances() {
    setMessage(null)
    try {
      const result = await fetchMemberBalances()
      if (result.balances.length === 0) {
        setMessage(result.message ?? NO_MEMBERS_FALLBACK_MESSAGE)
      } else {
        setBalances(result.balances)
        setView('balances')
      }
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not load member balances')
    }
  }

  function backToMain(newFunds?: number) {
    if (newFunds !== undefined) setFunds(newFunds)
    setView('main')
  }

  if (view === 'balances') {
    return <MemberBalances balances={balances} onExit={() => backToMain()} />
  }

  if (view === 'lower' && funds !== null) {
    return <LowerFunds funds={funds} onExit={backToMain} />
  }

  if (view === 'warnings') {
    return <SessionsNotPaid onDone={() => backToMain()} />
  }

  if (view === 'notify') {
    return <NotifyMembers role="treasurer" onDone={() => backToMain()} />
  }

  return (
    <section>
      <h2>Club Finances</h2>
      {error && <p role="alert">{error}</p>}
      {funds !== null && <p>Funds: {funds.toFixed(2)}</p>}
      <button onClick={handleMemberBalances}>Member Balances</button>
      <button onClick={() => setView('lower')}>Lower Funds</button>
      {message && <p>{message}</p>}
      <button onClick={() => setView('warnings')}>
        Send email warnings about sessions unpaid for
      </button>
      <button onClick={() => setView('notify')}>Notify Members</button>
      <button onClick={onSignOut}>Sign out</button>
    </section>
  )
}

export default ClubFinances
