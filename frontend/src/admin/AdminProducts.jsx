import { useEffect, useState } from "react";

const API_URL = "https://samsecstore.onrender.com";

const emptyForm = {
  name: "",
  description: "",
  selling_price: "",
  supplier_cost: "",
  shipping_cost: "",
  stock: "0",
  active: true,
  supplier_id: "1",
  supplier_product_id: "",
  supplier_url: "",
  image_url: "",
};

export default function AdminProducts({ token }) {
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadProducts() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/admin/products`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load products");
      setProducts(data);
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (token) loadProducts();
  }, [token]);

  function updateField(event) {
    const { name, value, type, checked } = event.target;
    setForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  async function submitProduct(event) {
    event.preventDefault();
    setError("");

    const payload = {
      ...form,
      selling_price: Number(form.selling_price),
      supplier_cost: Number(form.supplier_cost),
      shipping_cost: Number(form.shipping_cost),
      stock: Number(form.stock),
      supplier_id: Number(form.supplier_id),
      active: Boolean(form.active),
    };

    try {
      const response = await fetch(`${API_URL}/admin/products${editingId ? `/${editingId}` : ""}`, {
        method: editingId ? "PUT" : "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Product save failed");
      setForm(emptyForm);
      setEditingId(null);
      await loadProducts();
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function toggleActive(product) {
    try {
      const response = await fetch(`${API_URL}/admin/products/${product.id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ active: !product.active }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to update product");
      await loadProducts();
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function deleteProduct(productId) {
    try {
      const response = await fetch(`${API_URL}/admin/products/${productId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to delete product");
      await loadProducts();
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  function startEdit(product) {
    setEditingId(product.id);
    setForm({
      name: product.name,
      description: product.description || "",
      selling_price: String(product.selling_price),
      supplier_cost: String(product.supplier_cost),
      shipping_cost: String(product.shipping_cost),
      stock: String(product.stock),
      active: product.active,
      supplier_id: String(product.supplier_id ?? 1),
      supplier_product_id: product.supplier_product_id || "",
      supplier_url: product.supplier_url || "",
      image_url: product.image_url || "",
    });
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Products</h2>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <form onSubmit={submitProduct} style={{ display: "grid", gap: 12, marginBottom: 24, background: "#f8f8f8", padding: 20, borderRadius: 10 }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
          <input name="name" value={form.name} onChange={updateField} placeholder="Name" required />
          <input name="supplier_id" value={form.supplier_id} onChange={updateField} placeholder="Supplier ID" />
          <input name="supplier_product_id" value={form.supplier_product_id} onChange={updateField} placeholder="Supplier product ID" />
          <input name="stock" value={form.stock} onChange={updateField} placeholder="Stock" type="number" />
          <input name="selling_price" value={form.selling_price} onChange={updateField} placeholder="Selling price" type="number" step="0.01" required />
          <input name="supplier_cost" value={form.supplier_cost} onChange={updateField} placeholder="Supplier cost" type="number" step="0.01" />
          <input name="shipping_cost" value={form.shipping_cost} onChange={updateField} placeholder="Shipping cost" type="number" step="0.01" />
        </div>

        <input name="supplier_url" value={form.supplier_url} onChange={updateField} placeholder="Supplier URL" />
        <input name="image_url" value={form.image_url} onChange={updateField} placeholder="Image URL" />
        <textarea name="description" value={form.description} onChange={updateField} placeholder="Description" rows={3} />

        <label>
          <input type="checkbox" name="active" checked={form.active} onChange={updateField} />
          Active
        </label>

        <div>
          <button type="submit">{editingId ? "Update product" : "Add product"}</button>
          {editingId && (
            <button type="button" onClick={() => { setEditingId(null); setForm(emptyForm); }} style={{ marginLeft: 8 }}>
              Cancel
            </button>
          )}
        </div>
      </form>

      {loading ? <p>Loading products…</p> : (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr>
              <th style={{ textAlign: "left" }}>Product</th>
              <th>Price</th>
              <th>Cost</th>
              <th>Stock</th>
              <th>Margin</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {products.map((product) => {
              const margin = Number(product.estimated_profit || 0);
              return (
                <tr key={product.id} style={{ borderTop: "1px solid #eee" }}>
                  <td>
                    <strong>{product.name}</strong>
                    <div style={{ fontSize: 12, color: "#666" }}>{product.supplier_product_id || "—"}</div>
                  </td>
                  <td>{Number(product.selling_price || 0).toLocaleString()}</td>
                  <td>{Number(product.supplier_cost || 0).toLocaleString()}</td>
                  <td>{product.stock}</td>
                  <td style={{ color: margin >= 0 ? "green" : "crimson" }}>{Number(margin).toLocaleString()}</td>
                  <td>{product.active ? "Active" : "Inactive"}</td>
                  <td>
                    <button onClick={() => startEdit(product)}>Edit</button>
                    <button onClick={() => toggleActive(product)} style={{ marginLeft: 6 }}>
                      {product.active ? "Deactivate" : "Activate"}
                    </button>
                    <button onClick={() => deleteProduct(product.id)} style={{ marginLeft: 6 }}>
                      Delete
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </div>
  );
}
