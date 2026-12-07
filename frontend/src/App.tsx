import { Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Profile } from './api'
import { AccountPage, profileKey } from './AccountPage'
import { ComparePage } from './ComparePage'
import { WatchPage } from './WatchPage'
import { AuthPage } from './AuthPage'
import { Brand, ErrorMessage } from './ui'

function Landing({ profile }: { profile: Profile | null | undefined }) {
  return <section className="hero">
    <div>
      <h1>Short videos.<br /><em>Your interests.</em></h1>
      <p>Set up your ReelRank profile and choose the topics you want to discover.</p>
      {profile !== undefined && <Link className="button primary"
        to={profile ? '/profile' : '/register'}>{profile ? 'Your profile' : 'Get started'}</Link>}
    </div>
    <div className="hero-art" aria-hidden="true">
      <div className="reel"><span className="play" /></div>
    </div>
  </section>
}

export default function App() {
  const client = useQueryClient()
  const navigate = useNavigate()
  const profile = useQuery({ queryKey: profileKey, queryFn: api.getProfile })
  const user = profile.data ?? null
  const logout = useMutation({
    mutationFn: api.logout,
    onSuccess: () => {
      client.setQueryData(profileKey, null)
      navigate('/')
    },
  })

  function accountRoute(element: React.ReactNode) {
    if (profile.isPending) return <p role="status">Checking your session…</p>
    if (profile.isError) return <div>
      <ErrorMessage error={profile.error} />
      <button className="button secondary" onClick={() => void profile.refetch()}>Retry</button>
    </div>
    return element
  }

  return <>
    <header className="site-header">
      <Brand />
      <nav aria-label="Account">
        {user && <>
          <Link to="/watch">Watch</Link>
          <Link to="/compare">Compare</Link>
          <Link to="/profile">Profile</Link>
          <button className="button secondary" disabled={logout.isPending}
            onClick={() => logout.mutate()}>Log out</button>
        </>}
        {profile.data === null && <Link className="button secondary" to="/login">Log in</Link>}
      </nav>
    </header>
    <main>
      <ErrorMessage error={logout.error} />
      <Routes>
        <Route path="/" element={<>
          {user ? <Navigate to="/watch" replace /> : <Landing profile={profile.data} />}
          {profile.isError && <div>
            <ErrorMessage error={profile.error} />
            <button className="button secondary" onClick={() => void profile.refetch()}>Retry</button>
          </div>}
        </>} />
        <Route path="/compare" element={accountRoute(<ComparePage profile={user} />)} />
        <Route path="/watch" element={accountRoute(<WatchPage profile={user} />)} />
        <Route path="/login" element={accountRoute(<AuthPage key="login" mode="login" profile={user} />)} />
        <Route path="/register" element={accountRoute(<AuthPage key="register" mode="register" profile={user} />)} />
        <Route path="/onboarding" element={accountRoute(<AccountPage onboarding profile={user} />)} />
        <Route path="/profile" element={accountRoute(<AccountPage onboarding={false} profile={user} />)} />
        <Route path="*" element={<section className="form-panel">
          <h1>Page not found</h1><Link className="button secondary" to="/">Back to ReelRank</Link>
        </section>} />
      </Routes>
    </main>
  </>
}
