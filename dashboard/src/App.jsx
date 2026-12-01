import { useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";

const NYC_CENTER = [40.7128, -74.006];
const ALL = "All";

function countBy(rows, key) {
  const counts = {};
  for (const r of rows) counts[r[key]] = (counts[r[key]] || 0) + 1;
  return Object.entries(counts).sort((a, b) => b[1] - a[1]);
}

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [type, setType] = useState(ALL);
  const [borough, setBorough] = useState(ALL);

  useEffect(() => {
    fetch("/data/requests.json")
      .then((res) => {
        if (!res.ok) throw new Error("No data yet. Run the nyc_311 DAG in Airflow.");
        return res.json();
      })
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  const rows = data?.requests ?? [];
  const types = useMemo(() => countBy(rows, "type"), [rows]);
  const boroughs = useMemo(() => countBy(rows, "borough"), [rows]);

  const filtered = useMemo(
    () =>
      rows.filter(
        (r) => (type === ALL || r.type === type) && (borough === ALL || r.borough === borough)
      ),
    [rows, type, borough]
  );
  const topTypes = useMemo(() => countBy(filtered, "type").slice(0, 10), [filtered]);

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>NYC 311 Requests</h1>
        {error && <p className="error">{error}</p>}
        {data && (
          <>
            <p className="meta">
              Updated {new Date(data.generated_at).toLocaleString()}
            </p>
            <p className="total">{filtered.length.toLocaleString()} requests shown</p>

            <label>
              Complaint type
              <select value={type} onChange={(e) => setType(e.target.value)}>
                <option value={ALL}>All ({rows.length.toLocaleString()})</option>
                {types.map(([name, n]) => (
                  <option key={name} value={name}>
                    {name} ({n})
                  </option>
                ))}
              </select>
            </label>

            <label>
              Borough
              <select value={borough} onChange={(e) => setBorough(e.target.value)}>
                <option value={ALL}>All</option>
                {boroughs.map(([name, n]) => (
                  <option key={name} value={name}>
                    {name} ({n})
                  </option>
                ))}
              </select>
            </label>

            <h2>Top complaints</h2>
            <ol className="top">
              {topTypes.map(([name, n]) => (
                <li key={name}>
                  <span>{name}</span>
                  <span>{n.toLocaleString()}</span>
                </li>
              ))}
            </ol>

            <div className="legend">
              <span><i className="dot open" /> Open</span>
              <span><i className="dot closed" /> Closed</span>
            </div>
          </>
        )}
      </aside>

      <MapContainer center={NYC_CENTER} zoom={11} preferCanvas className="map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {filtered.map((r) => (
          <CircleMarker
            key={r.id}
            center={[r.lat, r.lon]}
            radius={3}
            pathOptions={{
              color: r.status === "Closed" ? "#6b7280" : "#dc2626",
              weight: 0,
              fillOpacity: 0.6,
            }}
          >
            <Popup>
              <strong>{r.type}</strong>
              <br />
              {r.descriptor}
              <br />
              {r.address}
              <br />
              {r.agency} · {r.status}
              <br />
              {new Date(r.created).toLocaleString()}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
