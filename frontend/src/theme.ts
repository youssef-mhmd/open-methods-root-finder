import { useEffect, useState } from "react";

// "system" follows the computer's light or dark setting.
export type ThemeChoice = "system" | "light" | "dark";

const KEY = "omrf-theme";
const media = window.matchMedia("(prefers-color-scheme: dark)");

function readChoice(): ThemeChoice {
  const saved = localStorage.getItem(KEY);
  return saved === "light" || saved === "dark" ? saved : "system";
}

function apply(choice: ThemeChoice) {
  const dark = choice === "dark" || (choice === "system" && media.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

export function useTheme() {
  const [choice, setChoice] = useState<ThemeChoice>(readChoice);

  useEffect(() => {
    apply(choice);
    if (choice === "system") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, choice);

    // while on "system", follow changes to the computer's setting live
    const onChange = () => apply(choice);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [choice]);

  return [choice, setChoice] as const;
}

/** The theme on screen right now ("system" resolved), e.g. for the colours of a saved plot. */
export const isDark = () => document.documentElement.dataset.theme === "dark";
