import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BellOff } from "lucide-react";
import type { MouseEvent } from "react";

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
import { useOwnInbox } from "../hooks/useOwnInbox";
import { addressOf } from "../lib/address";
import { texts } from "../texts";

/** Dłużej niż podwójne kliknięcie. */
const LOOK_MS = 1000;

const detailOf = ({ occurred_at, read_at }: Message) =>
  // Godzina przeczytania zdradza, że czytał ktoś inny (docs/16, S38).
  [formatWhen(occurred_at), read_at && texts.readAt(formatWhen(read_at))]
    .filter(Boolean)
    .join(", ");

export function Inbox({ onLeave }: { onLeave: () => void }) {
  const client = useQueryClient();
  const toast = useToast();
  const { messages, error, isChecking, isFetching, refresh } = useOwnInbox();
  const reading = useMutation({
    mutationFn: markRead,
    // Po widocznych przychodzą następne.
    onSuccess: refresh,
  });
  const unread = (messages ?? []).filter((one) => !one.read_at).map(({ id }) => id);
  // why: lista podmieniona pod palcem nie może zniknąć, zanim ktoś ją zobaczy.
  const isSteady = useSettled(unread.join(), LOOK_MS) === unread.join();
  if (isChecking) return <Skeleton label={texts.loading} lines={3} />;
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
        <Button tone="neutral" busy={isFetching} onClick={() => void refresh()}>
          {texts.retry}
        </Button>
      )}
      {!error && messages?.length === 0 && <StateMessage icon={BellOff} {...texts.empty} />}
      <ul>
        {messages?.map((one) => (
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
