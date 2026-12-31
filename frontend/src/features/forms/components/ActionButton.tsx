import { type QueryKey, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ComponentProps } from "react";

import { Button } from "@/shared/ui/Button";
import { useToast } from "@/shared/ui/Toast";

import { adviceFromServer, isOutdated } from "../lib/advice";

interface Props extends Pick<
  ComponentProps<typeof Button>,
  "tone" | "size" | "className" | "aria-label"
> {
  act: () => Promise<unknown>;
  /** Co powiedzieć po udanej czynności, gdy sam ekran tego nie pokaże. */
  done?: string;
  refreshes: QueryKey;
  advice?: (error: Error) => string;
  children: string;
}

/** Czynność na jedno kliknięcie: zrób, odśwież i powiedz, co się stało. */
export function ActionButton(props: Props) {
  const { act, done, refreshes, advice = adviceFromServer, ...button } = props;
  const client = useQueryClient();
  const toast = useToast();
  const refresh = () => client.invalidateQueries({ queryKey: refreshes });
  const { mutate, isPending } = useMutation({
    mutationKey: [...refreshes, "act"],
    mutationFn: act,
    onSuccess: async () => {
      await refresh();
      if (done) toast.show(done);
    },
    onError: (error) => {
      toast.show(advice(error));
      if (isOutdated(error)) void refresh();
    },
  });
  return (
    <Button
      {...button}
      busy={isPending}
      onClick={() => {
        mutate();
      }}
    />
  );
}
