import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BellOff } from "lucide-react";
import { type MouseEvent, useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatWhen } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { ListItem } from "@/shared/ui/ListItem";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { useToast } from "@/shared/ui/Toast";
import { useSettled } from "@/shared/useSettled";

import { markRead, type Message } from "../api";
import { useInbox } from "../hooks/useInbox";
import { addressOf } from "../lib/address";
import { texts } from "../texts";

const detailOf = ({ occurred_at, read_at }: Message) =>
  // Godzina przeczytania zdradza, że czytał ktoś inny (docs/16, S38).
  [formatWhen(occurred_at), read_at && texts.readAt(formatWhen(read_at))]
    .filter(Boolean)
    .join(", ");

export function Inbox({ onLeave }: { onLeave: () => void }) {
  const client = useQueryClient();
  const toast = useToast();
  const isMine = useSameReader();
  const { data, error, refetch, isPending, isFetching } = useInbox();
  const reading = useMutation({
    mutationFn: markRead,
    // Po widocznych przychodzą następne.
    onSuccess: () => client.invalidateQueries({ queryKey: queryKeys.inbox }),
  });
  const unread = (data?.items ?? []).filter((one) => !one.read_at).map(({ id }) => id);
  // why: lista podmieniona pod palcem nie może zniknąć, zanim ktoś ją zobaczy.
  const isSteady = useSettled(unread.join()) === unread.join();
  if (isPending || !isMine) return <Skeleton label={texts.loading} lines={3} />;
  const open = (one: Message, { ctrlKey, metaKey, shiftKey }: MouseEvent) => {
    if (!one.read_at) reading.mutate([one.id]);
    // Karta, na której osoba już jest, ma pokazać to, o czym mówi wiadomość.
    void client.invalidateQueries({ queryKey: queryKeys.cases });
    void client.invalidateQueries({ queryKey: queryKeys.customers });
    if (!ctrlKey && !metaKey && !shiftKey) onLeave();
  };
  return (
    <>
      <ErrorNote error={error ?? reading.error} />
      {error && (
        <Button tone="neutral" busy={isFetching} onClick={() => void refetch()}>
          {texts.retry}
        </Button>
      )}
      {data?.items.length === 0 && <StateMessage icon={BellOff} {...texts.empty} />}
      <ul>
        {data?.items.map((one) => (
          <ListItem
            key={one.id}
            title={one.text}
            detail={detailOf(one)}
            href={addressOf(one)}
            onLeave={(event) => {
              open(one, event);
            }}
            aside={!one.read_at && <StatusBadge tone="neutral">{texts.fresh}</StatusBadge>}
          />
        ))}
      </ul>
      {unread.length > 0 && (
        <Button
          tone="neutral"
          busy={reading.isPending || isFetching || !isSteady}
          onClick={() => {
            reading.mutate(unread, {
              onSuccess: () => {
                toast.show(texts.marked);
              },
            });
          }}
        >
          {texts.markRead}
        </Button>
      )}
    </>
  );
}

/**
 * Czy skrzynkę czyta wciąż ta sama osoba. W drugim oknie mógł się zalogować ktoś inny, więc otwarcie
 * listy pyta też o osobę, a ramę wczytuje wtedy od nowa `useSamePerson`.
 */
function useSameReader() {
  const { data: me, isFetching } = useMe();
  const [reader] = useState(me?.id);
  return !isFetching && (reader === undefined || reader === me?.id);
}
