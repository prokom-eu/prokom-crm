"use client";

import { useInfiniteQuery } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { useOwners } from "@/features/cases/hooks/useOwners";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { ManyField } from "@/features/forms/components/ManyField";
import { isRefused } from "@/features/forms/lib/advice";
import { readMany } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatWhen } from "@/shared/format";
import type { Line } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";
import { TextArea } from "@/shared/ui/TextArea";

import { addComment, fetchComments } from "../api";
import { TASKS_EDIT, TASKS_VIEW } from "../permissions";
import { texts } from "../texts";

const words = texts.comments;

/** Rozmowa zespołu o sprawie, od najnowszych. Klient jej nie widzi. */
export function Comments({ row }: { row: CaseRow }) {
  const { data: me } = useMe();
  const canSee = me?.permissions.includes(TASKS_VIEW) ?? false;
  const read = useInfiniteQuery({
    queryKey: queryKeys.caseComments(row.id),
    queryFn: ({ pageParam }) => fetchComments(row.id, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: ({ comments, has_more }) => (has_more ? comments.at(-1)?.id : undefined),
    enabled: canSee,
  });
  if (!canSee || isRefused(read.error)) return null;
  const comments = read.data?.pages.flatMap((page) => page.comments);
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <h2 className="text-heading font-bold">{words.title}</h2>
        {me?.permissions.includes(TASKS_EDIT) && <AddComment row={row} me={me.id} />}
      </div>
      {read.isPending && <Skeleton label={words.loading} lines={3} />}
      {read.isError && <LoadProblem question={read} />}
      {comments?.length === 0 && <p className="mt-1.5 text-ink-muted">{words.none}</p>}
      <ol>
        {comments?.map(({ id, author_name, created_at, text }) => (
          <li key={id} className="border-b border-hairline py-3 last:border-0">
            <p className="text-small text-ink-muted">
              <span className="font-name text-ink">{author_name}</span>,{" "}
              <time dateTime={created_at}>{formatWhen(created_at)}</time>
            </p>
            <p className="mt-1 whitespace-pre-line">{text}</p>
          </li>
        ))}
      </ol>
      {read.hasNextPage && (
        <Button
          tone="neutral"
          busy={read.isFetching}
          onClick={() => {
            void read.fetchNextPage();
          }}
        >
          {words.more}
        </Button>
      )}
    </Card>
  );
}

function AddComment({ row, me }: { row: CaseRow; me: string }) {
  return (
    <FormDialog
      title={words.open}
      submit={words.submit}
      done={words.done}
      refreshes={queryKeys.cases}
      item={row}
      trigger={
        <Button tone="quiet" size="inRow">
          {words.open}
        </Button>
      }
      save={(read, key, { id }) =>
        addComment(id, { text: read("text"), mentioned: readMany(read, "mentioned") }, key)
      }
    >
      {(_mistake, { line }) => (
        <>
          <TextArea label={words.label} name="text" maxLength={5000} required />
          <Mentioned line={line} me={me} />
        </>
      )}
    </FormDialog>
  );
}

/** Powiadomienie dostaje tylko ktoś, kto widzi sprawę. Komentarz zapisze się też bez tej listy. */
function Mentioned({ line, me }: { line: Line; me: string }) {
  const { data } = useOwners(line);
  const others = data?.filter(({ id }) => id !== me) ?? [];
  if (others.length === 0) return null;
  return (
    <ManyField
      label={words.notify}
      name="mentioned"
      options={others.map(({ id, name }) => ({ value: id, label: name }))}
      start={[]}
    />
  );
}
