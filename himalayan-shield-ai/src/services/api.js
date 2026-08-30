const API_BASE_URL = "http://localhost:8000";

export async function getLakes() {
try {
const response = await fetch(`${API_BASE_URL}/lakes`);

```
if (!response.ok) {
  throw new Error("Failed to fetch lakes");
}

return await response.json();
```

} catch (error) {
console.error("Backend unavailable. Using mock data.", error);
return null;
}
}

export async function getLakeById(lakeId) {
try {
const response = await fetch(
`${API_BASE_URL}/lakes/${lakeId}`
);

```
if (!response.ok) {
  throw new Error("Failed to fetch lake details");
}

return await response.json();
```

} catch (error) {
console.error("Unable to fetch lake details.", error);
return null;
}
}

export async function getRisk(lakeId) {
try {
const response = await fetch(
`${API_BASE_URL}/risk/${lakeId}`
);

```
if (!response.ok) {
  throw new Error("Failed to fetch risk data");
}

return await response.json();
```

} catch (error) {
console.error("Unable to fetch risk data.", error);
return null;
}
}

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

```
if (!response.ok) {
  throw new Error("Prediction request failed");
}

return await response.json();
```

} catch (error) {
console.error("Prediction failed.", error);
return null;
}
}
