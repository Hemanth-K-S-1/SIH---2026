import { useState } from "react";
import "./index.css";

import { lakes } from "./data/mockLakes";

import HimalayanMap from "./components/HimalayanMap";
import EnvironmentalMetrics from "./components/EnvironmentalMetrics";
import RiskFactors from "./components/RiskFactors";
import TrendChart from "./components/TrendChart";
import AlertPanel from "./components/AlertPanel";
import DashboardStats from "./components/DashboardStats";

function App() {
const [selectedLake, setSelectedLake] = useState(lakes[0]);

const criticalCount = lakes.filter(
(lake) => lake.risk_level === "CRITICAL"
).length;

return ( <div className="app">

```
  <header className="navbar">

    <div className="brand">
      <div className="brand-icon">🏔️</div>

      <div>
        <h1>HIMALAYAN SHIELD AI</h1>
        <p>GLOF EARLY WARNING & RISK MONITORING SYSTEM</p>
      </div>
    </div>

    <div className="header-right">

      <div className="monitoring-status">
        <span className="status-dot"></span>
        <div>
          <strong>SYSTEM ACTIVE</strong>
          <small>Monitoring Network Online</small>
        </div>
      </div>

      <div className="header-divider"></div>

      <div className="header-time">
        <span>LAST UPDATE</span>
        <strong>LIVE</strong>
      </div>

    </div>

  </header>

  <div className="command-bar">

    <div className="command-title">
      <span className="command-indicator"></span>
      <span>EARLY WARNING COMMAND CENTER</span>
    </div>

    <div className="command-info">

      <span>
        🌐 Himalayan Region
      </span>

      <span>
        🛰️ Satellite Monitoring
      </span>

      <span>
        ⚡ AI Risk Engine
      </span>

      {criticalCount > 0 && (
        <span className="critical-indicator">
          🔴 {criticalCount} Critical Alert
          {criticalCount > 1 ? "s" : ""}
        </span>
      )}

    </div>

  </div>

  <main className="dashboard">

    <DashboardStats lakes={lakes} />

    <section className="map-section">

      <div className="section-header">

        <div>
          <h2>
            Himalayan Glacial Lake Monitoring
          </h2>

          <span>
            Interactive Risk Intelligence Map
          </span>
        </div>

        <div className="map-legend">

          <span>
            <i className="legend-dot safe-dot"></i>
            Safe
          </span>

          <span>
            <i className="legend-dot warning-dot"></i>
            Warning
          </span>

          <span>
            <i className="legend-dot critical-dot"></i>
            Critical
          </span>

        </div>

      </div>

      <HimalayanMap
        lakes={lakes}
        selectedLake={selectedLake}
        onSelectLake={setSelectedLake}
      />

    </section>

    <AlertPanel lake={selectedLake} />

    <section className="bottom-grid">

      <div className="card lake-card">

        <div className="card-heading">

          <div>
            <span className="card-label">
              MONITORED ASSET
            </span>

            <h2>Selected Lake</h2>
          </div>

          <span className="lake-id">
            {selectedLake.lake_id}
          </span>

        </div>

        <div className="lake-name">

          <h3>
            {selectedLake.lake_name}
          </h3>

          <p>
            📍 {selectedLake.region}
          </p>

        </div>

        <div className="coordinates">

          <span>Latitude</span>
          <strong>
            {selectedLake.latitude}°
          </strong>

          <span>Longitude</span>
          <strong>
            {selectedLake.longitude}°
          </strong>

          <span>Lake Area Change</span>
          <strong className="positive-value">
            ↑ {selectedLake.lake_area_change_pct}%
          </strong>

        </div>

      </div>

      <div className="card risk-card">

        <div className="card-heading">

          <div>
            <span className="card-label">
              AI ANALYSIS
            </span>

            <h2>Risk Assessment</h2>
          </div>

          <span className="prediction-badge">
            ML MODEL
          </span>

        </div>

        <div
          className="risk-score"
          style={{
            borderColor:
              selectedLake.risk_level === "CRITICAL"
                ? "#ff4d5f"
                : selectedLake.risk_level === "WARNING"
                ? "#eab308"
                : "#22c55e"
          }}
        >
          <span>
            {selectedLake.risk_score}%
          </span>
        </div>

        <div
          className={`risk-status ${selectedLake.risk_level.toLowerCase()}`}
        >

          {selectedLake.risk_level === "CRITICAL" && "🔴"}

          {selectedLake.risk_level === "WARNING" && "🟡"}

          {selectedLake.risk_level === "SAFE" && "🟢"}

          {" "}
          {selectedLake.risk_level}

        </div>

        <p>
          AI-based risk estimation
        </p>

      </div>

    </section>

    <EnvironmentalMetrics
      lake={selectedLake}
    />

    <TrendChart
      lake={selectedLake}
    />

    <RiskFactors
      lake={selectedLake}
    />

    <footer className="dashboard-footer">

      <div>
        <strong>HIMALAYAN SHIELD AI</strong>
        <span>
          Decision-support system for GLOF risk monitoring
        </span>
      </div>

      <div className="footer-disclaimer">
        Risk estimation only • Not an exact flood-time prediction
      </div>

    </footer>

  </main>

</div>

);
}

export default App;
