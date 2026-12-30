const ID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i;

/** Numer z adresu strony, zanim trafi do zapytania. */
export const isId = (text: unknown): text is string => typeof text === "string" && ID.test(text);
