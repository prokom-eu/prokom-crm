/** „23%”; „zw” i „np” to słowa, a nie liczby. */
export const rateOf = (code: string) => (/^\d+$/.test(code) ? `${code}%` : code);
