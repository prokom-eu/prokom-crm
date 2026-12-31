"use client";

import { Bell } from "lucide-react";
import { useState } from "react";

import { Dialog } from "@/shared/ui/Dialog";

import { useInbox } from "../hooks/useInbox";
import { texts } from "../texts";
import { Inbox } from "./Inbox";

const MOST_SHOWN = 99;

/** Dzwonek z licznikiem i okno z listą (docs/05-rdzen.md §9). */
export function Notifications({ className }: { className: string }) {
  const [isOpen, setIsOpen] = useState(false);
  const unread = useInbox().data?.unread ?? 0;
  return (
    <Dialog
      title={texts.title}
      open={isOpen}
      onOpenChange={setIsOpen}
      trigger={
        <button type="button" aria-label={texts.button(unread)} className={`relative ${className}`}>
          <Bell aria-hidden className="size-5" />
          {unread > 0 && (
            <span
              aria-hidden
              className="absolute top-0.5 right-0.5 min-w-5 rounded-pill bg-primary px-1 text-center text-[13px] leading-5 font-bold text-on-primary tabular-nums"
            >
              {unread > MOST_SHOWN ? `${String(MOST_SHOWN)}+` : unread}
            </span>
          )}
        </button>
      }
    >
      <Inbox
        onLeave={() => {
          setIsOpen(false);
        }}
      />
    </Dialog>
  );
}
