import { useEffect, useState } from "react";

const API_URL = "https://samsecstore.onrender.com";

export default function AdminOrders({ token }) {
  const [orders, setOrders] = useState([]);
  const [selectedOrder, setSelectedOrder] = useState(null);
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
      if (!response.ok) throw new Error(data.detail || "Unable to load orders");
      setOrders(data);
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (token) loadOrders();
  }, [token]);

  async function openOrder(orderId) {
    try {
      const response = await fetch(`${API_URL}/admin/orders/${orderId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load order details");
      setSelectedOrder(data);
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function verifyPayment(order) {
    try {
      const response = await fetch(`${API_URL}/payments/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          gateway: "paystack",
          order_id: order.id,
          reference: order.payment_reference || "",
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to verify payment");
      await loadOrders();
      if (selectedOrder) await openOrder(selectedOrder.id);
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function triggerFulfillment(orderId) {
    try {
      const response = await fetch(`${API_URL}/admin/orders/${orderId}/fulfill`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.message || "Unable to fulfill order");
      await loadOrders();
      if (selectedOrder) await openOrder(selectedOrder.id);
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function updateTracking(orderId, entry) {
    try {
      const response = await fetch(`${API_URL}/admin/orders/${orderId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ tracking_number: entry }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to update tracking");
      await loadOrders();
      if (selectedOrder) await openOrder(selectedOrder.id);
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Orders</h2>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {loading ? <p>Loading orders…</p> : (
        <div style={{ display: "grid", gridTemplateColumns: "1.3fr 1fr", gap: 20 }}>
          <div>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left" }}>Order</th>
                  <th>Customer</th>
                  <th>Total</th>
                  <th>Payment</th>
                  <th>Fulfillment</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id} style={{ borderTop: "1px solid #eee" }}>
                    <td>#{order.id}</td>
                    <td>{order.customer_id}</td>
                    <td>{Number(order.total_amount || 0).toLocaleString()}</td>
                    <td>{order.payment_status}</td>
                    <td>{order.fulfillment_status}</td>
                    <td>
                      <button onClick={() => openOrder(order.id)}>View</button>
                      <button onClick={() => verifyPayment(order)} style={{ marginLeft: 4 }}>Verify Payment</button>
                      <button onClick={() => triggerFulfillment(order.id)} style={{ marginLeft: 4 }}>Fulfill Order</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ background: "#f7f7f7", padding: 16, borderRadius: 10 }}>
            {selectedOrder ? (
              <>
                <h3>Order #{selectedOrder.id}</h3>
                <p><strong>Customer:</strong> {selectedOrder.customer?.name || "—"}</p>
                <p><strong>Email:</strong> {selectedOrder.customer?.email || "—"}</p>
                <p><strong>Phone:</strong> {selectedOrder.customer?.phone || "—"}</p>
                <p><strong>Address:</strong> {selectedOrder.customer?.address || "—"}</p>
                <p><strong>Total:</strong> NGN {Number(selectedOrder.total_amount || 0).toLocaleString()}</p>
                <p><strong>Payment:</strong> {selectedOrder.payment_status}</p>
                <p><strong>Fulfillment:</strong> {selectedOrder.fulfillment_status}</p>
                <p><strong>Reference:</strong> {selectedOrder.payment_reference || "—"}</p>
                <p><strong>Supplier:</strong> {selectedOrder.supplier_name || "—"}</p>
                <p><strong>Supplier Order ID:</strong> {selectedOrder.supplier_order_id || "—"}</p>
                <p><strong>Tracking:</strong> {selectedOrder.tracking_number || "—"}</p>

                <div style={{ marginTop: 16 }}>
                  <input
                    placeholder="Tracking number"
                    defaultValue={selectedOrder.tracking_number || ""}
                    onBlur={(event) => updateTracking(selectedOrder.id, event.target.value)}
                    style={{ width: "100%", padding: 8 }}
                  />
                </div>

                <h4>Items</h4>
                <ul>
                  {(selectedOrder.items || []).map((item) => (
                    <li key={item.id}>
                      Product #{item.product_id} × {item.quantity} — NGN {Number(item.selling_price || 0).toLocaleString()}
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p>Select an order to inspect it.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
