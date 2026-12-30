import { Card } from "@/shared/ui/Card";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { Service } from "../api";
import { inLine, type LineChoice, lineChoices } from "../lib/priceList";
import { texts } from "../texts";
import { ServicesTable } from "./ServicesTable";

const { priceList } = texts;

interface Props {
  all: Service[];
  line: LineChoice;
  onFilter: (line: LineChoice) => void;
  showsCost: boolean;
  onLine: ((line: LineChoice) => void) | undefined;
}

export function Services({ all, line, onFilter, ...table }: Props) {
  const shown = inLine(all, line);
  const examples = all.filter((service) => service.is_example).length;
  const areAllExamples = examples === all.length;
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <ChoiceGroup
          label={priceList.filter}
          options={lineChoices(priceList.everyLine)}
          value={line}
          onChange={onFilter}
        />
        {examples > 0 && (
          <StatusBadge tone="warn">
            {areAllExamples ? priceList.allExamples : priceList.someExamples}
          </StatusBadge>
        )}
      </div>
      <p role="status" className="sr-only">
        {priceList.shown(shown.length)}
      </p>
      <Card>
        {shown.length > 0 ? (
          <ServicesTable
            services={shown}
            marksExamples={examples > 0 && !areAllExamples}
            {...table}
          />
        ) : (
          <p>{priceList.noneInLine}</p>
        )}
      </Card>
    </>
  );
}
