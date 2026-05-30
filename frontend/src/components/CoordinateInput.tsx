"use client";

import { FormEvent, useState } from "react";
import { parseCoordinateString, type SelectedPoint } from "@/lib/coordinates";

type CoordinateInputProps = {
  onApply: (point: SelectedPoint) => void;
  disabled?: boolean;
};

export default function CoordinateInput({
  onApply,
  disabled = false,
}: CoordinateInputProps) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const parsed = parseCoordinateString(value);

    if (!parsed) {
      setError("Enter valid coordinates, e.g. 17.6868, 83.2185");
      return;
    }

    setError(null);
    onApply(parsed);
    setValue("");
  };

  return (
    <form onSubmit={handleSubmit} className="coord-input-form">
      <input
        type="text"
        value={value}
        onChange={(e) => {
          setValue(e.target.value);
          if (error) setError(null);
        }}
        placeholder="Paste lat, lng"
        className="coord-input-field"
        disabled={disabled}
        aria-label="Paste coordinates"
      />
      <button type="submit" className="coord-input-button" disabled={disabled}>
        Go
      </button>
      {error ? <p className="coord-input-error">{error}</p> : null}
    </form>
  );
}
