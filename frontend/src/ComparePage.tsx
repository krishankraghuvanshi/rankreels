import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Navigate } from 'react-router-dom'
import { api, type Feed, type Profile, type Short } from './api'
import { useFeed } from './useFeed'
import { ErrorMessage } from './ui'

export function ComparePage({profile}: {profile: Profile | null}) {
  return profile ? <Comparison key={profile.id} user={profile} /> : <Navigate to="/login" replace />
}

function Comparison({user}: {user: Profile}) {
  const left = useFeed(user, 'personal')
  const right = useFeed(user, 'comparison')
  const catalog = useQuery({queryKey:['shorts'], queryFn:api.shorts})
  const [selected, setSelected] = useState('')
  const sample = catalog.data?.find(item => item.id === selected) ?? catalog.data?.[0]
  return <section className="comparison">
    <h1>Compare feeds</h1>
    <p className="intro">Both profiles use your selected interests. Save a Short on one side and skip it on the other to see how the rankings change.</p>
    <label className="sample-picker">Choose a Short to try
      <select value={sample?.id ?? ''} onChange={event => setSelected(event.target.value)}>
        {catalog.data?.map(item => <option key={item.id} value={item.id}>{item.creator} · {item.title}</option>)}
      </select>
    </label>
    {catalog.isError && <button onClick={() => void catalog.refetch()}>Retry loading catalog</button>}
    <div className="compare-grid">
      <Column name={user.display_name + ' · Watch'} state={left} other={right.query.data} sample={sample} />
      <Column name="Comparison profile" state={right} other={left.query.data} sample={sample} />
    </div>
  </section>
}

function Column({name,state,other,sample}: {
  name:string; state:ReturnType<typeof useFeed>; other?:Feed; sample?:Short
}) {
  const {query,change} = state
  const feed = query.data
  const decision = feed?.feedback.find(row => row.short.id === sample?.id)
  return <section className="rank-column">
    <h2>{name}</h2>
    {query.isError && <button onClick={() => void query.refetch()}>Retry loading profile</button>}
    {!feed && query.isPending && <p role="status">Loading rankings…</p>}
    {feed && <>
      <p className="hint">{feed.feedback.filter(row => row.action === 'save').length} saves · {feed.feedback.filter(row => row.action === 'skip').length} skips</p>
      {sample && <div className="feed-actions">
        {(['save','skip'] as const).map(action => <button key={action} className="button secondary"
          aria-pressed={decision?.action === action} disabled={change.isPending}
          onClick={() => change.mutate({id:sample.id,action})}>{action === 'save' ? 'Save' : 'Skip'}</button>)}
        {decision && <button disabled={change.isPending} onClick={() => change.mutate({id:sample.id,action:null})}>Undo</button>}
      </div>}
      <ErrorMessage error={change.error} />
      <ol aria-label={'Top recommendations for ' + name} aria-live="polite">
        {feed.recommendations.slice(0,5).map((item,index) => {
          const otherIndex = other?.recommendations.findIndex(candidate => candidate.id === item.id)
          return <li key={item.id}>
            <div className="rank-meta"><span>#{index+1} · {item.creator}</span><strong>{item.score} pts</strong></div>
            <a href={'https://www.youtube.com/shorts/'+item.id} target="_blank" rel="noreferrer">{item.title}</a>
            <p>{item.reasons.join(' / ')}</p>
            {otherIndex !== undefined && <small>{otherIndex < 0 ? 'Already saved or skipped on the other side' : 'Other profile: #' + (otherIndex+1)}</small>}
          </li>
        })}
      </ol>
      {!feed.recommendations.length && <p>All Shorts reviewed. Undo a decision to bring one back.</p>}
    </>}
  </section>
}
