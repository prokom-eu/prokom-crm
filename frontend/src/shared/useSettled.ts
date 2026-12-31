import { useEffect, useState } from "react";

const USUAL_PAUSE_MS = 250;

/** Wartość, która przestała się zmieniać. Szukanie nie pyta serwera po każdej literze. */
export function useSettled<Value>(value: Value, pause = USUAL_PAUSE_MS): Value {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => {
      setSettled(value);
    }, pause);
    return () => {
      clearTimeout(timer);
    };
  }, [value, pause]);
  return settled;
}
