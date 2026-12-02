import { useEffect, useState } from 'react'
import { fetchMe, signOut, type SignInResult } from './api'
import SignIn from './components/SignIn'
import MainMenu from './components/MainMenu'
import ClubFinances from './components/ClubFinances'
import CreateProfile from './components/CreateProfile'
import ConfirmProfile from './components/ConfirmProfile'

function App() {
  const [session, setSession] = useState<SignInResult | null | undefined>(undefined)
  const [creatingProfile, setCreatingProfile] = useState(false)

  useEffect(() => {
    fetchMe()
      .then(setSession)
      .catch(() => setSession(null))
  }, [])

  async function handleSignOut() {
    await signOut()
    setSession(null)
  }

  if (window.location.pathname === '/confirm') {
    return (
      <main className="app-shell">
        <div className="auth-shell">
          <div className="card">
            <h1>Volleyball Club</h1>
            <ConfirmProfile />
          </div>
        </div>
      </main>
    )
  }

  if (session === undefined) {
    return (
      <main className="app-shell">
        <div className="auth-shell">
          <div className="card">
            <h1>Volleyball Club</h1>
          </div>
        </div>
      </main>
    )
  }

  if (session === null) {
    return (
      <main className="app-shell">
        <div className="auth-shell">
          <div className="card">
            <h1>Volleyball Club</h1>
            {creatingProfile ? (
              <CreateProfile onDone={() => setCreatingProfile(false)} />
            ) : (
              <SignIn onSignedIn={setSession} onCreateProfile={() => setCreatingProfile(true)} />
            )}
          </div>
        </div>
      </main>
    )
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <h1>Volleyball Club</h1>
        <div className="topbar-user">
          <strong>{session.role}</strong>
          <button className="btn-secondary" onClick={handleSignOut}>
            Sign out
          </button>
        </div>
      </header>
      <div className="content">
        {session.landing === 'club_finances' ? <ClubFinances /> : <MainMenu role={session.role} />}
      </div>
    </main>
  )
}

export default App
