"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { useEffect } from "react";

import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { leaveTo } from "@/shared/navigation";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";

import { beginEnrollment, confirmEnrollment } from "../api";
import { LOGIN } from "../lib/addresses";
import { isLoggedOut } from "../lib/advice";
import { texts } from "../texts";
import { CodeForm } from "./CodeForm";
import { ErrorNote } from "./ErrorNote";
import { StepHeading } from "./StepHeading";

interface Props {
  onDone: (recoveryCodes: string[]) => void;
  onLoggedOut: () => void;
}

export function EnrollmentStep({ onDone, onLoggedOut }: Props) {
  const enrollment = useQuery({
    queryKey: queryKeys.enrollment,
    queryFn: beginEnrollment,
    // why: każde pytanie daje nowy klucz i unieważnia kod QR, który ktoś właśnie skanuje.
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
  });
  const confirmation = useMutation({
    mutationFn: confirmEnrollment,
    onSuccess: ({ codes }) => {
      onDone(codes);
    },
    onError: (error) => {
      // Telefon jest już włączony, tylko odpowiedź zginęła: serwer wie, który krok teraz.
      if (error instanceof ApiProblem && error.status === 409) leaveTo(LOGIN);
    },
  });
  const refusal = enrollment.error ?? confirmation.error;
  useEffect(() => {
    if (refusal && isLoggedOut(refusal)) onLoggedOut();
  }, [refusal, onLoggedOut]);

  return (
    <div className="flex flex-col gap-5">
      <StepHeading title={texts.enrollment.title} lead={texts.enrollment.lead} />
      {enrollment.isPending && <Skeleton label={texts.enrollment.loading} />}
      {enrollment.isError && (
        <>
          <ErrorNote error={enrollment.error} />
          <Button
            tone="neutral"
            onClick={() => {
              void enrollment.refetch();
            }}
          >
            {texts.unavailable.retry}
          </Button>
        </>
      )}
      {enrollment.isSuccess && (
        <>
          <Secret {...enrollment.data} />
          <CodeForm
            kind="phone"
            submitLabel={texts.enrollment.submit}
            isBusy={confirmation.isPending}
            error={confirmation.error}
            onSubmit={confirmation.mutate}
          />
        </>
      )}
    </div>
  );
}

function Secret({ uri, secret }: { uri: string; secret: string }) {
  return (
    <div className="flex flex-wrap items-center gap-5">
      {/* Zawsze ciemny na jasnym: odwróconego kodu część aplikacji nie czyta. */}
      <div className="rounded-row bg-on-primary p-4 text-primary-deep">
        {/* why: rysowany tutaj, bo adres zawiera sekret i nie może trafić do obcej usługi. */}
        <QRCodeSVG
          value={uri}
          title={texts.enrollment.qr}
          size={168}
          fgColor="currentColor"
          bgColor="transparent"
        />
      </div>
      <p className="min-w-0 flex-1 basis-44 text-small text-ink-muted">
        {texts.enrollment.byHand}
        <span className="mt-1.5 block text-body font-name wrap-anywhere text-ink">
          {secret.replaceAll(/(.{4})(?=.)/g, "$1 ")}
        </span>
      </p>
    </div>
  );
}
