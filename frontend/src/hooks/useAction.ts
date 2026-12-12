import { useMutation, useQueryClient } from "@tanstack/react-query";

/** Une mutation qui rafraîchit toutes les requêtes une fois réussie. */
export function useAction<T>(fn: (data: T) => Promise<unknown>) {
  const queryClient = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => queryClient.invalidateQueries() });
}
