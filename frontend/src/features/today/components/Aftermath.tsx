import { CircleCheck } from "lucide-react";

import { caseAddress } from "@/features/cases/lib/cases";
import { Card } from "@/shared/ui/Card";
import { ListItem } from "@/shared/ui/ListItem";

import type { Day } from "../api";
import { texts } from "../texts";

const { leftAlone } = texts;

export const DoneToday = ({ done }: Pick<Day, "done">) =>
  done.length > 0 && (
    <Card>
      <h2 className="text-heading font-bold">{texts.done}</h2>
      <ul aria-label={texts.done}>
        {done.map(({ id, title, case_id }) => (
          <ListItem
            key={id}
            icon={CircleCheck}
            title={title}
            {...(case_id && { href: caseAddress(case_id) })}
          />
        ))}
      </ul>
    </Card>
  );

/** Dla właściciela: sprawy, o których nikt inny się nie dowie. */
export const LeftAlone = ({ cases }: { cases: Day["left_alone"] }) =>
  cases.length > 0 && (
    <Card>
      <h2 className="text-heading font-bold">{leftAlone.title}</h2>
      <p className="mt-1 text-ink-muted">{leftAlone.text}</p>
      <ul aria-label={leftAlone.title}>
        {cases.map((one) => (
          <ListItem
            key={one.case.id}
            title={one.case.title}
            detail={leftAlone.owner(one.owner_name)}
            href={caseAddress(one.case.id)}
          />
        ))}
      </ul>
    </Card>
  );
