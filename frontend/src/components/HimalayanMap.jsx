import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polygon,
  Popup,
  useMap
} from "react-leaflet";

import { useEffect } from "react";

import "leaflet/dist/leaflet.css";


function MapFocus({ selectedLake }) {

  const map = useMap();

  useEffect(() => {

    if (
      !selectedLake ||
      selectedLake.latitude == null ||
      selectedLake.longitude == null
    ) {
      return;
    }

    map.flyTo(
      [
        selectedLake.latitude,
        selectedLake.longitude
      ],
      8,
      {
        duration: 1.2
      }
    );

  }, [selectedLake, map]);

  return null;
}


function HimalayanMap({
  lakes = [],
  selectedLake,
  onSelectLake
}) {

  const getRiskColor = (riskLevel) => {

    if (riskLevel === "CRITICAL") {
      return "#ef4444";
    }

    if (riskLevel === "WARNING") {
      return "#eab308";
    }

    if (riskLevel === "SAFE") {
      return "#22c55e";
    }

    return "#38bdf8";
  };


  const formatValue = (value, suffix = "") => {

    if (value === null || value === undefined) {
      return "N/A";
    }

    return `${value}${suffix}`;

  };


  const LakePopup = ({
    lake,
    riskColor
  }) => {

    const areaChange =
      lake.lake_area_change_pct !== null &&
      lake.lake_area_change_pct !== undefined
        ? `${lake.lake_area_change_pct >= 0 ? "↑" : "↓"} ${Math.abs(
            lake.lake_area_change_pct
          )}%`
        : "N/A";


    return (

      <Popup>

        <div className="lake-popup">

          <h3>
            {lake.lake_name || lake.name}
          </h3>


          <p>
            {lake.region || "Himalayan Region"}
          </p>


          <div className="popup-risk">

            <span>
              Risk Score
            </span>

            <strong
              style={{
                color: riskColor
              }}
            >
              {lake.risk_score ?? "N/A"}
              {lake.risk_score !== null &&
              lake.risk_score !== undefined
                ? "%"
                : ""}
            </strong>

          </div>


          <div className="popup-status">

            <span>
              Status
            </span>

            <strong
              style={{
                color: riskColor
              }}
            >
              {lake.risk_level || "UNKNOWN"}
            </strong>

          </div>


          <div className="popup-details">

            <span>
              🌧️ Rainfall (7d):{" "}
              {formatValue(
                lake.rainfall_7d_mm,
                " mm"
              )}
            </span>


            <span>
              🌡️ Temperature (7d):{" "}
              {formatValue(
                lake.temp_7d_c,
                "°C"
              )}
            </span>


            <span>
              📐 Area Change:{" "}
              {areaChange}
            </span>

          </div>

        </div>

      </Popup>

    );

  };


  return (

    <div className="map-wrapper">

      <MapContainer
        center={[28.2, 87.5]}
        zoom={6}
        scrollWheelZoom={true}
        className="himalayan-map"
      >

        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />


        <MapFocus
          selectedLake={selectedLake}
        />


        {lakes.map((lake) => {

          const isSelected =
            selectedLake &&
            selectedLake.lake_id === lake.lake_id;


          const riskColor =
            getRiskColor(lake.risk_level);


          // If GIS boundary data exists, draw lake polygon
          if (
            lake.boundary &&
            lake.boundary.length > 2
          ) {

            return (

              <Polygon
                key={lake.lake_id}
                positions={lake.boundary}

                pathOptions={{
                  color: riskColor,

                  fillColor: riskColor,

                  fillOpacity:
                    isSelected
                      ? 0.55
                      : 0.3,

                  weight:
                    isSelected
                      ? 4
                      : 2
                }}

                eventHandlers={{
                  click: () => {
                    onSelectLake(lake);
                  }
                }}
              >

                <LakePopup
                  lake={lake}
                  riskColor={riskColor}
                />

              </Polygon>

            );

          }


          // Default circular lake marker
          let markerRadius = 9;

          if (isSelected) {
            markerRadius = 15;
          }

          else if (
            lake.risk_level === "CRITICAL"
          ) {
            markerRadius = 12;
          }


          return (

            <CircleMarker
              key={lake.lake_id}

              center={[
                lake.latitude,
                lake.longitude
              ]}

              radius={markerRadius}

              pathOptions={{

                color:
                  isSelected
                    ? "#ffffff"
                    : riskColor,

                fillColor: riskColor,

                fillOpacity:
                  isSelected
                    ? 1
                    : 0.8,

                weight:
                  isSelected
                    ? 4
                    : 2
              }}

              eventHandlers={{
                click: () => {
                  onSelectLake(lake);
                }
              }}
            >

              <LakePopup
                lake={lake}
                riskColor={riskColor}
              />

            </CircleMarker>

          );

        })}

      </MapContainer>


      <div className="map-overlay">

        <div className="map-overlay-title">
          LIVE LAKE MONITORING
        </div>

        <div className="map-overlay-status">
          ● Satellite & Environmental Data
        </div>

      </div>

    </div>

  );

}


export default HimalayanMap;