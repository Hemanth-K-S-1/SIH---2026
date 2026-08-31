import { useState, useEffect } from "react";
import { ArrowUp, Palette } from "lucide-react";

import "./index.css";

import { lakes as mockLakes } from "./data/mockLakes";

import {
  getLakes,
  getLakeById,
} from "./services/api";

import HimalayanMap from "./components/HimalayanMap";
import EnvironmentalMetrics from "./components/EnvironmentalMetrics";
import RiskFactors from "./components/RiskFactors";
import TrendChart from "./components/TrendChart";
import AlertPanel from "./components/AlertPanel";
import DashboardStats from "./components/DashboardStats";


/* =========================================
   NORMALIZE BACKEND DATA
========================================= */

function normalizeLake(lake) {
  return {
    ...lake,

    // Backend uses "name", frontend uses "lake_name"
    lake_name: lake.name || lake.lake_name || "Unknown Lake",

    // Default risk values
    risk_score: lake.risk_score ?? 0,

    risk_level: lake.risk_level || "SAFE",

    // Environmental values
    lake_area_change_pct:
      lake.lake_area_change_pct ?? 0,

    rainfall_7d_mm:
      lake.rainfall_7d_mm ?? 0,

    rainfall_30d_mm:
      lake.rainfall_30d_mm ?? 0,

    temp_7d_c:
      lake.temp_7d_c ?? 0,

    temp_30d_c:
      lake.temp_30d_c ?? 0,

    // Normalize explanation
    explanation:
      Array.isArray(lake.explanation)
        ? lake.explanation
        : lake.explanation
        ? [lake.explanation]
        : [],
  };
}


/* =========================================
   MAIN APP
========================================= */

function App() {

  const [lakes, setLakes] = useState([]);

  const [selectedLake, setSelectedLake] =
    useState(null);

  const [loading, setLoading] =
    useState(true);

  const [backendConnected, setBackendConnected] =
    useState(false);

  const [currentTime, setCurrentTime] =
    useState(new Date());

  const [showScrollTop, setShowScrollTop] =
    useState(false);

  // Theme toggle
  const [colorTheme, setColorTheme] =
    useState(false);


  /* =========================================
     LOAD LAKES FROM BACKEND
  ========================================= */

  useEffect(() => {

    async function loadLakes() {

      try {

        setLoading(true);

        const data = await getLakes();

        if (data && data.length > 0) {

          const normalizedLakes =
            data.map(normalizeLake);

          setLakes(normalizedLakes);

          setSelectedLake(
            normalizedLakes[0]
          );

          setBackendConnected(true);

          console.log(
            "Backend connected successfully"
          );

          console.log(
            "Lake data:",
            normalizedLakes
          );

        } else {

          throw new Error(
            "No lake data received"
          );

        }

      } catch (error) {

        console.error(
          "Backend unavailable. Using fallback data:",
          error
        );

        const fallbackLakes =
          mockLakes.map(normalizeLake);

        setLakes(fallbackLakes);

        setSelectedLake(
          fallbackLakes[0]
        );

        setBackendConnected(false);

      } finally {

        setLoading(false);

      }

    }

    loadLakes();

  }, []);


  /* =========================================
     LIVE CLOCK
  ========================================= */

  useEffect(() => {

    const timer = setInterval(() => {

      setCurrentTime(
        new Date()
      );

    }, 1000);

    return () =>
      clearInterval(timer);

  }, []);


  /* =========================================
     SCROLL BUTTON
  ========================================= */

  useEffect(() => {

    const handleScroll = () => {

      setShowScrollTop(
        window.scrollY > 400
      );

    };

    window.addEventListener(
      "scroll",
      handleScroll
    );

    return () => {

      window.removeEventListener(
        "scroll",
        handleScroll
      );

    };

  }, []);


  /* =========================================
     SELECT LAKE
  ========================================= */

  const handleSelectLake = async (lake) => {

    try {

      // Immediately show selected lake
      setSelectedLake(
        normalizeLake(lake)
      );

      // Fetch complete lake details
      const detailedLake =
        await getLakeById(
          lake.lake_id
        );

      // Only update if backend returns data
      if (detailedLake) {

        const normalizedDetail =
          normalizeLake(detailedLake);

        setSelectedLake(
          (previousLake) => ({

            ...previousLake,

            ...normalizedDetail,

          })
        );

      }

    } catch (error) {

      console.error(
        "Could not fetch complete lake details:",
        error
      );

      // Keep basic lake data
      setSelectedLake(
        normalizeLake(lake)
      );

    }

  };


  /* =========================================
     SCROLL TO TOP
  ========================================= */

  const scrollToTop = () => {

    window.scrollTo({

      top: 0,

      behavior: "smooth"

    });

  };


  /* =========================================
     DATE FORMAT
  ========================================= */

  const formattedDate =
    currentTime.toLocaleDateString(
      "en-IN",
      {

        day: "2-digit",

        month: "short",

        year: "numeric"

      }
    );


  /* =========================================
     TIME FORMAT
  ========================================= */

  const formattedTime =
    currentTime.toLocaleTimeString(
      "en-IN",
      {

        hour: "2-digit",

        minute: "2-digit",

        second: "2-digit",

        hour12: true

      }
    );


  /* =========================================
     CRITICAL COUNT
  ========================================= */

  const criticalCount =
    lakes.filter(

      (lake) =>
        lake.risk_level === "CRITICAL"

    ).length;


  /* =========================================
     LOADING SCREEN
  ========================================= */

  if (loading) {

    return (

      <div
        style={{

          minHeight: "100vh",

          display: "flex",

          alignItems: "center",

          justifyContent: "center",

          background: "#07111f",

          color: "white",

          fontSize: "18px"

        }}
      >

        🛰️ Loading Himalayan lake intelligence...

      </div>

    );

  }


  /* =========================================
     NO DATA
  ========================================= */

  if (!selectedLake) {

    return (

      <div
        style={{

          minHeight: "100vh",

          display: "flex",

          alignItems: "center",

          justifyContent: "center",

          background: "#07111f",

          color: "white"

        }}
      >

        No lake data available.

      </div>

    );

  }


  /* =========================================
     MAIN UI
  ========================================= */

  return (

    <div
      className={`app ${
        colorTheme
          ? "color-theme"
          : ""
      }`}
    >


      {/* ================= HEADER ================= */}

      <header className="navbar">

        <div className="brand">

          <div className="brand-icon">
            🏔️
          </div>

          <div>

            <h1>
              HIMALAYAN SHIELD AI
            </h1>

            <p>
              GLOF EARLY WARNING & RISK MONITORING SYSTEM
            </p>

          </div>

        </div>


        <div className="header-right">


          {/* SYSTEM STATUS */}

          <div className="monitoring-status">

            <span className="status-dot"></span>

            <div>

              <strong>
                {backendConnected
                  ? "SYSTEM ACTIVE"
                  : "DEMO MODE"}
              </strong>

              <small>

                {backendConnected
                  ? "Monitoring Network Online"
                  : "Using Local Data"}

              </small>

            </div>

          </div>


          <div className="header-divider"></div>


          {/* DATE & TIME */}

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

            onClick={() =>
              setColorTheme(!colorTheme)
            }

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
              {criticalCount > 1
                ? "s"
                : ""}

            </span>

          )}

        </div>

      </div>


      {/* ================= MAIN DASHBOARD ================= */}

      <main className="dashboard">


        {/* TOP STATISTICS */}

        <DashboardStats
          lakes={lakes}
        />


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


            {/* MAP LEGEND */}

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

            onSelectLake={handleSelectLake}

          />

        </section>


        {/* ================= ALERT PANEL ================= */}

        <AlertPanel
          lake={selectedLake}
        />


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
                📍 {selectedLake.region || "Himalayan Region"}
              </p>

            </div>


            <div className="coordinates">


              <span>
                Latitude
              </span>

              <strong>
                {selectedLake.latitude ?? "N/A"}°
              </strong>


              <span>
                Longitude
              </span>

              <strong>
                {selectedLake.longitude ?? "N/A"}°
              </strong>


              <span>
                Lake Area Change
              </span>

              <strong className="positive-value">

                {selectedLake.lake_area_change_pct >= 0
                  ? "↑"
                  : "↓"}{" "}

                {Math.abs(
                  selectedLake.lake_area_change_pct ?? 0
                )}%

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

                {selectedLake.risk_source === "GIS_DEMO_FALLBACK"
                  ? "GIS FALLBACK"
                  : "ML MODEL"}

              </span>

            </div>


            {/* RISK SCORE */}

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

                {selectedLake.risk_score ?? 0}%

              </span>

            </div>


            {/* RISK STATUS */}

            <div

              className={`risk-status ${
                (selectedLake.risk_level || "SAFE")
                  .toLowerCase()
              }`}

            >

              {selectedLake.risk_level === "CRITICAL" && "🔴"}

              {selectedLake.risk_level === "WARNING" && "🟡"}

              {selectedLake.risk_level === "SAFE" && "🟢"}

              {" "}

              {selectedLake.risk_level || "SAFE"}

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


/* =========================================
   EXPORT APP
========================================= */

export default App;