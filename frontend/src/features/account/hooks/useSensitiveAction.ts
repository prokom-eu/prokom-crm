import { useMutation } from "@tanstack/react-query";

import {
  ConfirmationCancelled,
  useConfirmed,
} from "@/features/auth/components/ConfirmationProvider";

/** Czynność, przed którą API może poprosić o potwierdzenie osoby. Rezygnacja nie jest błędem. */
export function useSensitiveAction<Result, Input = void>(
  action: (input: Input) => Promise<Result>,
  onSuccess?: (result: Result) => unknown,
) {
  const confirmed = useConfirmed();
  const { error, ...mutation } = useMutation({
    mutationFn: (input: Input) => confirmed(() => action(input)),
    ...(onSuccess ? { onSuccess } : {}),
  });
  return { ...mutation, error: error instanceof ConfirmationCancelled ? null : error };
}
