import { useEffect, useState } from "react";

const PAUSE_MS = 250;

/** Wartość, która przestała się zmieniać. Szukanie nie pyta serwera po każdej literze. */
export function useSettled<Value>(value: Value): Value {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => {
      setSettled(value);
    }, PAUSE_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [value]);
  return settled;
}
