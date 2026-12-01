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
      <main>
        <h1>CM club</h1>
        <ConfirmProfile />
      </main>
    )
  }

  return (
    <main>
      <h1>CM club</h1>
      {session === undefined ? null : session === null ? (
        creatingProfile ? (
          <CreateProfile onDone={() => setCreatingProfile(false)} />
        ) : (
          <SignIn onSignedIn={setSession} onCreateProfile={() => setCreatingProfile(true)} />
        )
      ) : session.landing === 'club_finances' ? (
        <ClubFinances onSignOut={handleSignOut} />
      ) : (
        <MainMenu role={session.role} onSignOut={handleSignOut} />
      )}
    </main>
  )
}

export default App
