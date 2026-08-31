const API_BASE_URL = "http://localhost:8000";


// ================= COMMON REQUEST FUNCTION =================

async function request(endpoint, options = {}) {
  try {
    const response = await fetch(
      `${API_BASE_URL}${endpoint}`,
      options
    );

    if (!response.ok) {
      throw new Error(
        `API Error: ${response.status}`
      );
    }

    return await response.json();

  } catch (error) {
    console.error(
      `Request failed for ${endpoint}:`,
      error
    );

    throw error;
  }
}


// ================= GET ALL LAKES =================

export async function getLakes() {
  return request("/lakes");
}


// ================= GET SINGLE LAKE =================

export async function getLakeById(lakeId) {
  return request(`/lakes/${lakeId}`);
}


// ================= GET LAKE HISTORY =================

export async function getLakeHistory(lakeId) {
  return request(
    `/lakes/${lakeId}/history`
  );
}


// ================= GET LAKE RISK =================

export async function getRisk(lakeId) {
  return request(
    `/risk/${lakeId}`
  );
}


// ================= PREDICT RISK =================

export async function predictRisk(data) {
  return request("/predict", {

    method: "POST",

    headers: {
      "Content-Type": "application/json",
    },

    body: JSON.stringify(data),

  });
}