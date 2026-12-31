import { Camera, Paperclip, X } from "lucide-react";
import { type ComponentProps, useRef } from "react";

import { Button } from "@/shared/ui/Button";

import { problemOfFile } from "../lib/capture";
import { texts } from "../texts";

interface Props {
  photos: File[];
  onChange: (photos: File[]) => void;
  onProblem: (problem: string) => void;
}

/** Zdjęcia i pliki do zapisu. Aparat pokazuje się tylko tam, gdzie obsługuje się ekran palcem. */
export function Photos({ photos, onChange, onProblem }: Props) {
  const add = (chosen: File[]) => {
    onChange([...photos, ...chosen.filter((file) => !problemOfFile(file))]);
    const problems = chosen.map(problemOfFile).filter((problem) => problem !== undefined);
    if (problems.length > 0) onProblem(problems.join(" "));
  };
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-2.5">
        <Picker
          label={texts.camera}
          accept="image/*"
          capture="environment"
          onPick={add}
          className="pointer-fine:hidden"
        >
          <Camera aria-hidden className="size-5" />
        </Picker>
        <Picker label={texts.file} accept="image/*,application/pdf" multiple onPick={add}>
          <Paperclip aria-hidden className="size-5" />
        </Picker>
      </div>
      {photos.length > 0 && (
        <ul aria-label={texts.photos}>
          {photos.map((photo, at) => (
            // why: telefon nadaje każdemu zdjęciu tę samą nazwę, więc kluczem jest miejsce.
            <li key={at} className="flex min-h-11 items-center justify-between gap-3">
              <span className="min-w-0 truncate">{photo.name}</span>
              <Button
                tone="quiet"
                size="inRow"
                aria-label={texts.removePhoto(photo.name)}
                onClick={() => {
                  onChange(photos.filter((other) => other !== photo));
                }}
              >
                <X aria-hidden className="size-5" />
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

interface PickerProps extends Pick<
  ComponentProps<"input">,
  "accept" | "capture" | "multiple" | "className" | "children"
> {
  label: string;
  onPick: (files: File[]) => void;
}

function Picker({ label, onPick, className, children, ...input }: PickerProps) {
  const element = useRef<HTMLInputElement>(null);
  return (
    <>
      <input
        {...input}
        ref={element}
        type="file"
        aria-label={label}
        hidden
        onChange={({ target }) => {
          onPick([...(target.files ?? [])]);
          // why: bez tego drugie wybranie tego samego pliku nic by nie zrobiło.
          target.value = "";
        }}
      />
      <Button tone="neutral" className={className} onClick={() => element.current?.click()}>
        {children}
        {label}
      </Button>
    </>
  );
}
