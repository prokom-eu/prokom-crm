import { RadioGroup } from "radix-ui";

import { OWN_THEME, PALETTES, type Preferences } from "../lib/preferences";
import { texts } from "../texts";

interface Props {
  value: Preferences["palette"];
  onChange: (palette: Preferences["palette"]) => void;
}

export function PalettePicker({ value, onChange }: Props) {
  return (
    <RadioGroup.Root
      aria-label={texts.palettes}
      value={value}
      onValueChange={(chosen) => {
        const palette = PALETTES.find((known) => known === chosen);
        if (palette) onChange(palette);
      }}
      className="grid grid-cols-3 gap-2 tablet:gap-3"
    >
      {PALETTES.map((palette) => (
        <RadioGroup.Item
          key={palette}
          value={palette}
          className="press group rounded-row p-1 text-label font-name"
        >
          <span
            // Próbka bierze barwy z tokenów swojego zestawu, więc zawsze zgadza się z wynikiem.
            data-palette={palette}
            className={`surface-swatch block h-15 rounded-field outline-2 outline-offset-3 outline-transparent group-data-[state=checked]:outline-ink ${OWN_THEME[palette] === "dark" ? "scheme-dark" : "scheme-light"}`}
          />
          <span className="mt-2 block">{texts.palette[palette]}</span>
        </RadioGroup.Item>
      ))}
    </RadioGroup.Root>
  );
}
