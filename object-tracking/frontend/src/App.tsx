import { useState, useEffect, useRef, useCallback } from "react"
import axios from "axios"

const API = "http://localhost:8000"

// ── Types ─────────────────────────────────────────────────────────────────────
type Tab = "dashboard" | "upload" | "cameras" | "alerts" | "logs"

interface Alert {
  type: string; class: string; count: number
  message: string; camera: string; time: string
}

interface CamStatus {
  running: boolean; name: string
  counts: Record<string, number>; tracked: number
}

// ── Helpers ───────────────────────────────────────────────────────────────────
const Badge = ({ label, color }: { label: string; color: string }) => (
  <span style={{
    background: color + "22", color, border: `1px solid ${color}44`,
    borderRadius: 12, padding: "1px 8px", fontSize: 11, fontWeight: 600
  }}>{label}</span>
)

const Card = ({ title, children, style = {} }: any) => (
  <div style={{
    background: "var(--bg2)", border: "1px solid var(--border)",
    borderRadius: 10, padding: 18, ...style
  }}>
    {title && <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1 }}>{title}</div>}
    {children}
  </div>
)

const StatCard = ({ label, value, color = "var(--blue)" }: any) => (
  <Card>
    <div style={{ color: "var(--muted)", fontSize: 12, marginBottom: 4 }}>{label}</div>
    <div style={{ color, fontSize: 28, fontWeight: 700 }}>{value}</div>
  </Card>
)

// ── Dashboard Tab ─────────────────────────────────────────────────────────────
function Dashboard({ camStatus, alerts }: { camStatus: Record<string, CamStatus>, alerts: Alert[] }) {
  const activeCams = Object.values(camStatus).filter(c => c.running).length
  const totalAlerts = alerts.length
  const totalObjects = Object.values(camStatus).reduce((s, c) => s + Object.values(c.counts).reduce((a, b) => a + b, 0), 0)

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14 }}>
        <StatCard label="Active Cameras" value={activeCams} color="var(--green)" />
        <StatCard label="Objects Detected" value={totalObjects} color="var(--blue)" />
        <StatCard label="Total Alerts" value={totalAlerts} color="var(--red)" />
        <StatCard label="Cameras Total" value={Object.keys(camStatus).length} color="var(--purple)" />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
        <Card title="Camera Status">
          {Object.keys(camStatus).length === 0
            ? <div style={{ color: "var(--muted)" }}>No cameras configured yet. Add a camera in the Cameras tab.</div>
            : Object.entries(camStatus).map(([id, s]) => (
              <div key={id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 0", borderBottom: "1px solid var(--border)" }}>
                <div>
                  <span style={{ fontWeight: 600 }}>{s.name || id}</span>
                  <span style={{ color: "var(--muted)", marginLeft: 8, fontSize: 12 }}>{id}</span>
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  {Object.entries(s.counts).map(([cls, cnt]) => (
                    <Badge key={cls} label={`${cls}: ${cnt}`} color={cls === "person" ? "var(--green)" : "var(--blue)"} />
                  ))}
                  <Badge label={s.running ? "LIVE" : "OFF"} color={s.running ? "var(--green)" : "var(--muted)"} />
                </div>
              </div>
            ))
          }
        </Card>

        <Card title="Recent Alerts">
          {alerts.length === 0
            ? <div style={{ color: "var(--muted)" }}>No alerts yet.</div>
            : alerts.slice(0, 8).map((a, i) => (
              <div key={i} style={{ display: "flex", gap: 10, padding: "7px 0", borderBottom: "1px solid var(--border)", alignItems: "flex-start" }}>
                <div style={{ color: "var(--red)", fontSize: 16, marginTop: 1 }}>⚠</div>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 600 }}>{a.message}</div>
                  <div style={{ fontSize: 11, color: "var(--muted)" }}>{a.camera} · {new Date(a.time).toLocaleTimeString()}</div>
                </div>
              </div>
            ))
          }
        </Card>
      </div>
    </div>
  )
}

// ── Upload Tab ────────────────────────────────────────────────────────────────
function UploadTab() {
  const [file, setFile] = useState<File | null>(null)
  const [cameraId, setCameraId] = useState("upload_1")
  const [ownerEmail, setOwnerEmail] = useState("")
  const [policeEmail, setPoliceEmail] = useState("")
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState("")

  const isVideo = file && (file.type.startsWith("video/") || file.name.match(/\.(mp4|avi|mov|mkv)$/i))
  const isImage = file && file.type.startsWith("image/")

  const handleUpload = async () => {
    if (!file) return
    setLoading(true); setError(""); setResult(null)
    const form = new FormData()
    form.append("file", file)
    form.append("camera_id", cameraId)
    form.append("owner_email", ownerEmail)
    form.append("police_email", policeEmail)

    try {
      const endpoint = isVideo ? "/upload/video" : "/upload/image"
      const res = await axios.post(API + endpoint, form, { timeout: 300000 })
      setResult(res.data)
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: "flex", gap: 20 }}>
      <Card title="Upload File" style={{ flex: 1 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 4 }}>File (image or video)</label>
            <input type="file" accept="image/*,video/*" onChange={e => { setFile(e.target.files?.[0] || null); setResult(null) }} />
          </div>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 4 }}>Camera ID</label>
            <input value={cameraId} onChange={e => setCameraId(e.target.value)} placeholder="e.g. cam_entrance" />
          </div>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 4 }}>Owner Email (for alerts)</label>
            <input value={ownerEmail} onChange={e => setOwnerEmail(e.target.value)} placeholder="owner@example.com" />
          </div>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 4 }}>Police Email (for alerts)</label>
            <input value={policeEmail} onChange={e => setPoliceEmail(e.target.value)} placeholder="police@station.gov" />
          </div>

          {file && (
            <div style={{ background: "var(--bg3)", borderRadius: 6, padding: "8px 12px", fontSize: 13 }}>
              <span style={{ color: "var(--muted)" }}>Selected: </span>
              <span>{file.name}</span>
              <span style={{ color: "var(--muted)", marginLeft: 8 }}>({(file.size / 1024 / 1024).toFixed(1)} MB)</span>
              <Badge label={isVideo ? "VIDEO" : "IMAGE"} color={isVideo ? "var(--purple)" : "var(--blue)"} />
            </div>
          )}

          <button className="btn-primary" onClick={handleUpload} disabled={!file || loading}>
            {loading ? (isVideo ? "Processing video..." : "Detecting objects...") : "Upload & Detect"}
          </button>

          {error && <div style={{ color: "var(--red)", fontSize: 13 }}>Error: {error}</div>}
        </div>
      </Card>

      <Card title="Detection Result" style={{ flex: 1.5, minHeight: 300 }}>
        {!result && !loading && (
          <div style={{ color: "var(--muted)", textAlign: "center", marginTop: 60 }}>
            Upload a file to see detection results
          </div>
        )}
        {loading && (
          <div style={{ color: "var(--muted)", textAlign: "center", marginTop: 60 }}>
            <div style={{ fontSize: 32, marginBottom: 12 }}>🔍</div>
            Running YOLO + DeepSORT...
          </div>
        )}
        {result && (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {result.image_b64 && (
              <img src={`data:image/jpeg;base64,${result.image_b64}`}
                style={{ width: "100%", borderRadius: 8, border: "1px solid var(--border)" }}
                alt="Detection result"
              />
            )}
            <div>
              <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>DETECTED OBJECTS</div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {Object.entries(result.counts || {}).map(([cls, cnt]: any) => (
                  <Badge key={cls} label={`${cls}: ${cnt}`} color="var(--green)" />
                ))}
                {Object.keys(result.counts || {}).length === 0 && (
                  <span style={{ color: "var(--muted)" }}>No objects detected</span>
                )}
              </div>
            </div>
            {result.alerts?.length > 0 && (
              <div>
                <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>ALERTS FIRED</div>
                {result.alerts.map((a: Alert, i: number) => (
                  <div key={i} style={{ color: "var(--red)", fontSize: 13 }}>⚠ {a.message}</div>
                ))}
              </div>
            )}
            {result.total_frames && (
              <div style={{ color: "var(--muted)", fontSize: 12 }}>
                Processed {result.total_frames} frames · {result.alerts_fired} alerts fired
              </div>
            )}
            {Object.keys(result.history || {}).length > 0 && (
              <div>
                <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>TRACKING HISTORY</div>
                {Object.entries(result.history).map(([id, info]: any) => (
                  <div key={id} style={{ display: "flex", justifyContent: "space-between", padding: "4px 0", fontSize: 12 }}>
                    <span>ID #{id} — {info.class}</span>
                    <span style={{ color: "var(--muted)" }}>seen {info.appearances}x</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  )
}

// ── Cameras Tab ───────────────────────────────────────────────────────────────
function CamerasTab({ onRefresh }: { onRefresh: () => void }) {
  const [cameras, setCameras] = useState<any[]>([])
  const [form, setForm] = useState({ camera_id: "", name: "", location: "", source: "0", owner_email: "", police_email: "" })
  const [liveStatus, setLiveStatus] = useState<Record<string, any>>({})
  const [msg, setMsg] = useState("")

  const loadCameras = async () => {
    const r = await axios.get(API + "/cameras/").catch(() => ({ data: [] }))
    setCameras(r.data)
  }

  const loadStatus = async () => {
    const r = await axios.get(API + "/stream/status").catch(() => ({ data: {} }))
    setLiveStatus(r.data)
  }

  useEffect(() => {
    loadCameras(); loadStatus()
    const t = setInterval(loadStatus, 3000)
    return () => clearInterval(t)
  }, [])

  const handleAdd = async () => {
    await axios.post(API + "/cameras/", form)
    setMsg("Camera added!")
    loadCameras()
    setTimeout(() => setMsg(""), 2000)
  }

  const handleStart = async (cam: any) => {
    await axios.post(API + "/stream/start", {
      camera_id: cam.camera_id, source: cam.source,
      owner_email: cam.owner_email, police_email: cam.police_email,
      camera_name: cam.name
    }).catch(e => setMsg("Error: " + (e.response?.data?.detail || e.message)))
    loadStatus(); onRefresh()
  }

  const handleStop = async (camera_id: string) => {
    await axios.post(API + `/stream/stop/${camera_id}`).catch(() => {})
    loadStatus(); onRefresh()
  }

  return (
    <div style={{ display: "flex", gap: 20 }}>
      <Card title="Add Camera" style={{ flex: 1 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {[
            ["camera_id", "Camera ID", "cam_entrance"],
            ["name", "Display Name", "Entrance Camera"],
            ["location", "Location", "Main Gate"],
            ["source", "Source (0=webcam, or URL)", "0"],
            ["owner_email", "Owner Email", "owner@example.com"],
            ["police_email", "Police Email", "police@station.gov"],
          ].map(([key, label, ph]) => (
            <div key={key}>
              <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 3 }}>{label}</label>
              <input value={(form as any)[key]} onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))} placeholder={ph as string} />
            </div>
          ))}
          <button className="btn-primary" onClick={handleAdd} disabled={!form.camera_id || !form.name}>Add Camera</button>
          {msg && <div style={{ color: "var(--green)", fontSize: 13 }}>{msg}</div>}
        </div>
      </Card>

      <Card title="Camera List" style={{ flex: 2 }}>
        {cameras.length === 0
          ? <div style={{ color: "var(--muted)" }}>No cameras added yet.</div>
          : cameras.map(cam => {
            const status = liveStatus[cam.camera_id]
            const isLive = status?.running
            return (
              <div key={cam.camera_id} style={{
                display: "flex", justifyContent: "space-between", alignItems: "center",
                padding: "12px 0", borderBottom: "1px solid var(--border)"
              }}>
                <div>
                  <div style={{ fontWeight: 600 }}>{cam.name}</div>
                  <div style={{ fontSize: 12, color: "var(--muted)" }}>{cam.location} · {cam.camera_id} · Source: {cam.source}</div>
                  {isLive && (
                    <div style={{ fontSize: 12, marginTop: 4, display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {Object.entries(status.counts || {}).map(([cls, cnt]: any) => (
                        <Badge key={cls} label={`${cls}: ${cnt}`} color="var(--green)" />
                      ))}
                    </div>
                  )}
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <Badge label={isLive ? "LIVE" : "OFF"} color={isLive ? "var(--green)" : "var(--muted)"} />
                  {isLive
                    ? <button className="btn-danger" onClick={() => handleStop(cam.camera_id)}>Stop</button>
                    : <button className="btn-success" onClick={() => handleStart(cam)}>Start</button>
                  }
                  {isLive && (
                    <a href={`${API}/stream/live/${cam.camera_id}`} target="_blank" rel="noreferrer">
                      <button className="btn-ghost">Live Feed ↗</button>
                    </a>
                  )}
                </div>
              </div>
            )
          })
        }
      </Card>
    </div>
  )
}

// ── Alerts Tab ────────────────────────────────────────────────────────────────
function AlertsTab() {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [testEmail, setTestEmail] = useState("")
  const [smtpUser, setSmtpUser] = useState("")
  const [smtpPass, setSmtpPass] = useState("")
  const [msg, setMsg] = useState("")

  useEffect(() => {
    const load = async () => {
      const r = await axios.get(API + "/alerts/history").catch(() => ({ data: [] }))
      setAlerts(r.data)
    }
    load()
    const t = setInterval(load, 5000)
    return () => clearInterval(t)
  }, [])

  const handleConfigEmail = async () => {
    await axios.post(API + "/alerts/configure-email", {
      smtp_user: smtpUser, smtp_pass: smtpPass
    }).catch(() => {})
    setMsg("Email configured!"); setTimeout(() => setMsg(""), 2000)
  }

  const handleTestEmail = async () => {
    const r = await axios.post(API + `/alerts/test-email?to=${testEmail}`).catch(() => ({ data: { sent: false } }))
    setMsg(r.data.sent ? "Test email sent!" : "Email not configured — check SMTP settings")
    setTimeout(() => setMsg(""), 3000)
  }

  return (
    <div style={{ display: "flex", gap: 20 }}>
      <Card title="Email Configuration" style={{ flex: 1 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 3 }}>Gmail Address</label>
            <input value={smtpUser} onChange={e => setSmtpUser(e.target.value)} placeholder="your_email@gmail.com" />
          </div>
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 3 }}>App Password</label>
            <input type="password" value={smtpPass} onChange={e => setSmtpPass(e.target.value)} placeholder="Gmail app password" />
          </div>
          <button className="btn-primary" onClick={handleConfigEmail} disabled={!smtpUser || !smtpPass}>Save Email Config</button>
          <hr style={{ borderColor: "var(--border)" }} />
          <div>
            <label style={{ color: "var(--muted)", fontSize: 12, display: "block", marginBottom: 3 }}>Test Email Address</label>
            <input value={testEmail} onChange={e => setTestEmail(e.target.value)} placeholder="test@example.com" />
          </div>
          <button className="btn-amber" onClick={handleTestEmail} disabled={!testEmail}>Send Test Email</button>
          {msg && <div style={{ color: "var(--green)", fontSize: 13 }}>{msg}</div>}

          <div style={{ background: "var(--bg3)", borderRadius: 6, padding: 12, fontSize: 12, color: "var(--muted)" }}>
            💡 Use Gmail App Password (not your regular password). Enable 2FA in Gmail → Security → App Passwords.
          </div>
        </div>
      </Card>

      <Card title={`Alert History (${alerts.length})`} style={{ flex: 2 }}>
        {alerts.length === 0
          ? <div style={{ color: "var(--muted)" }}>No alerts fired yet.</div>
          : alerts.map((a, i) => (
            <div key={i} style={{
              display: "flex", gap: 12, padding: "10px 0",
              borderBottom: "1px solid var(--border)", alignItems: "flex-start"
            }}>
              <div style={{
                background: "var(--red)", borderRadius: 6, padding: "2px 8px",
                fontSize: 11, color: "#fff", fontWeight: 700, whiteSpace: "nowrap"
              }}>{a.type.toUpperCase()}</div>
              <div>
                <div style={{ fontWeight: 600 }}>{a.message}</div>
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  Camera: {a.camera} · {a.count} {a.class}(s) · {new Date(a.time).toLocaleString()}
                </div>
              </div>
            </div>
          ))
        }
      </Card>
    </div>
  )
}

// ── Logs Tab ──────────────────────────────────────────────────────────────────
function LogsTab() {
  const [summary, setSummary] = useState<any>({})
  const [history, setHistory] = useState<any>({})

  useEffect(() => {
    const load = async () => {
      const s = await axios.get(API + "/logs/summary").catch(() => ({ data: {} }))
      const h = await axios.get(API + "/logs/detections").catch(() => ({ data: {} }))
      setSummary(s.data); setHistory(h.data)
    }
    load()
    const t = setInterval(load, 5000)
    return () => clearInterval(t)
  }, [])

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <Card title="Object Count Summary by Camera">
        {Object.keys(summary).length === 0
          ? <div style={{ color: "var(--muted)" }}>No detections yet.</div>
          : Object.entries(summary).map(([camId, classes]: any) => (
            <div key={camId} style={{ marginBottom: 16 }}>
              <div style={{ fontWeight: 600, marginBottom: 8 }}>📷 {camId}</div>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                {Object.entries(classes).map(([cls, data]: any) => (
                  <div key={cls} style={{
                    background: "var(--bg3)", border: "1px solid var(--border)",
                    borderRadius: 8, padding: "8px 14px", minWidth: 120
                  }}>
                    <div style={{ fontWeight: 600, textTransform: "capitalize" }}>{cls}</div>
                    <div style={{ color: "var(--blue)", fontSize: 20, fontWeight: 700 }}>{data.count}</div>
                    <div style={{ color: "var(--muted)", fontSize: 11 }}>{data.total_appearances} appearances</div>
                  </div>
                ))}
              </div>
            </div>
          ))
        }
      </Card>

      <Card title="Tracking History (Unique Objects)">
        {Object.keys(history).length === 0
          ? <div style={{ color: "var(--muted)" }}>No tracking data yet.</div>
          : Object.entries(history).map(([camId, objects]: any) => (
            <div key={camId} style={{ marginBottom: 16 }}>
              <div style={{ fontWeight: 600, marginBottom: 8 }}>📷 {camId}</div>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr style={{ color: "var(--muted)", fontSize: 11, textTransform: "uppercase" }}>
                    <th style={{ textAlign: "left", padding: "6px 0" }}>ID</th>
                    <th style={{ textAlign: "left", padding: "6px 0" }}>Class</th>
                    <th style={{ textAlign: "left", padding: "6px 0" }}>Appearances</th>
                    <th style={{ textAlign: "left", padding: "6px 0" }}>First Seen</th>
                    <th style={{ textAlign: "left", padding: "6px 0" }}>Last Seen</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(objects).map(([objId, info]: any) => (
                    <tr key={objId} style={{ borderTop: "1px solid var(--border)" }}>
                      <td style={{ padding: "7px 0" }}>#{objId}</td>
                      <td style={{ padding: "7px 0" }}>
                        <Badge label={info.class} color="var(--blue)" />
                      </td>
                      <td style={{ padding: "7px 0" }}>{info.appearances}</td>
                      <td style={{ padding: "7px 0", color: "var(--muted)", fontSize: 12 }}>{new Date(info.first_seen).toLocaleTimeString()}</td>
                      <td style={{ padding: "7px 0", color: "var(--muted)", fontSize: 12 }}>{new Date(info.last_seen).toLocaleTimeString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))
        }
      </Card>
    </div>
  )
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [tab, setTab] = useState<Tab>("dashboard")
  const [camStatus, setCamStatus] = useState<Record<string, CamStatus>>({})
  const [alerts, setAlerts] = useState<Alert[]>([])

  const refresh = useCallback(async () => {
    const s = await axios.get(API + "/stream/status").catch(() => ({ data: {} }))
    const a = await axios.get(API + "/alerts/history").catch(() => ({ data: [] }))
    setCamStatus(s.data); setAlerts(a.data)
  }, [])

  useEffect(() => {
    refresh()
    const t = setInterval(refresh, 4000)
    return () => clearInterval(t)
  }, [refresh])

  const tabs: { key: Tab; label: string; icon: string }[] = [
    { key: "dashboard", label: "Dashboard", icon: "◈" },
    { key: "upload",    label: "Upload",    icon: "↑" },
    { key: "cameras",   label: "Cameras",   icon: "📷" },
    { key: "alerts",    label: "Alerts",    icon: "⚠" },
    { key: "logs",      label: "Logs",      icon: "≡" },
  ]

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      {/* Sidebar */}
      <div style={{
        width: 220, background: "var(--bg2)", borderRight: "1px solid var(--border)",
        display: "flex", flexDirection: "column", padding: "20px 0"
      }}>
        <div style={{ padding: "0 20px 24px" }}>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--text)" }}>Object Tracking</div>
          <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 2 }}>YOLO + DeepSORT</div>
        </div>

        {tabs.map(t => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              background: tab === t.key ? "var(--bg3)" : "transparent",
              color: tab === t.key ? "var(--text)" : "var(--muted)",
              borderRadius: 0, textAlign: "left",
              padding: "10px 20px", display: "flex", alignItems: "center", gap: 10,
              borderLeft: tab === t.key ? "2px solid var(--blue)" : "2px solid transparent",
              fontWeight: tab === t.key ? 600 : 400
            }}
          >
            <span>{t.icon}</span> {t.label}
            {t.key === "alerts" && alerts.length > 0 && (
              <span style={{
                background: "var(--red)", color: "#fff",
                borderRadius: 10, padding: "0 6px", fontSize: 10, marginLeft: "auto"
              }}>{alerts.length}</span>
            )}
          </button>
        ))}

        <div style={{ marginTop: "auto", padding: "20px", fontSize: 11, color: "var(--muted)" }}>
          <div>Backend: <a href="http://localhost:8000/docs" target="_blank" style={{ color: "var(--blue)" }}>localhost:8000</a></div>
          <div style={{ marginTop: 4 }}>Active cameras: {Object.values(camStatus).filter(c => c.running).length}</div>
        </div>
      </div>

      {/* Main Content */}
      <div style={{ flex: 1, padding: 28, overflowY: "auto" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <h1 style={{ fontSize: 22, fontWeight: 600 }}>
            {tabs.find(t => t.key === tab)?.label}
          </h1>
          <button className="btn-ghost" onClick={refresh} style={{ fontSize: 13 }}>↻ Refresh</button>
        </div>

        {tab === "dashboard" && <Dashboard camStatus={camStatus} alerts={alerts} />}
        {tab === "upload"    && <UploadTab />}
        {tab === "cameras"   && <CamerasTab onRefresh={refresh} />}
        {tab === "alerts"    && <AlertsTab />}
        {tab === "logs"      && <LogsTab />}
      </div>
    </div>
  )
}
