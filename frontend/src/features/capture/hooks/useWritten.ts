import { type SyntheticEvent, useState } from "react";

/** Co ktoś już wpisał, według nazwy pola. */
export interface Written {
  of: (name: string, start?: string) => string;
  keep: (name: string, value: string) => void;
}

/** Pola znikają, gdy zmienia się rodzaj albo klient. Po powrocie mają mieć to, co było wpisane. */
export function useWritten() {
  const [values, setValues] = useState<Partial<Record<string, string>>>({});
  const keep = (name: string, value: string) => {
    setValues((before) => ({ ...before, [name]: value }));
  };
  const written: Written = { of: (name, start = "") => values[name] ?? start, keep };
  const onChange = ({ target }: SyntheticEvent) => {
    const isField = target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement;
    if (isField && target.name) keep(target.name, target.value);
  };
  return { written, onChange };
}
