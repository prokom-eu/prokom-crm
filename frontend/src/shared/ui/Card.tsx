import { clsx } from "clsx";
import type { ComponentProps } from "react";

export function Card({ className, ...rest }: ComponentProps<"section">) {
  return (
    <section
      {...rest}
      className={clsx("surface-card min-w-0 rounded-card p-5.5 wrap-anywhere", className)}
    />
  );
}
