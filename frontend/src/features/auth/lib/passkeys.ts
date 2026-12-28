/** Osoba zrezygnowała albo nie zdążyła. Przeglądarka celowo nie mówi, co z tych dwóch. */
export class PasskeyRefused extends Error {}
export class PasskeysUnsupported extends Error {}

interface Options {
  publicKey: Record<string, unknown>;
}
type Answer = Record<string, unknown>;

/** Potwierdza osobę kluczem, który już dodała. */
export function answerWithPasskey({ publicKey }: Options): Promise<Answer> {
  return ask(() => {
    const options = PublicKeyCredential.parseRequestOptionsFromJSON(
      publicKey as unknown as PublicKeyCredentialRequestOptionsJSON,
    );
    return navigator.credentials.get({ publicKey: options });
  });
}

/** Zakłada nowy klucz na tym urządzeniu. */
export function createPasskey({ publicKey }: Options): Promise<Answer> {
  return ask(() => {
    const options = PublicKeyCredential.parseCreationOptionsFromJSON(
      publicKey as unknown as PublicKeyCredentialCreationOptionsJSON,
    );
    return navigator.credentials.create({ publicKey: options });
  });
}

async function ask(question: () => Promise<Credential | null>): Promise<Answer> {
  // why: starsze przeglądarki mają klucze, ale bez zamiany odpowiedzi serwera na ich format.
  if (typeof PublicKeyCredential === "undefined" || !isModern()) throw new PasskeysUnsupported();
  let credential: Credential | null;
  try {
    credential = await question();
  } catch (error) {
    throw new PasskeyRefused("Passkey was not confirmed", { cause: error });
  }
  if (!credential) throw new PasskeyRefused();
  return (credential as PublicKeyCredential).toJSON() as Answer;
}

function isModern(): boolean {
  return "parseRequestOptionsFromJSON" in PublicKeyCredential;
}
