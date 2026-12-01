import type { MemberBalance } from '../api'

type Props = { balances: MemberBalance[]; onExit: () => void }

function MemberBalances({ balances, onExit }: Props) {
  return (
    <section>
      <h2>Member Balances</h2>
      <ul>
        {balances.map((b) => (
          <li key={b.name}>
            {b.name} owing {b.owed.toFixed(2)}
          </li>
        ))}
      </ul>
      <button onClick={onExit}>Exit</button>
    </section>
  )
}

export default MemberBalances
