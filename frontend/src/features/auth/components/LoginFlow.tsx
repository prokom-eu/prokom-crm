"use client";

import { useMutation } from "@tanstack/react-query";
import { useCallback, useState } from "react";

import { leaveTo } from "@/shared/navigation";
import { Button } from "@/shared/ui/Button";

import { logOut } from "../api";
import type { Session } from "../server";
import { texts } from "../texts";
import { EnrollmentStep } from "./EnrollmentStep";
import { PasswordStep } from "./PasswordStep";
import { RecoveryCodes } from "./RecoveryCodes";
import { SecondFactor } from "./SecondFactor";
import { StepHeading } from "./StepHeading";

interface Props {
  /** Krok, na którym ktoś był przed odświeżeniem strony. */
  session: Session;
  returnTo: string;
  sessionEnded: boolean;
}

export function LoginFlow({ session: initial, returnTo, sessionEnded }: Props) {
  const [session, setSession] = useState(initial);
  const [notice, setNotice] = useState<string | undefined>(
    sessionEnded ? texts.notice.sessionEnded : undefined,
  );
  const [isReturn, setIsReturn] = useState(false);
  const [recoveryCodes, setRecoveryCodes] = useState<string[]>();
  const enter = () => {
    leaveTo(returnTo);
  };
  const startAgain = useCallback((reason?: string) => {
    setSession({ state: "anonymous", methods: [] });
    setNotice(reason);
    setIsReturn(true);
  }, []);
  const expire = useCallback(() => {
    startAgain(texts.notice.stepExpired);
  }, [startAgain]);
  const goBack = useMutation({
    mutationFn: logOut,
    // Bez sieci też wracamy: rozpoczęte logowanie samo wygaśnie na serwerze.
    onSettled: () => {
      startAgain();
    },
  });

  if (recoveryCodes) {
    return (
      <div className="flex flex-col gap-5">
        <StepHeading title={texts.recovery.title} lead={texts.recovery.lead} takesFocus />
        <RecoveryCodes codes={recoveryCodes} />
        <Button size="large" wide onClick={enter}>
          {texts.recovery.enter}
        </Button>
      </div>
    );
  }
  if (session.state === "enrollment" || session.state === "second_factor") {
    return (
      <div className="flex flex-col gap-5">
        {session.state === "enrollment" ? (
          <EnrollmentStep onDone={setRecoveryCodes} onLoggedOut={expire} />
        ) : (
          <>
            <StepHeading title={texts.code.title} lead={texts.code.lead} />
            <SecondFactor
              methods={session.methods}
              submitLabel={texts.code.submit}
              onDone={enter}
              onLoggedOut={expire}
            />
          </>
        )}
        <Button
          tone="quiet"
          wide
          busy={goBack.isPending}
          onClick={() => {
            goBack.mutate();
          }}
        >
          {texts.code.back}
        </Button>
      </div>
    );
  }
  return <PasswordStep notice={notice} isReturn={isReturn} onDone={setSession} />;
}
