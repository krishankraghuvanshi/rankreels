import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import type { Profile } from './api'

const shorts = [
  { id: 'YiG1RUTVABE', title: 'Double barrel high five', creator: 'GoPro', topics: ['sports', 'fitness'] },
  { id: 'QOEaDNMfugU', title: 'Giant corn dogs in Seoul', creator: 'seagull food', topics: ['travel'] },
  { id: 'VhX0YpqeuiU', title: 'Downhill through Stuttgart', creator: 'Red Bull Deutschland Shorts', topics: ['sports', 'gaming'] },
  { id: 'kchr9yuuNi0', title: 'Red panda spotting', creator: 'RJB Wildlife', topics: ['travel'] },
]

export function WatchPage({ profile }: { profile: Profile | null }) {
  const [index, setIndex] = useState(0)
  if (!profile) return <Navigate to="/login" replace />
  const matches = (short: typeof shorts[number]) => Number(short.topics.some(topic => profile.interests.includes(topic)))
  const ordered = [...shorts].sort((a, b) => matches(b) - matches(a))
  const short = ordered[index]

  function move(offset: number) {
    setIndex(current => (current + offset + shorts.length) % shorts.length)
  }

  return <section className="watch" aria-label="Shorts feed">
    <iframe key={short.id} title={short.title + ' on YouTube'}
      src={'https://www.youtube-nocookie.com/embed/' + short.id + '?playsinline=1&autoplay=1&mute=1'}
      referrerPolicy="strict-origin-when-cross-origin"
      allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
    <div className="watch-footer">
      <div aria-live="polite">
        <p className="hint">{short.creator}</p>
        <h1>{short.title}</h1>
        <a className="source" href={'https://www.youtube.com/shorts/' + short.id}
          target="_blank" rel="noopener noreferrer">Open on YouTube ↗</a>
      </div>
      <div className="watch-controls">
        <button className="button secondary" aria-label="Previous Short" onClick={() => move(-1)}>↑</button>
        <button className="button primary" aria-label="Next Short" onClick={() => move(1)}>↓</button>
      </div>
    </div>
  </section>
}
