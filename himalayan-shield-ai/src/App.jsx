import { useState, useEffect } from "react";
import { ArrowUp, Palette } from "lucide-react";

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
  const [currentTime, setCurrentTime] = useState(new Date());
  const [showScrollTop, setShowScrollTop] = useState(false);

  // Theme toggle
  const [colorTheme, setColorTheme] = useState(false);

  // Update live time every second
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  // Show scroll button after scrolling
  useEffect(() => {
    const handleScroll = () => {
      setShowScrollTop(window.scrollY > 400);
    };

    window.addEventListener("scroll", handleScroll);

    return () => {
      window.removeEventListener("scroll", handleScroll);
    };
  }, []);

  // Scroll to top
  const scrollToTop = () => {
    window.scrollTo({
      top: 0,
      behavior: "smooth"
    });
  };

  // Date format
  const formattedDate = currentTime.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric"
  });

  // Time format
  const formattedTime = currentTime.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true
  });

  // Critical lake count
  const criticalCount = lakes.filter(
    (lake) => lake.risk_level === "CRITICAL"
  ).length;

  return (
    <div className={`app ${colorTheme ? "color-theme" : ""}`}>

      {/* ================= HEADER ================= */}

      <header className="navbar">

        <div className="brand">

          <div className="brand-icon">
            🏔️
          </div>

          <div>
            <h1>HIMALAYAN SHIELD AI</h1>

            <p>
              GLOF EARLY WARNING & RISK MONITORING SYSTEM
            </p>
          </div>

        </div>


        <div className="header-right">

          <div className="monitoring-status">

            <span className="status-dot"></span>

            <div>
              <strong>SYSTEM ACTIVE</strong>

              <small>
                Monitoring Network Online
              </small>
            </div>

          </div>


          <div className="header-divider"></div>


          {/* LIVE DATE AND TIME */}

          <div className="header-time">

            <span>
              {formattedDate}
            </span>

            <strong className="live-time">
              {formattedTime}
            </strong>

          </div>


          {/* THEME BUTTON */}

          <button
            className="theme-toggle"
            onClick={() => setColorTheme(!colorTheme)}
            aria-label="Change dashboard theme"
            title="Change Theme"
          >
            <Palette size={18} />
          </button>

        </div>

      </header>


      {/* ================= COMMAND BAR ================= */}

      <div className="command-bar">

        <div className="command-title">

          <span className="command-indicator"></span>

          <span>
            EARLY WARNING COMMAND CENTER
          </span>

        </div>


        <div className="command-info">

          <span className="command-item region-item">
            🌐 Himalayan Region
          </span>

          <span className="command-item satellite-item">
            🛰️ Satellite Monitoring
          </span>

          <span className="command-item ai-item">
            ⚡ AI Risk Engine
          </span>

          {criticalCount > 0 && (

            <span className="command-item critical-indicator">

              🔴 {criticalCount} Critical Alert
              {criticalCount > 1 ? "s" : ""}

            </span>

          )}

        </div>

      </div>


      {/* ================= MAIN DASHBOARD ================= */}

      <main className="dashboard">

        {/* TOP STATISTICS */}

        <DashboardStats lakes={lakes} />


        {/* ================= MAP ================= */}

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


        {/* ================= ALERT PANEL ================= */}

        <AlertPanel lake={selectedLake} />


        {/* ================= SELECTED LAKE + RISK ================= */}

        <section className="bottom-grid">

          {/* SELECTED LAKE */}

          <div className="card lake-card">

            <div className="card-heading">

              <div>

                <span className="card-label">
                  MONITORED ASSET
                </span>

                <h2>
                  Selected Lake
                </h2>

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

              <span>
                Latitude
              </span>

              <strong>
                {selectedLake.latitude}°
              </strong>


              <span>
                Longitude
              </span>

              <strong>
                {selectedLake.longitude}°
              </strong>


              <span>
                Lake Area Change
              </span>

              <strong className="positive-value">
                ↑ {selectedLake.lake_area_change_pct}%
              </strong>

            </div>

          </div>


          {/* ================= RISK ASSESSMENT ================= */}

          <div className="card risk-card">

            <div className="card-heading">

              <div>

                <span className="card-label">
                  AI ANALYSIS
                </span>

                <h2>
                  Risk Assessment
                </h2>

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


        {/* ================= ENVIRONMENTAL METRICS ================= */}

        <EnvironmentalMetrics
          lake={selectedLake}
        />


        {/* ================= TREND CHART ================= */}

        <TrendChart
          lake={selectedLake}
        />


        {/* ================= RISK FACTORS ================= */}

        <RiskFactors
          lake={selectedLake}
        />


        {/* ================= FOOTER ================= */}

        <footer className="dashboard-footer">

          <div>

            <strong>
              HIMALAYAN SHIELD AI
            </strong>

            <span>
              Decision-support system for GLOF risk monitoring
            </span>

          </div>


          <div className="footer-disclaimer">

            Risk estimation only • Not an exact flood-time prediction

          </div>

        </footer>

      </main>


      {/* ================= SCROLL TO TOP ================= */}

      {showScrollTop && (

        <button
          className="scroll-top-button"
          onClick={scrollToTop}
          aria-label="Scroll to top"
        >
          <ArrowUp size={18} />
        </button>

      )}

    </div>
  );
}

export default App;