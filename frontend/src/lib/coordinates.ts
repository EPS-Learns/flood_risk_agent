export type SelectedPoint = {
  lat: number;
  lng: number;
};

export function formatCoord(value: number, digits = 6): string {
  return value.toFixed(digits);
}

export function formatCoordinatePair(point: SelectedPoint): string {
  return `${formatCoord(point.lat)}, ${formatCoord(point.lng)}`;
}

export function isValidLatitude(lat: number): boolean {
  return Number.isFinite(lat) && lat >= -90 && lat <= 90;
}

export function isValidLongitude(lng: number): boolean {
  return Number.isFinite(lng) && lng >= -180 && lng <= 180;
}

/**
 * Parse user-entered coordinate strings such as:
 * - "17.6868, 83.2185"
 * - "17.6868 83.2185"
 * - "lat: 17.6868, lng: 83.2185"
 */
export function parseCoordinateString(input: string): SelectedPoint | null {
  const trimmed = input.trim();
  if (!trimmed) return null;

  const normalized = trimmed
    .replace(/lat(itude)?\s*[:=]?\s*/gi, "")
    .replace(/lng|lon(gitude)?\s*[:=]?\s*/gi, "")
    .replace(/[|;/]+/g, ",");

  const numberMatches = normalized.match(/-?\d+(?:\.\d+)?/g);
  if (!numberMatches || numberMatches.length < 2) return null;

  const lat = Number.parseFloat(numberMatches[0]);
  const lng = Number.parseFloat(numberMatches[1]);

  if (!isValidLatitude(lat) || !isValidLongitude(lng)) return null;

  return { lat, lng };
}
