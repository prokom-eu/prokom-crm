import { memoryStore } from "../lib/waiting";

/** Pamięć urządzenia bez IndexedDB, której jsdom nie ma. Prawdziwą sprawdza e2e. */
export const device = { lasts: true };

export const deviceStore = () => ({
  ...memoryStore(),
  lasts: () => Promise.resolve(device.lasts),
});
