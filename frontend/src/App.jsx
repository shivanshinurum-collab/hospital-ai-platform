import React, { useEffect, useState } from "react";
import { apiRequest } from "./api";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "hospitals", label: "Hospitals & Branches" },
  { id: "doctors", label: "Doctors" },
  { id: "patients", label: "Patients" },
  { id: "appointments", label: "Appointments" },
  { id: "calls", label: "Call Logs & AI" },
];

export default function App() {
  const [user, setUser] = useState(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [tab, setTab] = useState("overview");

  const [hospitals, setHospitals] = useState([]);
  const [branches, setBranches] = useState([]);
  const [specializations, setSpecializations] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [patients, setPatients] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [calls, setCalls] = useState([]);

  // Forms state
  const [docForm, setDocForm] = useState({
    hospital: "",
    full_name: "",
    qualification: "",
    specialization: "",
    consultation_fee: "500",
    appointment_duration: "15",
  });
  const [editingDoctorId, setEditingDoctorId] = useState(null);

  const [patForm, setPatForm] = useState({
    hospital: "",
    full_name: "",
    phone_number: "",
    gender: "male",
  });
  const [patientSearch, setPatientSearch] = useState("");

  const [slotQuery, setSlotQuery] = useState({ doctor: "", branch: "", date: "" });
  const [availableSlots, setAvailableSlots] = useState([]);
  const [selectedPatient, setSelectedPatient] = useState("");

  const isAdmin =
    user?.is_superuser ||
    user?.memberships?.some((m) => m.role === "hospital_admin" && m.status === "active");

  async function loadDashboardData() {
    try {
      const [me, h, b, s, d, p, a, c] = await Promise.all([
        apiRequest("/auth/me/"),
        apiRequest("/hospitals/"),
        apiRequest("/branches/"),
        apiRequest("/specializations/"),
        apiRequest("/doctors/"),
        apiRequest("/patients/"),
        apiRequest("/appointments/"),
        apiRequest("/telephony/calls/"),
      ]);
      setUser(me);
      const hospList = h.results || h;
      setHospitals(hospList);
      setBranches(b.results || b);
      setSpecializations(s.results || s);
      setDoctors(d.results || d);
      setPatients(p.results || p);
      setAppointments(a.results || a);
      setCalls(c.results || c);
      if (hospList.length > 0) {
        setDocForm((prev) => ({ ...prev, hospital: prev.hospital || hospList[0].id }));
        setPatForm((prev) => ({ ...prev, hospital: prev.hospital || hospList[0].id }));
      }
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    if (localStorage.getItem("access_token")) {
      loadDashboardData();
    }
  }, []);

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    try {
      const data = await apiRequest("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem("access_token", data.access);
      localStorage.setItem("refresh_token", data.refresh);
      await loadDashboardData();
    } catch (err) {
      setError(err.message);
    }
  }

  function handleLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setUser(null);
  }

  async function handleSaveDoctor(e) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      if (editingDoctorId) {
        await apiRequest(`/doctors/${editingDoctorId}/`, {
          method: "PATCH",
          body: JSON.stringify(docForm),
        });
        setStatusMsg("Doctor updated.");
        setEditingDoctorId(null);
      } else {
        await apiRequest("/doctors/", {
          method: "POST",
          body: JSON.stringify(docForm),
        });
        setStatusMsg("Doctor created.");
      }
      setDocForm({ ...docForm, full_name: "", qualification: "" });
      await loadDashboardData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCreatePatient(e) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      await apiRequest("/patients/", {
        method: "POST",
        body: JSON.stringify(patForm),
      });
      setStatusMsg("Patient registered.");
      setPatForm({ ...patForm, full_name: "", phone_number: "" });
      await loadDashboardData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSearchPatients(e) {
    e.preventDefault();
    try {
      const res = await apiRequest(`/patients/?search=${encodeURIComponent(patientSearch)}`);
      setPatients(res.results || res);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleFetchSlots(e) {
    e.preventDefault();
    setError("");
    try {
      const res = await apiRequest(
        `/appointments/available-slots/?doctor=${slotQuery.doctor}&branch=${slotQuery.branch}&date=${slotQuery.date}`
      );
      setAvailableSlots(res.slots || []);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleBookSlot(slot) {
    if (!selectedPatient) {
      setError("Please select a patient before booking.");
      return;
    }
    setError("");
    setStatusMsg("");
    const doc = doctors.find((d) => d.id === slotQuery.doctor);
    try {
      await apiRequest("/appointments/", {
        method: "POST",
        body: JSON.stringify({
          hospital: doc.hospital,
          branch: slotQuery.branch,
          doctor: slotQuery.doctor,
          patient: selectedPatient,
          start_time: slot.start_time_utc,
          booking_source: "dashboard",
        }),
      });
      setStatusMsg("Appointment booked successfully.");
      setAvailableSlots([]);
      await loadDashboardData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCancelAppointment(id) {
    setError("");
    try {
      await apiRequest(`/appointments/${id}/cancel/`, {
        method: "POST",
        body: JSON.stringify({ cancellation_reason: "Cancelled from dashboard" }),
      });
      setStatusMsg("Appointment cancelled.");
      await loadDashboardData();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!user) {
    return (
      <div className="login-box">
        <h2>Hospital AI Platform</h2>
        {error && <p style={{ color: "red" }}>{error}</p>}
        <form onSubmit={handleLogin}>
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <button className="primary" type="submit" style={{ width: "100%" }}>Sign In</button>
        </form>
      </div>
    );
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <h2>Hospital AI SaaS</h2>
        <div style={{ fontSize: "0.8rem", color: "#94a3b8", marginBottom: 12 }}>
          {user.email} ({user.is_superuser ? "Platform Admin" : isAdmin ? "Hospital Admin" : "Staff"})
        </div>
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`nav-btn ${tab === t.id ? "active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
        <button className="nav-btn" onClick={handleLogout} style={{ marginTop: "auto", color: "#f87171" }}>
          Logout
        </button>
      </aside>

      <main className="main">
        {error && <div className="card" style={{ borderLeft: "4px solid #ef4444", color: "#b91c1c" }}>{error}</div>}
        {statusMsg && <div className="card" style={{ borderLeft: "4px solid #22c55e", color: "#15803d" }}>{statusMsg}</div>}

        {tab === "overview" && (
          <>
            <h1>Dashboard Overview</h1>
            <div className="grid">
              <div className="stat"><h3>Hospitals</h3><p>{hospitals.length}</p></div>
              <div className="stat"><h3>Branches</h3><p>{branches.length}</p></div>
              <div className="stat"><h3>Doctors</h3><p>{doctors.length}</p></div>
              <div className="stat"><h3>Patients</h3><p>{patients.length}</p></div>
              <div className="stat"><h3>Appointments</h3><p>{appointments.length}</p></div>
              <div className="stat"><h3>AI Calls</h3><p>{calls.length}</p></div>
            </div>
          </>
        )}

        {tab === "hospitals" && (
          <div className="card">
            <h2>Hospitals & Branches</h2>
            <table>
              <thead><tr><th>Hospital</th><th>Slug</th><th>Timezone</th><th>Status</th></tr></thead>
              <tbody>
                {hospitals.map((h) => (
                  <tr key={h.id}><td>{h.name}</td><td>{h.slug}</td><td>{h.timezone}</td><td>{h.status}</td></tr>
                ))}
              </tbody>
            </table>
            <h3 style={{ marginTop: 20 }}>Branches</h3>
            <table>
              <thead><tr><th>Branch</th><th>Hospital</th><th>City</th><th>Status</th></tr></thead>
              <tbody>
                {branches.map((b) => (
                  <tr key={b.id}><td>{b.name}</td><td>{b.hospital_name}</td><td>{b.city}</td><td>{b.is_active ? "Active" : "Inactive"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "doctors" && (
          <div className="card">
            <h2>Doctors</h2>
            {isAdmin && (
              <form onSubmit={handleSaveDoctor} style={{ marginBottom: 16 }}>
                <input
                  placeholder="Full Name"
                  value={docForm.full_name}
                  onChange={(e) => setDocForm({ ...docForm, full_name: e.target.value })}
                  required
                />
                <input
                  placeholder="Qualification"
                  value={docForm.qualification}
                  onChange={(e) => setDocForm({ ...docForm, qualification: e.target.value })}
                />
                <select
                  value={docForm.specialization}
                  onChange={(e) => setDocForm({ ...docForm, specialization: e.target.value })}
                  required
                >
                  <option value="">Select Specialization</option>
                  {specializations.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <input
                  type="number"
                  placeholder="Fee"
                  value={docForm.consultation_fee}
                  onChange={(e) => setDocForm({ ...docForm, consultation_fee: e.target.value })}
                />
                <button className="primary" type="submit">{editingDoctorId ? "Update Doctor" : "Add Doctor"}</button>
              </form>
            )}
            <table>
              <thead><tr><th>Name</th><th>Specialization</th><th>Hospital</th><th>Fee</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {doctors.map((d) => (
                  <tr key={d.id}>
                    <td>{d.full_name}</td><td>{d.specialization_name}</td><td>{d.hospital_name}</td>
                    <td>₹{d.consultation_fee}</td><td>{d.is_active ? "Active" : "Inactive"}</td>
                    <td>
                      {isAdmin && (
                        <button
                          onClick={() => {
                            setEditingDoctorId(d.id);
                            setDocForm({
                              hospital: d.hospital,
                              full_name: d.full_name,
                              qualification: d.qualification || "",
                              specialization: d.specialization,
                              consultation_fee: d.consultation_fee,
                              appointment_duration: d.appointment_duration,
                            });
                          }}
                        >
                          Edit
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "patients" && (
          <div className="card">
            <h2>Patients</h2>
            <form onSubmit={handleCreatePatient} style={{ marginBottom: 16 }}>
              <input
                placeholder="Patient Full Name"
                value={patForm.full_name}
                onChange={(e) => setPatForm({ ...patForm, full_name: e.target.value })}
                required
              />
              <input
                placeholder="Phone Number"
                value={patForm.phone_number}
                onChange={(e) => setPatForm({ ...patForm, phone_number: e.target.value })}
                required
              />
              <select value={patForm.gender} onChange={(e) => setPatForm({ ...patForm, gender: e.target.value })}>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </select>
              <button className="primary" type="submit">Register Patient</button>
            </form>
            <form onSubmit={handleSearchPatients} style={{ marginBottom: 16 }}>
              <input
                placeholder="Search by name or phone..."
                value={patientSearch}
                onChange={(e) => setPatientSearch(e.target.value)}
              />
              <button type="submit">Search</button>
            </form>
            <table>
              <thead><tr><th>Name</th><th>Phone</th><th>Hospital</th><th>Gender</th></tr></thead>
              <tbody>
                {patients.map((p) => (
                  <tr key={p.id}><td>{p.full_name}</td><td>{p.phone_number}</td><td>{p.hospital_name}</td><td>{p.gender || "-"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "appointments" && (
          <div className="card">
            <h2>Appointments & Slot Booking</h2>
            <form onSubmit={handleFetchSlots} style={{ marginBottom: 16 }}>
              <select value={selectedPatient} onChange={(e) => setSelectedPatient(e.target.value)}>
                <option value="">Select Patient</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>{p.full_name} ({p.phone_number})</option>
                ))}
              </select>
              <select value={slotQuery.doctor} onChange={(e) => setSlotQuery({ ...slotQuery, doctor: e.target.value })} required>
                <option value="">Select Doctor</option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>{d.full_name}</option>
                ))}
              </select>
              <select value={slotQuery.branch} onChange={(e) => setSlotQuery({ ...slotQuery, branch: e.target.value })} required>
                <option value="">Select Branch</option>
                {branches.map((b) => (
                  <option key={b.id} value={b.id}>{b.name}</option>
                ))}
              </select>
              <input type="date" value={slotQuery.date} onChange={(e) => setSlotQuery({ ...slotQuery, date: e.target.value })} required />
              <button className="primary" type="submit">Check Slots</button>
            </form>

            {availableSlots.length > 0 && (
              <div style={{ marginBottom: 16 }}>
                <strong>Available Slots: </strong>
                {availableSlots.map((s) => (
                  <button key={s.start_time_utc} onClick={() => handleBookSlot(s)} style={{ marginRight: 8 }}>
                    {s.start_time_local} - {s.end_time_local}
                  </button>
                ))}
              </div>
            )}

            <table>
              <thead><tr><th>Patient</th><th>Doctor</th><th>Branch</th><th>Local Time</th><th>Source</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {appointments.map((a) => (
                  <tr key={a.id}>
                    <td>{a.patient_name}</td><td>{a.doctor_name}</td><td>{a.branch_name}</td>
                    <td>{a.local_start_time}</td><td>{a.booking_source}</td><td>{a.status}</td>
                    <td>
                      {a.status !== "cancelled" && (
                        <button onClick={() => handleCancelAppointment(a.id)}>Cancel</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "calls" && (
          <div className="card">
            <h2>Call Logs & AI Transcripts</h2>
            <table>
              <thead><tr><th>Caller</th><th>Called DID</th><th>Hospital</th><th>Status</th><th>Duration</th></tr></thead>
              <tbody>
                {calls.map((c) => (
                  <tr key={c.id}>
                    <td>{c.caller_number}</td><td>{c.called_did}</td><td>{c.hospital_name}</td>
                    <td>{c.status}</td><td>{c.duration_seconds}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
