"use client";

import type { ReactNode } from "react";

import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";

import { useChangePreferences, usePreferences } from "../hooks/usePreferences";
import { OWN_THEME, USUAL_LOOK } from "../lib/preferences";
import { texts } from "../texts";
import { PalettePicker } from "./PalettePicker";

const THEMES = (["light", "dark", "system"] as const).map((value) => ({
  value,
  label: texts.themes[value],
}));
const TEXT_SIZES = (["normal", "larger", "largest"] as const).map((value) => ({
  value,
  label: texts.textSizes[value],
}));

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <h2 className="mb-2.5 text-label font-bold">{title}</h2>
      {children}
    </div>
  );
}

export function AppearanceForm() {
  const preferences = usePreferences();
  const change = useChangePreferences();

  return (
    <Card aria-label={texts.title} className="flex max-w-120 flex-col gap-6">
      <Part title={texts.palettes}>
        <PalettePicker
          value={preferences.palette}
          onChange={(palette) => {
            change({ palette, theme: OWN_THEME[palette] });
          }}
        />
      </Part>
      <Part title={texts.theme}>
        <ChoiceGroup
          label={texts.theme}
          options={THEMES}
          value={preferences.theme}
          onChange={(theme) => {
            change({ theme });
          }}
        />
      </Part>
      <Part title={texts.textSize}>
        <ChoiceGroup
          label={texts.textSize}
          options={TEXT_SIZES}
          value={preferences.text_size}
          onChange={(text_size) => {
            change({ text_size });
          }}
        />
      </Part>
      <Button
        tone="neutral"
        onClick={() => {
          const { palette, theme, text_size } = USUAL_LOOK;
          change({ palette, theme, text_size });
        }}
      >
        {texts.reset}
      </Button>
    </Card>
  );
}
