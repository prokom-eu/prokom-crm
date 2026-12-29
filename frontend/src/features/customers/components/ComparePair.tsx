import { useMutation, useQueries, useQueryClient } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { adviceFromServer, isOutdated, isRefused } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

import { type Customer, dismissPair, type DuplicatePair, fetchCustomer, mergeInto } from "../api";
import { duplicateTexts as texts } from "../duplicateTexts";
import { type Picked, takenOf } from "../lib/duplicates";
import { CompareTable } from "./CompareTable";
import { reasonsOf } from "./PairQueue";

interface Props {
  pair: DuplicatePair;
  onLater: () => void;
}

/** Obie karty obok siebie i trzy decyzje: ta sama, osobna, później. */
export function ComparePair({ pair, onLater }: Props) {
  const [first, second] = useQueries({
    queries: [pair.first, pair.second].map(({ id }) => ({
      queryKey: queryKeys.customer(id),
      queryFn: () => fetchCustomer(id),
    })),
  });
  const broken = [first, second].find((card) => card?.isError);
  return (
    <Card>
      <h2 className="text-heading font-bold">{texts.heading}</h2>
      <p className="mt-1.5 mb-4 text-ink-muted">{texts.reasons(reasonsOf(pair))}</p>
      {broken && <LoadProblem question={broken} />}
      {/* Karta, której już nie wolno zobaczyć, nie zostaje na ekranie z pamięci. */}
      {first?.data && second?.data && !isRefused(broken?.error) ? (
        <Decision pair={pair} first={first.data} second={second.data} onLater={onLater} />
      ) : (
        !broken && <Skeleton label={texts.loading} lines={5} />
      )}
    </Card>
  );
}

function Decision({ pair, first, second, onLater }: Props & Record<"first" | "second", Customer>) {
  const client = useQueryClient();
  const toast = useToast();
  const { keyOf } = useRequestKey();
  // why: karty odświeżają się pod spodem. Pamiętamy tylko wybór człowieka, a resztę liczymy
  // z tego, co widać, żeby nie zastąpić wartości, którą ktoś właśnie wpisał.
  const [picked, setPicked] = useState<Picked>({});
  const taken = takenOf(first, second, picked);
  const settle = (done: string) => async () => {
    await client.invalidateQueries({ queryKey: queryKeys.customers });
    toast.show(done);
  };
  const onError = async (problem: Error) => {
    if (!isOutdated(problem)) return;
    toast.show(adviceFromServer(problem));
    await client.invalidateQueries({ queryKey: queryKeys.customers });
  };
  const merge = useMutation({
    mutationFn: () => mergeInto(second.id, { target_id: first.id, taken }, keyOf(taken.join())),
    onSuccess: settle(texts.merged),
    onError,
  });
  const dismiss = useMutation({
    mutationFn: () => dismissPair(pair.id),
    onSuccess: settle(texts.dismissed),
    onError,
  });
  const isBusy = merge.isPending || dismiss.isPending;
  return (
    <>
      <CompareTable
        first={first}
        second={second}
        taken={taken}
        onPick={(field, card) => {
          setPicked((before) => ({ ...before, [field]: card }));
        }}
      />
      <div className="mt-5 flex flex-col gap-3">
        <ErrorNote error={merge.error ?? dismiss.error} advice={adviceFromServer} />
        <div className="flex flex-wrap gap-2.5">
          <Button
            busy={isBusy}
            onClick={() => {
              dismiss.reset();
              merge.mutate();
            }}
          >
            <Check aria-hidden className="size-4.5" />
            {texts.same}
          </Button>
          <Button
            tone="neutral"
            busy={isBusy}
            onClick={() => {
              merge.reset();
              dismiss.mutate();
            }}
          >
            {texts.separate}
          </Button>
          <Button tone="quiet" busy={isBusy} onClick={onLater}>
            {texts.later}
          </Button>
        </div>
      </div>
    </>
  );
}
