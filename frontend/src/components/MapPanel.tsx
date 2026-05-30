"use client";

import { useEffect, useMemo, useState } from "react";
import {
  MapContainer,
  Marker,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import CoordinateInput from "@/components/CoordinateInput";
import {
  formatCoord,
  formatCoordinatePair,
  type SelectedPoint,
} from "@/lib/coordinates";
import { fixLeafletDefaultIcons, redMarkerIcon } from "@/lib/leafletIconFix";

const DEFAULT_CENTER: SelectedPoint = {
  lat: 20,
  lng: 0,
};

const DEFAULT_ZOOM = 2;
const MIN_MAP_ZOOM = 2;
const MAX_MAP_ZOOM = 19;
const MIN_ASSESSMENT_DATE = "1950-01-01";
const MAX_ASSESSMENT_DATE = "2100-12-31";
const DEFAULT_ASSESSMENT_DATE = "1950-01-01";

export type MapPanelProps = {
  selectedPoint: SelectedPoint | null;
  onSelectPoint: (point: SelectedPoint) => void;
  onUseInChat: (point: SelectedPoint, date: string) => void;
};

function ClickHandler({
  onPick,
}: {
  onPick: (coords: SelectedPoint) => void;
}) {
  useMapEvents({
    click(event) {
      onPick({
        lat: event.latlng.lat,
        lng: event.latlng.lng,
      });
    },
  });

  return null;
}

function FlyToPoint({ point }: { point: SelectedPoint | null }) {
  const map = useMap();

  useEffect(() => {
    if (!point) return;
    map.flyTo([point.lat, point.lng], MAX_MAP_ZOOM, { duration: 0.8 });
  }, [map, point]);

  return null;
}

export default function MapPanel({
  selectedPoint,
  onSelectPoint,
  onUseInChat,
}: MapPanelProps) {
  const [copied, setCopied] = useState(false);
  const [selectedDate, setSelectedDate] = useState(DEFAULT_ASSESSMENT_DATE);

  useEffect(() => {
    fixLeafletDefaultIcons();
  }, []);

  const displayCoords = useMemo(() => {
    if (!selectedPoint) return "";
    return formatCoordinatePair(selectedPoint);
  }, [selectedPoint]);

  const handleCopy = async () => {
    if (!displayCoords) return;

    try {
      await navigator.clipboard.writeText(displayCoords);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section className="panel map-panel-shell">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Map</h2>
          <p className="panel-subtitle">
            Tip: paste coordinates below or click the map, and then click "Use in chat" to pre-fill your question.
          </p>
        </div>
      </div>

      <div className="map-card">
        <div className="map-toolbar">
          <div className="map-toolbar-text">
            <span className="map-toolbar-label">Selected coordinates</span>
            <span className="map-toolbar-value">
              {selectedPoint ? displayCoords : "No point selected yet"}
            </span>
          </div>

          <div className="map-toolbar-actions">
            <button
              type="button"
              className="secondary-button"
              onClick={handleCopy}
              disabled={!selectedPoint}
            >
              {copied ? "Copied" : "Copy"}
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={() => selectedPoint && onUseInChat(selectedPoint, selectedDate)}
              disabled={!selectedPoint}
            >
              Use in chat
            </button>
          </div>
        </div>

        <div className="map-toolbar map-toolbar-secondary">
          <CoordinateInput onApply={onSelectPoint} />
          <label className="date-field">
            <span className="map-toolbar-label">Date</span>
            <input
              type="date"
              min={MIN_ASSESSMENT_DATE}
              max={MAX_ASSESSMENT_DATE}
              value={selectedDate}
              onChange={(e) =>
                setSelectedDate(e.target.value || DEFAULT_ASSESSMENT_DATE)
              }
              className="date-input"
            />
          </label>
        </div>

        <div className="map-container-wrap">
          <MapContainer
            center={DEFAULT_CENTER}
            zoom={DEFAULT_ZOOM}
            minZoom={MIN_MAP_ZOOM}
            maxZoom={MAX_MAP_ZOOM}
            scrollWheelZoom
            className="leaflet-map"
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a>'
              minZoom={MIN_MAP_ZOOM}
              maxZoom={MAX_MAP_ZOOM}
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            <ClickHandler onPick={onSelectPoint} />
            <FlyToPoint point={selectedPoint} />

            {selectedPoint ? (
              <Marker position={selectedPoint} icon={redMarkerIcon}>
                <Popup>
                  <strong>Selected point</strong>
                  <br />
                  Lat: {formatCoord(selectedPoint.lat)}
                  <br />
                  Lng: {formatCoord(selectedPoint.lng)}
                </Popup>
              </Marker>
            ) : null}
          </MapContainer>
        </div>
      </div>
    </section>
  );
}
