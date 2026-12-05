import { Link } from 'react-router-dom'

export function Brand() {
  return <Link className="brand" to="/">
    <span className="brand-icon" aria-hidden="true"><span /></span>
    ReelRank
  </Link>
}

export function ErrorMessage({ error }: { error: unknown }) {
  if (!error) return null
  return <p className="error" role="alert">
    {error instanceof Error ? error.message : 'Something went wrong. Try again.'}
  </p>
}
