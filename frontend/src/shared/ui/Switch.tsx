import { Switch as Radix } from "radix-ui";
import { useId } from "react";

interface Props {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function Switch({ label, checked, onChange }: Props) {
  const id = useId();
  return (
    <div className="flex min-h-11 items-center justify-between gap-4">
      <label htmlFor={id} className="min-w-0 flex-1 cursor-pointer py-2.5">
        {label}
      </label>
      <Radix.Root
        id={id}
        checked={checked}
        onCheckedChange={onChange}
        // why: cel dotyku ma 44 px, choć sama szyna jest niższa.
        className="group flex h-11 w-13 shrink-0 items-center"
      >
        <span className="flex h-8 w-full items-center rounded-pill bg-field-line p-1 transition-colors group-data-[state=checked]:bg-primary">
          <Radix.Thumb className="size-6 rounded-pill bg-on-primary transition-transform duration-150 ease-out data-[state=checked]:translate-x-5" />
        </span>
      </Radix.Root>
    </div>
  );
}
