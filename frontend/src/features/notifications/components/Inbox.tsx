import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BellOff } from "lucide-react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatWhen } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { ListItem } from "@/shared/ui/ListItem";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { markRead } from "../api";
import { useInbox } from "../hooks/useInbox";
import { addressOf } from "../lib/address";
import { texts } from "../texts";

export function Inbox({ onLeave }: { onLeave: () => void }) {
  const client = useQueryClient();
  const { data, error, refetch, isPending, isFetching } = useInbox();
  const reading = useMutation({
    mutationFn: markRead,
    // Po widocznych przychodzą następne.
    onSuccess: () => client.invalidateQueries({ queryKey: queryKeys.inbox }),
  });
  if (isPending) return <Skeleton label={texts.loading} lines={3} />;
  if (!data) {
    return (
      <>
        <ErrorNote error={error} />
        <Button tone="neutral" busy={isFetching} onClick={() => void refetch()}>
          {texts.retry}
        </Button>
      </>
    );
  }
  if (data.items.length === 0) return <StateMessage icon={BellOff} {...texts.empty} />;
  const unread = data.items.filter((one) => !one.read_at).map(({ id }) => id);
  return (
    <>
      <ul>
        {data.items.map((one) => (
          <ListItem
            key={one.id}
            title={one.text}
            detail={formatWhen(one.occurred_at)}
            href={addressOf(one)}
            onLeave={() => {
              if (!one.read_at) reading.mutate([one.id]);
              onLeave();
            }}
            aside={!one.read_at && <StatusBadge tone="neutral">{texts.fresh}</StatusBadge>}
          />
        ))}
      </ul>
      <ErrorNote error={reading.error} />
      {unread.length > 0 && (
        <Button
          tone="neutral"
          busy={reading.isPending}
          onClick={() => {
            reading.mutate(unread);
          }}
        >
          {texts.markRead}
        </Button>
      )}
    </>
  );
}
