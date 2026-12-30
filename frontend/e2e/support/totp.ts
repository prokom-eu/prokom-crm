import { createHmac } from "node:crypto";
import { setTimeout } from "node:timers/promises";

// why: zwykły alfabet Base32, a nie sekret.
const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; // pragma: allowlist secret
const STEP = 30_000;
// why: pierwsze żądanie do świeżego serwera w CI trwało 3,4 s, a wtedy kod był już o dwa okna za stary.
const ROOM_TO_ACT = 10_000;

function decodeBase32(text: string): Buffer {
  const bits = Array.from(text)
    .map((letter) => ALPHABET.indexOf(letter).toString(2).padStart(5, "0"))
    .join("");
  const bytes = bits.match(/.{8}/g) ?? [];
  return Buffer.from(bytes.map((byte) => Number.parseInt(byte, 2)));
}

function codeAt(secret: string, moment: number): string {
  const step = Buffer.alloc(8);
  step.writeBigUInt64BE(BigInt(Math.floor(moment / STEP)));
  const digest = createHmac("sha1", decodeBase32(secret)).update(step).digest();
  const offset = (digest.at(-1) ?? 0) & 15;
  const number = digest.readUInt32BE(offset) & 0x7f_ff_ff_ff;
  return String(number % 1_000_000).padStart(6, "0");
}

/** Kod, który w tej chwili pokazuje aplikacja w telefonie (RFC 6238). */
export function currentCode(secret: string): string {
  return codeAt(secret, Date.now());
}

/**
 * Kod sprzed chwili, który serwer jeszcze przyjmuje. Włączenie telefonu takim kodem zostawia
 * bieżący na logowanie, bo każdy działa tylko raz.
 */
export async function previousCode(secret: string): Promise<string> {
  const now = Date.now();
  const left = STEP - (now % STEP);
  if (left >= ROOM_TO_ACT) return codeAt(secret, now - STEP);
  await setTimeout(left);
  // why: budzik bywa o ułamek milisekundy za wczesny, a zegar odczytany wtedy jeszcze raz
  // dałby kod sprzed dwóch okien. Dlatego liczy się okno, na które czekaliśmy.
  return codeAt(secret, now + left - STEP);
}
