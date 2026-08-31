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
    if (!selectedLake) {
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
  lakes,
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


  const LakePopup = ({
    lake,
    riskColor
  }) => {
    return (
      <Popup>

        <div className="lake-popup">

          <h3>
            {lake.lake_name}
          </h3>

          <p>
            {lake.region}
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
              {lake.risk_score}%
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
              {lake.risk_level}
            </strong>

          </div>

          <div className="popup-details">

            <span>
              🌧️ Rainfall:{" "}
              {lake.rainfall_7d_mm ?? "N/A"} mm
            </span>

            <span>
              💧 Water Level: ↑{" "}
              {lake.water_level_change ?? "N/A"}%
            </span>

            <span>
              📐 Area Change: ↑{" "}
              {lake.lake_area_change_pct ?? "N/A"}%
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


          /*
            If Member 2 provides a lake boundary,
            draw the actual lake polygon.
          */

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


          /*
            Current fallback:
            If no boundary exists,
            show a circular marker.
          */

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