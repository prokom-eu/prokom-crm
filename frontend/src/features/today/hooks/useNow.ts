import { useEffect, useState } from "react";

/** Zegar licznika. Pół minuty wystarcza, bo licznik pokazuje minuty. */
export function useNow() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => {
      setNow(new Date());
    }, 30_000);
    return () => {
      clearInterval(timer);
    };
  }, []);
  return now;
}
