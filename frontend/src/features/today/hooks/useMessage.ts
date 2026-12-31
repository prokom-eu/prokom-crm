import { useState } from "react";

export type Message = ReturnType<typeof useMessage>;

/** To, co ktoś dopisał w gotowej wiadomości. Zostaje przy swojej sprawie, gdy kolejka się zmieni. */
export function useMessage() {
  const [written, setWritten] = useState<Record<string, string>>({});
  return {
    written: (id: string) => written[id],
    write: (id: string, text: string) => {
      setWritten((before) => ({ ...before, [id]: text }));
    },
  };
}
