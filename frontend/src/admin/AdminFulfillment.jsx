import { useEffect, useState } from "react";

const API_URL = "https://samsecstore.onrender.com";

export default function AdminFulfillment({ token }) {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadOrders() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/admin/orders`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load fulfillment queue");
      setOrders(data.filter((order) => order.payment_status === "paid" || order.fulfillment_status !== "delivered"));
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (token) loadOrders();
  }, [token]);

  async function fulfillOrder(orderId) {
    try {
      const response = await fetch(`${API_URL}/admin/orders/${orderId}/fulfill`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.message || "Unable to process fulfillment");
      await loadOrders();
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function updateTracking(orderId, tracking) {
    if (!tracking) return;

    try {
      const response = await fetch(`${API_URL}/admin/orders/${orderId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ tracking_number: tracking }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to update tracking");
      await loadOrders();
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Fulfillment Control</h2>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {loading ? <p>Loading fulfillment queue…</p> : (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr>
              <th style={{ textAlign: "left" }}>Order</th>
              <th>Customer</th>
              <th>Payment</th>
              <th>Fulfillment</th>
              <th>Tracking</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((order) => (
              <tr key={order.id} style={{ borderTop: "1px solid #eee" }}>
                <td>#{order.id}</td>
                <td>{order.customer_id}</td>
                <td>{order.payment_status}</td>
                <td>{order.fulfillment_status}</td>
                <td>
                  <input
                    defaultValue={order.tracking_number || ""}
                    placeholder="Tracking number"
                    onBlur={(event) => updateTracking(order.id, event.target.value)}
                    style={{ width: 140, padding: 6 }}
                  />
                </td>
                <td>
                  <button onClick={() => fulfillOrder(order.id)}>Fulfill</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
