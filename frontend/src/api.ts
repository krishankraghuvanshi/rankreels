export interface Profile {
  id: string
  email: string
  display_name: string
  interests: string[]
}

export interface Short { id: string; title: string; creator: string; topics: string[] }

export type FeedProfile = 'personal' | 'comparison'
export type Action = 'save' | 'skip'
export interface Recommendation extends Short { score: number; reasons: string[] }
export interface Feed { recommendations: Recommendation[]; feedback: { short: Short; action: Action }[] }

export interface Interest {
  slug: string
  label: string
}

type ProfileInput = Pick<Profile, 'display_name' | 'interests'>
type Credentials = { email: string; password: string; display_name?: string }
type Tokens = { access_token: string }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

let accessToken: string | undefined

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  const response = await fetch('/api/v1' + path, { ...options, headers, cache: 'no-store' })
  if (!response.ok) {
    const body: { detail?: unknown } = await response.json().catch(() => ({}))
    const message = typeof body.detail === 'string'
      ? body.detail
      : response.status === 422
        ? 'Check the information you entered and try again.'
        : 'The request could not be completed.'
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? undefined as T : response.json()
}

// Serialize cookie writes across tabs where Web Locks is available.
let pendingAuth: Promise<unknown> = Promise.resolve()

async function withAuthLock<T>(action: () => Promise<T>): Promise<T> {
  if (navigator.locks) return await navigator.locks.request('reelrank-auth', action)
  const result = pendingAuth.then(action, action)
  pendingAuth = result
  return result
}

async function refresh() {
  try {
    const result = await request<Tokens>('/auth/refresh', { method: 'POST' })
    accessToken = result.access_token
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) accessToken = undefined
    throw error
  }
}

function unauthorized(error: unknown) {
  return error instanceof ApiError && error.status === 401
}

async function protectedRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const originalToken = accessToken
  if (originalToken) {
    try {
      return await request<T>(path, options)
    } catch (error) {
      if (!unauthorized(error)) throw error
    }
  }
  return withAuthLock(async () => {
    if (!accessToken || accessToken === originalToken) await refresh()
    return request<T>(path, options)
  })
}

export const api = {
  async getProfile() {
    try {
      return await protectedRequest<Profile>('/me')
    } catch (error) {
      if (unauthorized(error)) return null
      throw error
    }
  },
  authenticate(mode: 'login' | 'register', credentials: Credentials) {
    return withAuthLock(async () => {
      const result = await request<Tokens>('/auth/' + mode, {
        method: 'POST', body: JSON.stringify(credentials),
      })
      accessToken = result.access_token
      return request<Profile>('/me')
    })
  },
  logout() {
    return withAuthLock(async () => {
      await request<void>('/auth/logout', { method: 'POST' })
      accessToken = undefined
    })
  },
  feed: (profile: FeedProfile) => protectedRequest<Feed>('/feeds/' + profile),
  feedback: (profile: FeedProfile, id: string, action: Action | null) =>
    protectedRequest<Feed>(`/feeds/${profile}/feedback/${id}`, {
      method: 'PUT', body: JSON.stringify({ action }),
    }),
  shorts: () => request<Short[]>('/shorts'),
  getInterests: () => request<Interest[]>('/interests'),
  updateProfile: (input: ProfileInput) => protectedRequest<Profile>('/me', {
    method: 'PUT', body: JSON.stringify(input),
  }),
}
