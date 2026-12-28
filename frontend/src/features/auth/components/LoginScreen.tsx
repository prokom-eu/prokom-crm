import { Cctv, type LucideIcon, Smartphone, Store } from "lucide-react";
import type { ReactNode } from "react";

import { Logo } from "@/shared/ui/Logo";

import { texts } from "../texts";

const { places } = texts.side;

export function LoginScreen({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-dvh gap-5 p-5 desktop:grid-cols-2">
      <main className="flex min-w-0 flex-col gap-8">
        <div className="desktop:px-5 desktop:pt-3.5">
          <Logo width={140} />
        </div>
        <div className="mx-auto flex w-full max-w-115 flex-1 flex-col desktop:justify-center">
          {children}
        </div>
        <p className="text-small text-ink-muted desktop:px-5">{texts.trouble}</p>
      </main>
      <aside className="surface-hero hidden flex-col justify-between gap-10 rounded-hero p-14 desktop:flex">
        <div className="max-w-120">
          <h2 className="text-screen leading-none font-bold">{texts.side.title}</h2>
          <p className="mt-4 text-lead text-on-primary-muted">{texts.side.text}</p>
        </div>
        <ul className="flex flex-col gap-3">
          <Place icon={Cctv} {...places.installation} />
          <Place icon={Smartphone} {...places.workshop} className="translate-x-4.5" />
          <Place icon={Store} {...places.shop} className="translate-x-1.5" />
        </ul>
      </aside>
    </div>
  );
}

interface PlaceProps {
  icon: LucideIcon;
  title: string;
  detail: string;
  className?: string;
}

function Place({ icon: Icon, title, detail, className = "" }: PlaceProps) {
  return (
    <li className={`flex items-center gap-3.5 rounded-row bg-on-color-raised p-4 ${className}`}>
      <span className="flex size-11 shrink-0 items-center justify-center rounded-icon bg-on-primary text-primary-deep">
        <Icon aria-hidden className="size-5.5" />
      </span>
      <span>
        <span className="block font-name">{title}</span>
        <span className="block text-small text-on-primary-muted">{detail}</span>
      </span>
    </li>
  );
}
