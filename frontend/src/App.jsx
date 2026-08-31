const API_BASE_URL = "http://localhost:8000";


/* =========================================
   GET ALL LAKES
   Used for:
   - Map markers
   - Dashboard statistics
========================================= */

export async function getLakes() {
  try {
    const response = await fetch(
      `${API_BASE_URL}/lakes`
    );

    if (!response.ok) {
      throw new Error(
        `Failed to fetch lakes: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {

    console.error(
      "Backend unavailable while fetching lakes:",
      error
    );

    return null;
  }
}


/* =========================================
   GET SINGLE LAKE DETAILS
   Used when user selects a lake
========================================= */

export async function getLakeById(lakeId) {
  try {
    const response = await fetch(
      `${API_BASE_URL}/lakes/${lakeId}`
    );

    if (!response.ok) {
      throw new Error(
        `Failed to fetch lake details: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {

    console.error(
      `Unable to fetch lake details for ${lakeId}:`,
      error
    );

    return null;
  }
}


/* =========================================
   GET LAKE HISTORY
   Used for:
   - Historical charts
   - Environmental trends
========================================= */

export async function getLakeHistory(lakeId) {
  try {
    const response = await fetch(
      `${API_BASE_URL}/lakes/${lakeId}/history`
    );

    if (!response.ok) {
      throw new Error(
        `Failed to fetch lake history: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {

    console.error(
      `Unable to fetch history for ${lakeId}:`,
      error
    );

    return null;
  }
}


/* =========================================
   GET STORED RISK DATA
   Used for:
   - Risk status
   - Risk probability
   - Risk explanation
========================================= */

export async function getRisk(lakeId) {
  try {
    const response = await fetch(
      `${API_BASE_URL}/risk/${lakeId}`
    );

    if (!response.ok) {
      throw new Error(
        `Failed to fetch risk data: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {

    console.error(
      `Unable to fetch risk data for ${lakeId}:`,
      error
    );

    return null;
  }
}


/* =========================================
   POST ML RISK PREDICTION
   Expected input:

   {
     lake_area_change_pct,
     slope_deg,
     distance_to_glacier_km,
     rainfall_30d_mm,
     temp_30d_c
   }
========================================= */

export async function predictRisk(data) {
  try {
    const response = await fetch(
      `${API_BASE_URL}/predict`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json"
        },

        body: JSON.stringify(data)
      }
    );

    if (!response.ok) {
      throw new Error(
        `Prediction request failed: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {

    console.error(
      "Risk prediction failed:",
      error
    );

    return null;
  }
}


/* =========================================
   BACKEND HEALTH CHECK
   Optional but useful for UI status
========================================= */

export async function checkBackendHealth() {
  try {
    const response = await fetch(
      `${API_BASE_URL}/`
    );

    if (!response.ok) {
      return false;
    }

    const data = await response.json();

    return data.status === "ok";

  } catch (error) {

    console.error(
      "Backend health check failed:",
      error
    );

    return false;
  }
}