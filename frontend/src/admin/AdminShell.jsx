import { useEffect, useState } from "react";
import AdminLogin from "./AdminLogin";
import AdminDashboard from "./AdminDashboard";
import AdminProducts from "./AdminProducts";
import AdminOrders from "./AdminOrders";
import AdminFulfillment from "./AdminFulfillment";

const API_URL = "https://samsecstore.onrender.com";

export default function AdminShell() {
  const [token, setToken] = useState(() => localStorage.getItem("admin_token") || "");
  const [activeTab, setActiveTab] = useState("dashboard");

  useEffect(() => {
    if (!token) return;
    localStorage.setItem("admin_token", token);
  }, [token]);

  if (!token) {
    return <AdminLogin onAuthenticated={(receivedToken) => setToken(receivedToken)} />;
  }

  return (
    <div>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: 16, borderBottom: "1px solid #ddd" }}>
        <div>
          <strong>SamsecStore Admin</strong>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button onClick={() => setActiveTab("dashboard")}>Dashboard</button>
          <button onClick={() => setActiveTab("products")}>Products</button>
          <button onClick={() => setActiveTab("orders")}>Orders</button>
          <button onClick={() => setActiveTab("fulfillment")}>Fulfillment</button>
          <button onClick={() => {
            localStorage.removeItem("admin_token");
            setToken("");
          }}>Logout</button>
        </div>
      </header>

      {activeTab === "dashboard" && <AdminDashboard token={token} />}
      {activeTab === "products" && <AdminProducts token={token} />}
      {activeTab === "orders" && <AdminOrders token={token} />}
      {activeTab === "fulfillment" && <AdminFulfillment token={token} />}
    </div>
  );
}
