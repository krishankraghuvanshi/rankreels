import { type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, Navigate } from 'react-router-dom'
import { api, type Profile } from './api'
import { profileKey } from './AccountPage'
import { ErrorMessage } from './ui'

export function AuthPage({ mode, profile }: { mode: 'login' | 'register'; profile: Profile | null }) {
  const register = mode === 'register'
  const client = useQueryClient()
  const authenticate = useMutation({
    mutationFn: (form: FormData) => api.authenticate(mode, {
      email: String(form.get('email')).trim(),
      password: String(form.get('password')),
      ...(register ? { display_name: String(form.get('display_name')).trim() } : {}),
    }),
    onSuccess: (user) => {
      client.setQueryData(profileKey, user)
    },
  })

  if (profile && !authenticate.isPending) {
    return <Navigate to={register && authenticate.isSuccess ? '/onboarding' : '/watch'} replace />
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    authenticate.mutate(new FormData(event.currentTarget))
  }

  return <section className="form-panel">
    <h1>{register ? 'Create an account' : 'Welcome back'}</h1>
    <form onSubmit={submit} onChange={() => { if (authenticate.isError) authenticate.reset() }}>
      {register && <label>Display name
        <input name="display_name" autoComplete="nickname" required maxLength={80} />
      </label>}
      <label>Email
        <input name="email" type="email" required maxLength={254} autoComplete="email" />
      </label>
      <label>Password
        <input name="password" type="password" required maxLength={128}
          minLength={register ? 12 : 1} aria-describedby={register ? 'password-hint' : undefined}
          autoComplete={register ? 'new-password' : 'current-password'} />
      </label>
      {register && <p id="password-hint" className="hint">Use at least 12 characters.</p>}
      <ErrorMessage error={authenticate.error} />
      <button className="button primary" disabled={authenticate.isPending}>
        {authenticate.isPending ? 'Please wait…' : register ? 'Create account' : 'Log in'}
      </button>
    </form>
    <p className="hint mt-6">{register ? 'Already have an account? ' : 'New to ReelRank? '}
      <Link to={register ? '/login' : '/register'}>{register ? 'Log in' : 'Create an account'}</Link>
    </p>
  </section>
}
