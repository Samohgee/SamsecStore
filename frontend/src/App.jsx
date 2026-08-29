import { useEffect, useState } from "react";
import { STORE_NAME, STORE_TAGLINE } from "./config/store";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "https://samsecstore.onrender.com";

const categories = [
  "Electronics",
  "Fashion",
  "Home & Living",
  "Beauty",
  "Phones & Accessories",
  "Gadgets",
];

function formatPrice(price) {
  return new Intl.NumberFormat("en-NG", {
    style: "currency",
    currency: "NGN",
    maximumFractionDigits: 0,
  }).format(price);
}

function App() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cart, setCart] = useState([]);
  const [cartOpen, setCartOpen] = useState(false);
const [checkoutOpen, setCheckoutOpen] = useState(false);
const [orderSubmitting, setOrderSubmitting] = useState(false);
const [orderError, setOrderError] = useState("");
const [orderSuccess, setOrderSuccess] = useState(null);

const [customer, setCustomer] = useState({
  name: "",
  email: "",
  phone: "",
  address: "",
});

  useEffect(() => {
    fetch(`${API_URL}/products/`)
      .then((response) => {
        if (!response.ok) {
          throw new Error("Unable to load products");
        }

        return response.json();
      })
      .then((data) => {
        setProducts(data.filter((product) => product.active));
        setLoading(false);
      })
      .catch(() => {
        setError("We couldn't load our products. Please try again.");
        setLoading(false);
      });
  }, []);

  function addToCart(product) {
    setCart((currentCart) => {
      const existing = currentCart.find(
        (item) => item.id === product.id
      );

      if (existing) {
        return currentCart.map((item) =>
          item.id === product.id
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }

      return [
        ...currentCart,
        {
          ...product,
          quantity: 1,
        },
      ];
    });

    setCartOpen(true);
  }

  function increaseQuantity(productId) {
    setCart((currentCart) =>
      currentCart.map((item) =>
        item.id === productId
          ? { ...item, quantity: item.quantity + 1 }
          : item
      )
    );
  }

  function decreaseQuantity(productId) {
    setCart((currentCart) =>
      currentCart
        .map((item) =>
          item.id === productId
            ? { ...item, quantity: item.quantity - 1 }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  }

  function removeFromCart(productId) {
    setCart((currentCart) =>
      currentCart.filter((item) => item.id !== productId)
    );
  }

  const cartCount = cart.reduce(
    (total, item) => total + item.quantity,
    0
  );

  const cartTotal = cart.reduce(
    (total, item) =>
      total + item.selling_price * item.quantity,
    0
  );

async function submitOrder(event) {
  event.preventDefault();

  if (cart.length === 0) {
    return;
  }

  setOrderSubmitting(true);
  setOrderError("");
  setOrderSuccess(null);

  try {
    // Step 1: Create the order
    const orderResponse = await fetch(`${API_URL}/orders/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        customer_name: customer.name,
        customer_email: customer.email,
        customer_phone: customer.phone,
        shipping_address: customer.address,
        items: cart.map((item) => ({
          product_id: item.id,
          quantity: item.quantity,
        })),
      }),
    });

    const orderData = await orderResponse.json();

    if (!orderResponse.ok) {
      throw new Error(
        orderData.detail || "Unable to create your order."
      );
    }

    // Step 2: Initialize Paystack
    const paymentResponse = await fetch(
      `${API_URL}/payments/initialize`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          order_id: orderData.order_id,
          amount: orderData.total_amount,
          customer_email: customer.email,
          gateway: "paystack",
        }),
      }
    );

    const paymentData = await paymentResponse.json();

    if (!paymentResponse.ok) {
      throw new Error(
        paymentData.detail || "Unable to initialize payment."
      );
    }

    if (
      !paymentData.success ||
      !paymentData.authorization_url
    ) {
      throw new Error(
        "Payment initialization failed."
      );
    }

    // Step 3: Save the order locally before leaving
    setCart([]);

    // Step 4: Send customer to Paystack
    window.location.href = paymentData.authorization_url;

  } catch (error) {
    setOrderError(error.message);
    setOrderSubmitting(false);
  }
}

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div className="logo">{STORE_NAME}</div>

          <nav className="nav">
            <a href="#categories">Categories</a>
            <a href="#deals">Deals</a>
            <a href="#trending">Trending</a>
          </nav>

          <div className="header-actions">
            <button className="icon-button">
              ◯
            </button>

            <button
              className="cart-button"
              onClick={() => setCartOpen(true)}
            >
              Cart <span>{cartCount}</span>
            </button>
          </div>
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-content">
            <p className="eyebrow">A BETTER WAY TO SHOP</p>

            <h1>
              Discover more.
              <br />
              <span>Buy smarter.</span>
            </h1>

            <p className="hero-text">
              {STORE_TAGLINE}
            </p>

            <div className="search">
              <span>⌕</span>

              <input
                type="text"
                placeholder="Search products, brands & categories"
              />

              <button>Search</button>
            </div>
          </div>
        </section>

        <section className="section" id="categories">
          <div className="section-heading">
            <div>
              <p className="section-label">EXPLORE</p>
              <h2>Shop by category</h2>
            </div>

            <button className="text-button">
              View all →
            </button>
          </div>

          <div className="categories">
            {categories.map((category) => (
              <button
                className="category-card"
                key={category}
              >
                <div className="category-image" />
                <span>{category}</span>
                <small>Explore →</small>
              </button>
            ))}
          </div>
        </section>

        <section className="section" id="deals">
          <div className="section-heading">
            <div>
              <p className="section-label">
                AVAILABLE NOW
              </p>

              <h2>Featured products</h2>
            </div>

            <button className="text-button">
              See all →
            </button>
          </div>

          {loading && (
            <div className="product-message">
              Loading products...
            </div>
          )}

          {error && (
            <div className="product-message error">
              {error}
            </div>
          )}

          {!loading &&
            !error &&
            products.length === 0 && (
              <div className="product-message">
                No products available yet.
              </div>
            )}

          {!loading &&
            !error &&
            products.length > 0 && (
              <div className="products">
                {products.map((product) => (
                  <article
                    className="product-card"
                    key={product.id}
                  >
                    <div className="product-image">
                      <span>FEATURED</span>

                      {product.image_url &&
                        !product.image_url.includes(
                          "example.com"
                        ) && (
                          <img
                            src={product.image_url}
                            alt={product.name}
                          />
                        )}
                    </div>

                    <div className="product-info">
                      <h3>{product.name}</h3>

                      <p className="description">
                        {product.description}
                      </p>

                      <div className="price-row">
                        <strong>
                          {formatPrice(
                            product.selling_price
                          )}
                        </strong>
                      </div>

                      <button
                        className="add-button"
                        onClick={() =>
                          addToCart(product)
                        }
                      >
                        Add to cart
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
        </section>

        <section className="trust">
          <div>
            <strong>Secure payments</strong>
            <span>Shop with confidence</span>
          </div>

          <div>
            <strong>Reliable delivery</strong>
            <span>Track your order</span>
          </div>

          <div>
            <strong>Easy returns</strong>
            <span>We've got you covered</span>
          </div>

          <div>
            <strong>Customer support</strong>
            <span>We're here to help</span>
          </div>
        </section>
      </main>

      <footer>
        <div className="footer-inner">
          <div>
            <div className="logo">{STORE_NAME}</div>
            <p>{STORE_TAGLINE}</p>
          </div>

          <p>
            © 2026 {STORE_NAME}. All rights reserved.
          </p>
        </div>
      </footer>

      {cartOpen && (
        <div
          className="cart-overlay"
          onClick={() => setCartOpen(false)}
        >
          <aside
            className="cart-drawer"
            onClick={(event) =>
              event.stopPropagation()
            }
          >
            <div className="cart-header">
              <div>
                <p className="section-label">YOUR BAG</p>
                <h2>Shopping cart</h2>
              </div>

              <button
                className="cart-close"
                onClick={() => setCartOpen(false)}
              >
                ×
              </button>
            </div>

            {cart.length === 0 ? (
              <div className="empty-cart">
                <h3>Your cart is empty</h3>
                <p>
                  Add something you love and it will
                  appear here.
                </p>

                <button
                  className="add-button"
                  onClick={() => setCartOpen(false)}
                >
                  Continue shopping
                </button>
              </div>
            ) : (
              <>
                <div className="cart-items">
                  {cart.map((item) => (
                    <div
                      className="cart-item"
                      key={item.id}
                    >
                      <div className="cart-item-image">
                        {item.image_url &&
                          !item.image_url.includes(
                            "example.com"
                          ) && (
                            <img
                              src={item.image_url}
                              alt={item.name}
                            />
                          )}
                      </div>

                      <div className="cart-item-details">
                        <h3>{item.name}</h3>

                        <strong>
                          {formatPrice(
                            item.selling_price
                          )}
                        </strong>

                        <div className="quantity-row">
                          <button
                            onClick={() =>
                              decreaseQuantity(item.id)
                            }
                          >
                            −
                          </button>

                          <span>{item.quantity}</span>

                          <button
                            onClick={() =>
                              increaseQuantity(item.id)
                            }
                          >
                            +
                          </button>

                          <button
                            className="remove-button"
                            onClick={() =>
                              removeFromCart(item.id)
                            }
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="cart-summary">
                  <div>
                    <span>Subtotal</span>
                    <strong>
                      {formatPrice(cartTotal)}
                    </strong>
                  </div>

                  <p>
                    Delivery and payment will be
                    calculated at checkout.
                  </p>

                  <button
  className="checkout-button"
  onClick={() => {
    setCartOpen(false);
    setCheckoutOpen(true);
    setOrderError("");
    setOrderSuccess(null);
                           }}
                            >
                             Proceed to checkout
                     </button>
                </div>
              </>
            )}
          </aside>
        </div>
      )}

      {checkoutOpen && (
        <div className="checkout-overlay">
          <div className="checkout-page">

            <div className="checkout-header">
              <div>
                <p className="section-label">CHECKOUT</p>
                <h2>Complete your order</h2>
                <p>
                  Enter your details and delivery address.
                </p>
              </div>

              <button
                className="cart-close"
                onClick={() => setCheckoutOpen(false)}
              >
                ×
              </button>
            </div>

            {orderSuccess ? (
              <div className="order-success">
                <div className="success-icon">✓</div>

                <p className="section-label">
                  ORDER CONFIRMED
                </p>

                <h2>Thanks for your order.</h2>

                <p>
                  Your order has been created successfully.
                </p>

                <div className="order-number">
                  Order #{orderSuccess.order_id}
                </div>

                <strong>
                  {formatPrice(orderSuccess.total_amount)}
                </strong>

                <button
                  className="checkout-button"
                  onClick={() => {
                    setCheckoutOpen(false);
                    setOrderSuccess(null);
                  }}
                >
                  Continue shopping
                </button>
              </div>
            ) : (
              <form
                className="checkout-form"
                onSubmit={submitOrder}
              >

                <section className="checkout-section">
                  <p className="section-label">
                    CUSTOMER DETAILS
                  </p>

                  <div className="form-grid">

                    <label>
                      Full name
                      <input
                        type="text"
                        required
                        value={customer.name}
                        onChange={(event) =>
                          setCustomer({
                            ...customer,
                            name: event.target.value,
                          })
                        }
                        placeholder="Your full name"
                      />
                    </label>

                    <label>
                      Email address
                      <input
                        type="email"
                        required
                        value={customer.email}
                        onChange={(event) =>
                          setCustomer({
                            ...customer,
                            email: event.target.value,
                          })
                        }
                        placeholder="you@example.com"
                      />
                    </label>

                    <label>
                      Phone number
                      <input
                        type="tel"
                        required
                        value={customer.phone}
                        onChange={(event) =>
                          setCustomer({
                            ...customer,
                            phone: event.target.value,
                          })
                        }
                        placeholder="08012345678"
                      />
                    </label>

                  </div>
                </section>

                <section className="checkout-section">
                  <p className="section-label">
                    DELIVERY
                  </p>

                  <label>
                    Delivery address
                    <textarea
                      required
                      value={customer.address}
                      onChange={(event) =>
                        setCustomer({
                          ...customer,
                          address: event.target.value,
                        })
                      }
                      placeholder="House number, street, area, city and state"
                      rows="4"
                    />
                  </label>
                </section>

                <section className="checkout-section">
                  <p className="section-label">
                    ORDER SUMMARY
                  </p>

                  <div className="checkout-items">
                    {cart.map((item) => (
                      <div
                        className="checkout-item"
                        key={item.id}
                      >
                        <span>
                          {item.name} × {item.quantity}
                        </span>

                        <strong>
                          {formatPrice(
                            item.selling_price *
                              item.quantity
                          )}
                        </strong>
                      </div>
                    ))}
                  </div>

                  <div className="checkout-total">
                    <span>Total</span>
                    <strong>
                      {formatPrice(cartTotal)}
                    </strong>
                  </div>
                </section>

                {orderError && (
                  <div className="checkout-error">
                    {orderError}
                  </div>
                )}

                <button
                  className="checkout-button"
                  type="submit"
                  disabled={orderSubmitting}
                >
                  {orderSubmitting
                    ? "Creating order..."
                    : "Create order"}
                </button>

              </form>
            )}

          </div>
        </div>
      )}
    </div>
  );
}

export default App;
