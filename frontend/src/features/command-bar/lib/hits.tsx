import { FolderOpen, NotebookPen, UserRound } from "lucide-react";

import { caseAddress } from "@/features/cases/lib/cases";
import { customerAddress } from "@/features/customers/lib/customers";

import type { Hit } from "../api";
import type { Entry } from "./find";

const LOOK = { "aria-hidden": true, className: "size-5" } as const;
const KINDS = {
  customer: { group: "customers", icon: <UserRound {...LOOK} />, address: customerAddress },
  case: { group: "cases", icon: <FolderOpen {...LOOK} />, address: caseAddress },
  draft: {
    group: "drafts",
    icon: <NotebookPen {...LOOK} />,
    address: (id: string) => `/szybko?szkic=${id}`,
  },
} as const;
const isKnown = (kind: string): kind is keyof typeof KINDS => kind in KINDS;

/** Trafienie jako pozycja paska. Rodzaj, którego ten ekran jeszcze nie zna, pomijamy. */
export function entriesOf(hits: Hit[], open: (address: string) => void): Entry[] {
  return hits.flatMap(({ kind, id, title, detail }) => {
    if (!isKnown(kind)) return [];
    const { group, icon, address } = KINDS[kind];
    const run = () => {
      open(address(id));
    };
    return [{ id, group, icon, label: title, detail, run }];
  });
}
