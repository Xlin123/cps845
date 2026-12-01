import { useEffect, useState } from 'react'
import { fetchFunds, fetchMemberBalances, type MemberBalance } from '../api'
import MemberBalances from './MemberBalances'
import LowerFunds from './LowerFunds'
import NotifyMembers from './NotifyMembers'
import SessionsNotPaid from './SessionsNotPaid'

type View = 'main' | 'balances' | 'lower' | 'warnings' | 'notify'

const NO_MEMBERS_FALLBACK_MESSAGE = 'There are no members yet'

function ClubFinances() {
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
      {error && (
        <p role="alert" className="message message-error">
          {error}
        </p>
      )}
      {funds !== null && <p>Funds: {funds.toFixed(2)}</p>}
      <div className="menu-grid">
        <button className="menu-card" onClick={handleMemberBalances}>
          <span className="menu-card-title">Member Balances</span>
          <p className="menu-card-description" aria-hidden="true">
            See each member&apos;s balance.
          </p>
        </button>
        <button className="menu-card" onClick={() => setView('lower')}>
          <span className="menu-card-title">Lower Funds</span>
          <p className="menu-card-description" aria-hidden="true">
            Spend from the club&apos;s funds.
          </p>
        </button>
        <button className="menu-card" onClick={() => setView('warnings')}>
          <span className="menu-card-title">Send email warnings about sessions unpaid for</span>
        </button>
        <button className="menu-card" onClick={() => setView('notify')}>
          <span className="menu-card-title">Notify Members</span>
          <p className="menu-card-description" aria-hidden="true">
            Send queued session and payment notices to members.
          </p>
        </button>
      </div>
      {message && (
        <p role="alert" className="message message-error">
          {message}
        </p>
      )}
    </section>
  )
}

export default ClubFinances
