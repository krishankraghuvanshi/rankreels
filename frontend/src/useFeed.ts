import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Action, type FeedProfile, type Profile } from './api'

export function useFeed(user: Profile, profile: FeedProfile) {
  const client = useQueryClient()
  const key = ['feed', user.id, profile, ...user.interests]
  const query = useQuery({ queryKey: key, queryFn: () => api.feed(profile), staleTime: 0 })
  const change = useMutation({
    mutationFn: ({ id, action }: { id: string; action: Action | null }) => api.feedback(profile, id, action),
    onSuccess: async (feed) => {
      await client.cancelQueries({queryKey: key, exact: true})
      client.setQueryData(key, feed)
    },
  })
  return { query, change }
}
