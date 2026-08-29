import { useEffect, useState } from "react";

const API_URL = "https://samsecstore.onrender.com";

export default function AdminDashboard({ token }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboard() {
      if (!token) {
        setError("Admin not authenticated.");
        setLoading(false);
        return;
      }

      try {
        const response = await fetch(`${API_URL}/admin/dashboard`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Unable to load dashboard.");
        }

        setStats(data);
      } catch (caughtError) {
        setError(caughtError.message);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [token]);

  if (loading) return <p>Loading dashboard...</p>;
  if (error) return <p style={{ color: "crimson" }}>{error}</p>;

  return (
    <div style={{ padding: 24 }}>
      <h2>Admin Dashboard</h2>
      <div style={{ marginBottom: 18, padding: 12, borderRadius: 10, background: stats.automation_enabled ? "#e9f8ee" : "#f8ece9", border: `1px solid ${stats.automation_enabled ? "#bfe3ca" : "#e9c8c0"}` }}>
        <strong>Automation: {stats.automation_status || "ON"}</strong>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 16 }}>
        <StatCard label="Total revenue" value={`NGN ${Number(stats.total_revenue || 0).toLocaleString()}`} />
        <StatCard label="Total orders" value={stats.total_orders} />
        <StatCard label="Paid orders" value={stats.paid_orders} />
        <StatCard label="Pending payments" value={stats.pending_payments} />
        <StatCard label="Pending fulfillment" value={stats.pending_fulfillment} />
        <StatCard label="Processing" value={stats.processing_orders || 0} />
        <StatCard label="Shipped" value={stats.shipped_orders || 0} />
        <StatCard label="Delivered" value={stats.completed_orders} />
        <StatCard label="Failed fulfillment" value={stats.failed_fulfillment || 0} />
        <StatCard label="Estimated profit" value={`NGN ${Number(stats.estimated_profit || 0).toLocaleString()}`} />
      </div>

      <h3 style={{ marginTop: 32 }}>Recent orders</h3>
      <ul>
        {(stats.recent_orders || []).map((order) => (
          <li key={order.id}>
            Order #{order.id} — {order.payment_status} / {order.fulfillment_status} — NGN {Number(order.total_amount || 0).toLocaleString()}
          </li>
        ))}
      </ul>
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 16 }}>
      <small>{label}</small>
      <h3>{value}</h3>
    </div>
  );
}
