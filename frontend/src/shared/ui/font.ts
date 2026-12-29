import localFont from "next/font/local";

// Krój z naszego serwera, nie z cudzego (docs/17-wyglad.md §1).
export const geist = localFont({
  src: "./fonts/Geist-Variable.woff2",
  variable: "--font-geist",
  weight: "100 900",
});
