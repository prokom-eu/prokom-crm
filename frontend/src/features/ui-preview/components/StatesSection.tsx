import { CircleCheck, CloudOff, Lock, TriangleAlert } from "lucide-react";

import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

export function StatesSection() {
  return (
    <div className="grid gap-5 tablet:grid-cols-2">
      <StateMessage
        icon={CircleCheck}
        title="Na dziś wszystko zrobione"
        text="Nikt nie czeka na odpowiedź. Następny termin jest jutro o 8:00."
        actions={<Button tone="neutral">Zobacz jutro</Button>}
      />
      <StateMessage
        icon={TriangleAlert}
        title="Nie udało się wczytać ofert"
        text="Spróbuj jeszcze raz. Jeśli to nie pomoże, zgłoś to przyciskiem „Uwaga”."
        actions={<Button>Spróbuj ponownie</Button>}
      />
      <StateMessage
        icon={CloudOff}
        title="Nie ma internetu"
        text="Możesz czytać to, co jest już na ekranie. Zapisywanie wróci razem z siecią."
      />
      <StateMessage
        icon={Lock}
        title="Tu nie masz dostępu"
        text="Jeśli potrzebujesz tego ekranu do pracy, zapytaj właściciela."
        actions={<Button tone="neutral">Wróć</Button>}
      />
      <Card aria-label="Wczytywanie">
        <Skeleton label="Wczytuję oferty" lines={3} />
      </Card>
    </div>
  );
}
