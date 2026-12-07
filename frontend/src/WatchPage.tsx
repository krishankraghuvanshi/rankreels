import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import type { Profile } from './api'
import { useFeed } from './useFeed'
import { ErrorMessage } from './ui'

export function WatchPage({ profile }: { profile: Profile | null }) {
  return profile ? <Player key={profile.id} user={profile} /> : <Navigate to="/login" replace />
}

function Player({user}: {user: Profile}) {
  const { query, change } = useFeed(user, 'personal')
  const [position, setPosition] = useState(0)
  const feed = query.data
  if (!feed) return query.isError ? <button onClick={() => void query.refetch()}>Retry loading feed</button> : <p role="status">Loading Shorts…</p>
  const items = feed.recommendations
  const index = position % (items.length || 1)
  const short = items[index]
  return <section className="watch" aria-label="Shorts feed">
    {short ? <>
      <iframe key={short.id} title={short.title + ' on YouTube'}
        src={'https://www.youtube-nocookie.com/embed/' + short.id + '?playsinline=1&autoplay=1&mute=1'}
        referrerPolicy="strict-origin-when-cross-origin" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
      <p className="hint">{short.creator}</p>
      <h1>{short.title}</h1>
      <a className="source" href={'https://www.youtube.com/shorts/' + short.id} target="_blank" rel="noopener noreferrer">Open on YouTube ↗</a>
      <div className="feed-actions">
        {(['save','skip'] as const).map(action => <button key={action} className={'button ' + (action === 'save' ? 'primary' : 'secondary')}
          disabled={change.isPending} onClick={() => change.mutate({id: short.id, action}, {onSuccess: () => setPosition(0)})}>{action === 'save' ? 'Save' : 'Skip'}</button>)}
        <button className="button secondary" disabled={change.isPending} onClick={() => setPosition(index + 1)}>Browse next</button>
      </div>
      <details><summary>Why this Short?</summary><p>Score {short.score}</p>{short.reasons.map(reason => <p key={reason}>{reason}</p>)}</details>
    </> : <h1>You’ve reached the end. Undo feedback to revisit a Short.</h1>}
    <ErrorMessage error={change.error} />
    <details><summary>Saved and skipped ({feed.feedback.length})</summary>
      {feed.feedback.map(({short, action}) => <div className="decision" key={short.id}><a href={'https://www.youtube.com/shorts/'+short.id} target="_blank" rel="noreferrer">{short.title}</a>
        <small>{action === 'save' ? 'Saved' : 'Skipped'}</small> <button disabled={change.isPending} onClick={() => change.mutate({id:short.id,action:null})}>Undo</button></div>)}
    </details>
  </section>
}
