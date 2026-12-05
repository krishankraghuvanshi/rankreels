import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Navigate, useNavigate } from 'react-router-dom'
import { api, ApiError, type Profile } from './api'
import { ErrorMessage } from './ui'

export const profileKey = ['profile'] as const

export function AccountPage({ onboarding, profile }: { onboarding: boolean; profile: Profile | null }) {
  if (!profile) return <Navigate to="/login" replace />
  return <ProfileForm key={profile.id} onboarding={onboarding} profile={profile} />
}

function ProfileForm({ onboarding, profile }: { onboarding: boolean; profile: Profile }) {
  const [selected, setSelected] = useState(profile.interests)
  const [name, setName] = useState(profile.display_name)
  const navigate = useNavigate()
  const client = useQueryClient()
  const options = useQuery({ queryKey: ['interests'], queryFn: api.getInterests })
  const save = useMutation({
    mutationFn: api.updateProfile,
    onSuccess: (updated) => {
      client.setQueryData(profileKey, updated)
      if (onboarding) navigate('/watch', { replace: true })
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 401) client.setQueryData(profileKey, null)
    },
  })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    save.mutate({ display_name: name.trim(), interests: selected })
  }

  return <section className="form-panel">
    <h1>{onboarding ? 'Make it yours' : 'Your profile'}</h1>
    <p className="intro">{onboarding
      ? 'Choose what you’d like to see. You can change your interests anytime.'
      : profile.email}</p>
    <form onSubmit={submit}>
      {!onboarding && <label>Display name
        <input autoComplete="nickname" required maxLength={80} value={name}
          onChange={(event) => { setName(event.target.value); save.reset() }} />
      </label>}
      <fieldset>
        <legend>Interests</legend>
        {options.isPending && <p role="status">Loading interests…</p>}
        <ErrorMessage error={options.error} />
        {options.isError && <button type="button" className="button secondary"
          onClick={() => void options.refetch()}>Retry</button>}
        <div className="chips">
          {options.data?.map(({ slug, label }) => <label key={slug} className="chip">
            <input type="checkbox" checked={selected.includes(slug)} onChange={(event) => {
              save.reset()
              const { checked } = event.currentTarget
              setSelected((previous) => checked
                ? [...previous, slug] : previous.filter((item) => item !== slug))
            }} />
            <span>{label}</span>
          </label>)}
        </div>
      </fieldset>
      <ErrorMessage error={save.error} />
      {save.isSuccess && !onboarding && <p className="success" role="status">Profile saved.</p>}
      <button className="button primary" disabled={save.isPending || !options.data || !name.trim()}>
        {save.isPending ? 'Saving…' : onboarding ? 'Save interests' : 'Save changes'}
      </button>
    </form>
  </section>
}
