"use client";

import type { Theme } from "@/lib/theme";

type ThemeToggleProps = {
  theme: Theme;
  onToggle: () => void;
};

export default function ThemeToggle({ theme, onToggle }: ThemeToggleProps) {
  const isDark = theme === "dark";

  return (
    <div
      role="switch"
      aria-checked={isDark}
      className="theme-toggle"
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
    >
      <input
        type="checkbox"
        checked={!isDark}
        onChange={onToggle}
        aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
      />
      <label aria-hidden="true" />
    </div>
  );
}
