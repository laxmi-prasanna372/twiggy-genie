
import { useEffect, useState } from "react";
import {
  registerCustomer,
  loginCustomer,
  getCustomerProfile,
  logoutCustomer,
  getRestaurants,
  getRestaurantMenu,
  getCart,
  addToCart,
  updateCartItem,
  removeCartItem,
  previewOrder,
  approveOrder,
  approveHighValueOrder,
  placeOrder,
  trackOrder,
  cancelOrder,
  sendChatMessage,
  updateCustomerBudget,
  updateCustomerProfile,
} from "./services/api";
import "./App.css";

function App() {
  const [user, setUser] = useState(null);
  const [budgetInput, setBudgetInput] = useState("500");
  const [restaurants, setRestaurants] = useState([]);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [menu, setMenu] = useState([]);
  const [cart, setCart] = useState(null);
  const [view, setView] = useState("home");
  const [authMode, setAuthMode] = useState("login");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [city, setCity] = useState("");
  const [search, setSearch] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [checkout, setCheckout] = useState(null);
  const [approved, setApproved] = useState(false);
  const [highValueApproved, setHighValueApproved] = useState(false);
  const [orderId, setOrderId] = useState("");
  const [trackedOrder, setTrackedOrder] = useState(null);

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    city: "Hyderabad",
    address: "",
    diet: "veg",
    allergens: [],
    budget: 500,
  });

  const [profileForm, setProfileForm] = useState({
    name: "",
    email: "",
    city: "",
    address: "",
    diet: "veg",
    allergens: [],
  });

  const allergensList = [
    "peanuts",
    "milk",
    "soy",
    "gluten",
    "eggs",
    "shellfish",
  ];

  useEffect(() => {
    loadRestaurants();
    restoreSession();
  }, []);

  async function restoreSession() {
    if (!sessionStorage.getItem("twiggy_token")) return;

    try {
      const profile = await getCustomerProfile();
      setUser(profile);
      setBudgetInput(String(profile.budget ?? 500));
      await loadCart();
    } catch {
      logoutCustomer();
    }
  }

  async function loadRestaurants(searchCity = city) {
    try {
      setLoading(true);
      setError("");

      const result = await getRestaurants(searchCity);
      setRestaurants(result.restaurants || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadCart() {
    try {
      const result = await getCart();
      setCart(result);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleUpdateBudget(event) {
    event.preventDefault();
    setError("");
    setNotice("");

    const newBudget = Number(budgetInput);

    if (
      !Number.isInteger(newBudget) ||
      newBudget <= 0 ||
      newBudget > 100000
    ) {
      setError("Enter a whole-number budget between ₹1 and ₹1,00,000.");
      return;
    }

    try {
      setLoading(true);

      await updateCustomerBudget(newBudget);

      const updatedProfile = await getCustomerProfile();

      setUser(updatedProfile);
      setBudgetInput(String(updatedProfile.budget));

      setNotice("Your food budget was updated successfully!");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleUpdateProfile(event) {
    event.preventDefault();

    setError("");
    setNotice("");

    const cleanedProfile = {
      name: profileForm.name.trim(),
      email: profileForm.email.trim().toLowerCase(),
      city: profileForm.city.trim(),
      address: profileForm.address.trim(),
      diet: profileForm.diet,
      allergens: profileForm.allergens,
    };

    if (
      cleanedProfile.name.length < 2 ||
      cleanedProfile.city.length < 2
    ) {
      setError("Name and city must contain at least 2 characters.");
      return;
    }

    if (!cleanedProfile.email) {
      setError("Please enter your email address.");
      return;
    }

    try {
      setLoading(true);

      await updateCustomerProfile(cleanedProfile);

      const updatedProfile = await getCustomerProfile();

      setUser(updatedProfile);

      setProfileForm({
        name: updatedProfile.name || "",
        email: updatedProfile.email || "",
        city: updatedProfile.city || "",
        address: updatedProfile.address || "",
        diet: updatedProfile.diet || "veg",
        allergens: updatedProfile.allergens || [],
      });

      setBudgetInput(String(updatedProfile.budget ?? 500));

      setNotice("Your profile was updated successfully!");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAuth(event) {
    event.preventDefault();

    setError("");
    setNotice("");
    setLoading(true);

    try {
      if (authMode === "register") {
        await registerCustomer({
          ...form,
          budget: Number(form.budget),
        });

        setNotice("Registration successful! Please log in.");
        setAuthMode("login");
      } else {
        await loginCustomer(form.email, form.password);

        const profile = await getCustomerProfile();

        setUser(profile);
        setBudgetInput(String(profile.budget ?? 500));

        await loadCart();

        setView("home");
        setNotice("Welcome to Twiggy Genie!");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    logoutCustomer();

    setUser(null);
    setCart(null);
    setCheckout(null);
    setTrackedOrder(null);
    setChatMessages([]);

    setView("home");
    setNotice("You have logged out.");
  }

  async function openRestaurant(restaurant) {
    setSelectedRestaurant(restaurant);
    setError("");

    try {
      setLoading(true);

      const result = await getRestaurantMenu(restaurant.id);

      setMenu(result.menu || []);
      setView("menu");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAddToCart(dish) {
    if (!user) {
      setNotice("Please log in before adding items to your cart.");
      setView("auth");
      return;
    }

    try {
      setError("");

      await addToCart(dish.id, 1);
      await loadCart();

      setNotice(`${dish.name} added to your cart.`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function changeQuantity(item, quantity) {
    try {
      setError("");

      if (quantity < 1) {
        await removeCartItem(item.dish_id);
      } else {
        await updateCartItem(item.dish_id, quantity);
      }

      await loadCart();
    } catch (err) {
      setError(err.message);
    }
  }

  async function openCheckout() {
    try {
      setLoading(true);
      setError("");

      const result = await previewOrder();

      setCheckout(result);
      setApproved(false);
      setHighValueApproved(false);
      setView("checkout");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleApproval() {
    if (!checkout || !window.confirm("Do you approve this exact order?")) {
      return;
    }

    try {
      setLoading(true);

      await approveOrder(checkout.confirmation_id);

      setApproved(true);
      setNotice("Customer approval recorded.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleHighValueApproval() {
    if (!checkout || !approved) return;

    if (
      !window.confirm(
        "Confirm additional approval for this order above ₹2,000?"
      )
    ) {
      return;
    }

    try {
      setLoading(true);

      await approveHighValueOrder(checkout.confirmation_id);

      setHighValueApproved(true);
      setNotice("Additional approval recorded.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handlePlaceOrder() {
    if (!checkout || !approved) return;

    if (checkout.additional_approval_required && !highValueApproved) {
      setError("Additional approval is required for this order.");
      return;
    }

    if (!window.confirm("Place this order now?")) return;

    try {
      setLoading(true);

      const result = await placeOrder(checkout.confirmation_id);

      setOrderId(result.order_id);
      setCheckout(null);
      setApproved(false);
      setHighValueApproved(false);

      await loadCart();

      setNotice(`Order #${result.order_id} placed successfully!`);
      setView("tracking");

      await handleTrackOrder(result.order_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleTrackOrder(id = orderId) {
    if (!id) {
      setError("Enter an order ID.");
      return;
    }

    try {
      setLoading(true);

      const result = await trackOrder(id);

      setTrackedOrder(result);
      setOrderId(String(id));
      setView("tracking");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleCancelOrder() {
    if (!trackedOrder) return;

    if (!window.confirm("Are you sure you want to cancel this order?")) {
      return;
    }

    try {
      setLoading(true);

      await cancelOrder(trackedOrder.order_id);
      await handleTrackOrder(trackedOrder.order_id);

      setNotice("Order cancellation requested successfully.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleChat(event) {
    event.preventDefault();

    const message = chatInput.trim();

    if (!message) return;

    if (!user) {
      setNotice("Please log in to use the AI assistant.");
      setView("auth");
      return;
    }

    setChatMessages((previous) => [
      ...previous,
      { role: "user", text: message },
    ]);

    setChatInput("");
    setChatLoading(true);
    setError("");

    try {
      const result = await sendChatMessage(message);

      setChatMessages((previous) => [
        ...previous,
        { role: "assistant", text: result.response },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setChatLoading(false);
    }
  }

  function openProfile() {
    if (!user) {
      setView("auth");
      return;
    }

    setProfileForm({
      name: user.name || "",
      email: user.email || "",
      city: user.city || "",
      address: user.address || "",
      diet: user.diet || "veg",
      allergens: user.allergens || [],
    });

    setBudgetInput(String(user.budget ?? 500));

    setError("");
    setNotice("");
    setView("profile");
  }

  function toggleProfileAllergen(allergen, checked) {
    setProfileForm((previous) => ({
      ...previous,
      allergens: checked
        ? [...previous.allergens, allergen]
        : previous.allergens.filter((item) => item !== allergen),
    }));
  }

  const filteredRestaurants = restaurants.filter(
    (restaurant) =>
      restaurant.name?.toLowerCase().includes(search.toLowerCase()) ||
      restaurant.cuisine?.toLowerCase().includes(search.toLowerCase())
  );

  const totalQuantity = cart?.total_quantity || 0;

  return (
    <div className="app">
      <header className="navbar">
        <button className="brand" onClick={() => setView("home")}>
          🍽️ Twiggy Genie
        </button>

        <nav>
          <button onClick={() => setView("home")}>Home</button>

          <button onClick={() => setView("cart")}>
            Cart ({totalQuantity})
          </button>

          <button onClick={() => setView("chat")}>
            AI Assistant
          </button>

          {user && (
            <>
              <button onClick={() => setView("tracking")}>
                Track Order
              </button>

              <button onClick={openProfile}>
                My Profile
              </button>
            </>
          )}
        </nav>

        {user ? (
          <div className="account">
            <span>Hi, {user.name}</span>

            <button className="outline-btn" onClick={handleLogout}>
              Logout
            </button>
          </div>
        ) : (
          <button
            className="primary-btn"
            onClick={() => setView("auth")}
          >
            Login
          </button>
        )}
      </header>

      <main className="container">
        {error && (
          <div className="alert error">
            {typeof error === "string" ? error : JSON.stringify(error)}
            <button onClick={() => setError("")}>×</button>
          </div>
        )}

        {notice && (
          <div className="alert success">
            {notice}
            <button onClick={() => setNotice("")}>×</button>
          </div>
        )}

        {view === "home" && (
          <>
            <section className="hero">
              <div>
                <p className="eyebrow">YOUR AI FOOD COMPANION</p>

                <h1>
                  Good food. Smart choices. <span>One assistant.</span>
                </h1>

                <p>
                  Discover restaurants, explore menus and order food with
                  your AI-powered food assistant.
                </p>

                <button
                  className="primary-btn"
                  onClick={() => setView("chat")}
                >
                  Chat with Twiggy →
                </button>
              </div>

              <div className="hero-emoji">🥗🍕🍜</div>
            </section>

            <section className="section">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">EXPLORE</p>
                  <h2>Find your next favourite meal</h2>
                </div>

                <span>{restaurants.length} restaurants</span>
              </div>

              <div className="search-row">
                <input
                  placeholder="Search restaurants or cuisine..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />

                <input
                  placeholder="Enter city"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                />

                <button
                  className="primary-btn"
                  onClick={() => loadRestaurants(city)}
                >
                  Search
                </button>
              </div>

              {loading && <p>Loading restaurants...</p>}

              <div className="restaurant-grid">
                {filteredRestaurants.map((restaurant) => (
                  <article
                    className="restaurant-card"
                    key={restaurant.id}
                  >
                    <div className="restaurant-art">🍛</div>

                    <div className="card-content">
                      <div className="card-title">
                        <h3>{restaurant.name}</h3>
                        <span>⭐ {restaurant.rating ?? "—"}</span>
                      </div>

                      <p>{restaurant.cuisine || "Multi-cuisine"}</p>
                      <p>📍 {restaurant.city}</p>

                      <p>
                        {restaurant.is_open ? "🟢 Open" : "🔴 Closed"}
                        {" · "}
                        {restaurant.price_band
                          ? "₹".repeat(restaurant.price_band)
                          : "Price varies"}
                      </p>

                      <button
                        className="primary-btn full-btn"
                        onClick={() => openRestaurant(restaurant)}
                      >
                        View Menu
                      </button>
                    </div>
                  </article>
                ))}
              </div>

              {!loading && filteredRestaurants.length === 0 && (
                <p className="empty">
                  No restaurants found. Try another city.
                </p>
              )}
            </section>
          </>
        )}

        {view === "auth" && (
          <section className="auth-card">
            <p className="eyebrow">WELCOME TO TWIGGY GENIE</p>

            <h2>
              {authMode === "login"
                ? "Welcome back!"
                : "Create your account"}
            </h2>

            <div className="auth-tabs">
              <button
                className={authMode === "login" ? "active" : ""}
                onClick={() => setAuthMode("login")}
              >
                Login
              </button>

              <button
                className={authMode === "register" ? "active" : ""}
                onClick={() => setAuthMode("register")}
              >
                Register
              </button>
            </div>

            <form onSubmit={handleAuth}>
              {authMode === "register" && (
                <>
                  <label>Full name</label>

                  <input
                    required
                    value={form.name}
                    onChange={(e) =>
                      setForm({ ...form, name: e.target.value })
                    }
                  />
                </>
              )}

              <label>Email</label>

              <input
                required
                type="email"
                value={form.email}
                onChange={(e) =>
                  setForm({ ...form, email: e.target.value })
                }
              />

              <label>Password</label>

              <input
                required
                type="password"
                minLength="8"
                value={form.password}
                onChange={(e) =>
                  setForm({ ...form, password: e.target.value })
                }
              />

              {authMode === "register" && (
                <>
                  <label>City</label>

                  <input
                    required
                    value={form.city}
                    onChange={(e) =>
                      setForm({ ...form, city: e.target.value })
                    }
                  />

                  <label>
                    Delivery address (optional during registration)
                  </label>

                  <input
                    value={form.address}
                    onChange={(e) =>
                      setForm({ ...form, address: e.target.value })
                    }
                  />

                  <label>Food preference</label>

                  <select
                    value={form.diet}
                    onChange={(e) =>
                      setForm({ ...form, diet: e.target.value })
                    }
                  >
                    <option value="veg">Vegetarian</option>
                    <option value="nonveg">Non-vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="eggetarian">Eggetarian</option>
                  </select>

                  <label>Allergens to avoid</label>

                  <div className="allergen-list">
                    {allergensList.map((item) => (
                      <label key={item} className="check-label">
                        <input
                          type="checkbox"
                          checked={form.allergens.includes(item)}
                          onChange={(e) => {
                            const next = e.target.checked
                              ? [...form.allergens, item]
                              : form.allergens.filter((x) => x !== item);

                            setForm({ ...form, allergens: next });
                          }}
                        />

                        {item}
                      </label>
                    ))}
                  </div>

                  <label>Food budget (₹)</label>

                  <input
                    required
                    type="number"
                    min="1"
                    max="100000"
                    value={form.budget}
                    onChange={(e) =>
                      setForm({ ...form, budget: e.target.value })
                    }
                  />
                </>
              )}

              <button
                className="primary-btn full-btn"
                disabled={loading}
              >
                {loading
                  ? "Please wait..."
                  : authMode === "login"
                    ? "Login"
                    : "Create Account"}
              </button>
            </form>
          </section>
        )}

        {view === "profile" && user && (
          <section className="section narrow">
            <button
              className="back-btn"
              onClick={() => setView("home")}
            >
              ← Back to Home
            </button>

            <p className="eyebrow">CUSTOMER ACCOUNT</p>
            <h2>My Profile</h2>

            <div className="checkout-card profile-card">
              <form onSubmit={handleUpdateProfile}>
                <h3>Personal Information</h3>

                <label htmlFor="profileName">Full name</label>
                <input
                  id="profileName"
                  type="text"
                  minLength="2"
                  maxLength="100"
                  required
                  value={profileForm.name}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      name: e.target.value,
                    })
                  }
                />

                <label htmlFor="profileEmail">Email address</label>
                <input
                  id="profileEmail"
                  type="email"
                  required
                  value={profileForm.email}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      email: e.target.value,
                    })
                  }
                />

                <hr />

                <h3>Delivery Information</h3>

                <label htmlFor="profileCity">City</label>
                <input
                  id="profileCity"
                  type="text"
                  minLength="2"
                  maxLength="100"
                  required
                  value={profileForm.city}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      city: e.target.value,
                    })
                  }
                />

                <label htmlFor="profileAddress">
                  Complete delivery address
                </label>
                <textarea
                  id="profileAddress"
                  rows="4"
                  maxLength="300"
                  required
                  placeholder="House/Flat number, street, area, landmark, PIN code"
                  value={profileForm.address}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      address: e.target.value,
                    })
                  }
                />

                <hr />

                <h3>Food Preferences</h3>

                <label htmlFor="profileDiet">Food preference</label>
                <select
                  id="profileDiet"
                  value={profileForm.diet}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      diet: e.target.value,
                    })
                  }
                >
                  <option value="veg">Vegetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                </select>

                <label>Allergens to avoid</label>

                <div className="allergen-list">
                  {allergensList.map((item) => (
                    <label key={item} className="check-label">
                      <input
                        type="checkbox"
                        checked={profileForm.allergens.includes(item)}
                        onChange={(e) =>
                          toggleProfileAllergen(item, e.target.checked)
                        }
                      />
                      {item}
                    </label>
                  ))}
                </div>

                <button
                  className="primary-btn full-btn"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? "Saving profile..." : "Save Profile Changes"}
                </button>
              </form>

              <hr />

              <h3>Food Budget</h3>

              <p>
                Current budget: <strong>₹{user.budget ?? 500}</strong>
              </p>

              <form onSubmit={handleUpdateBudget}>
                <label htmlFor="budgetInput">
                  New food budget (₹)
                </label>

                <input
                  id="budgetInput"
                  type="number"
                  min="1"
                  max="100000"
                  step="1"
                  required
                  value={budgetInput}
                  onChange={(e) => setBudgetInput(e.target.value)}
                  placeholder="Enter your budget"
                />

                <p className="expiry-note">
                  Enter a whole number between ₹1 and ₹1,00,000.
                  Your updated budget will be saved to your account.
                </p>

                <button
                  className="primary-btn full-btn"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? "Saving..." : "Save Budget"}
                </button>
              </form>
            </div>
          </section>
        )}

        {view === "menu" && selectedRestaurant && (
          <section className="section">
            <button
              className="back-btn"
              onClick={() => setView("home")}
            >
              ← Back to restaurants
            </button>

            <p className="eyebrow">RESTAURANT MENU</p>

            <h2>{selectedRestaurant.name}</h2>

            <p>
              {selectedRestaurant.cuisine} · {selectedRestaurant.city}
            </p>

            <div className="menu-grid">
              {menu.map((dish) => (
                <article className="dish-card" key={dish.id}>
                  <div className="dish-icon">🍽️</div>

                  <div className="dish-info">
                    <h3>{dish.name}</h3>

                    <p>
                      {dish.veg_type === "veg"
                        ? "🟢 Vegetarian"
                        : dish.veg_type === "egg"
                          ? "🟡 Contains egg"
                          : "🔴 Non-vegetarian"}
                    </p>

                    <p>
                      ₹{dish.price} · {dish.prep_minutes ?? "—"} min
                    </p>

                    {dish.jain_friendly && (
                      <span className="tag">Jain friendly</span>
                    )}
                  </div>

                  <button
                    className="primary-btn"
                    onClick={() => handleAddToCart(dish)}
                  >
                    Add +
                  </button>
                </article>
              ))}
            </div>

            {menu.length === 0 && <p>No dishes available.</p>}
          </section>
        )}

        {view === "cart" && (
          <section className="section narrow">
            <p className="eyebrow">YOUR SELECTION</p>
            <h2>Shopping Cart</h2>

            {!user ? (
              <p>Please log in to view your cart.</p>
            ) : !cart?.items?.length ? (
              <p className="empty">
                Your cart is empty. Explore restaurants to add food.
              </p>
            ) : (
              <>
                {cart.items.map((item) => (
                  <div className="cart-item" key={item.dish_id}>
                    <div>
                      <h3>{item.dish_name}</h3>
                      <p>₹{item.unit_price} each</p>
                    </div>

                    <div className="quantity">
                      <button
                        onClick={() =>
                          changeQuantity(item, item.quantity - 1)
                        }
                      >
                        −
                      </button>

                      <span>{item.quantity}</span>

                      <button
                        onClick={() =>
                          changeQuantity(item, item.quantity + 1)
                        }
                      >
                        +
                      </button>
                    </div>

                    <strong>₹{item.item_total}</strong>
                  </div>
                ))}

                <div className="cart-total">
                  <span>Subtotal</span>
                  <strong>₹{cart.subtotal}</strong>
                </div>

                <button
                  className="primary-btn full-btn"
                  onClick={openCheckout}
                  disabled={loading}
                >
                  {loading ? "Loading..." : "Review Order"}
                </button>
              </>
            )}
          </section>
        )}

        {view === "checkout" && checkout && (
          <section className="section narrow">
            <p className="eyebrow">FINAL REVIEW</p>
            <h2>Confirm your order</h2>

            <div className="checkout-card">
              <p>
                <strong>Customer:</strong> {checkout.customer}
              </p>

              <p>
                <strong>Restaurant:</strong> {checkout.restaurant}
              </p>

              <p>
                <strong>Delivery address:</strong>{" "}
                {checkout.delivery_address}
              </p>

              <hr />

              {checkout.items.map((item) => (
                <div className="cart-item" key={item.dish_id}>
                  <span>
                    {item.dish_name} × {item.quantity}
                  </span>

                  <strong>₹{item.item_total}</strong>
                </div>
              ))}

              <hr />

              <div className="cart-total">
                <span>Subtotal</span>
                <strong>₹{checkout.subtotal}</strong>
              </div>

              <div className="cart-total">
                <span>Delivery charge</span>
                <strong>₹{checkout.delivery_charge}</strong>
              </div>

              <div className="cart-total grand-total">
                <span>Total</span>
                <strong>₹{checkout.total_amount}</strong>
              </div>

              <p className="expiry-note">
                This preview expires at{" "}
                {new Date(checkout.expires_at).toLocaleTimeString()}.
              </p>

              {checkout.additional_approval_required && (
                <p className="warning">
                  Additional approval is required because this order
                  exceeds ₹2,000.
                </p>
              )}

              <button
                className="primary-btn full-btn"
                onClick={handleApproval}
                disabled={loading || approved}
              >
                {approved ? "✓ Customer Approved" : "I Approve This Order"}
              </button>

              {checkout.additional_approval_required && (
                <button
                  className="outline-btn full-btn"
                  onClick={handleHighValueApproval}
                  disabled={loading || !approved || highValueApproved}
                >
                  {highValueApproved
                    ? "✓ Additional Approval Recorded"
                    : "Confirm Additional Approval"}
                </button>
              )}

              <button
                className="primary-btn full-btn"
                onClick={handlePlaceOrder}
                disabled={
                  loading ||
                  !approved ||
                  (checkout.additional_approval_required &&
                    !highValueApproved)
                }
              >
                Place Order
              </button>

              <button
                className="back-btn"
                onClick={() => setView("cart")}
              >
                Back to Cart
              </button>
            </div>
          </section>
        )}

        {view === "chat" && (
          <section className="chat-section">
            <div className="chat-heading">
              <div className="chat-avatar">🤖</div>

              <div>
                <p className="eyebrow">
                  YOUR PERSONAL FOOD ASSISTANT
                </p>

                <h2>Chat with Twiggy</h2>

                <p>
                  Ask for food recommendations and restaurant suggestions.
                </p>
              </div>
            </div>

            <div className="chat-messages">
              {chatMessages.length === 0 && (
                <div className="chat-welcome">
                  <span>👋</span>
                  <h3>Hi! I'm Twiggy.</h3>
                  <p>What would you like to eat today?</p>
                </div>
              )}

              {chatMessages.map((message, index) => (
                <div
                  key={index}
                  className={`chat-bubble ${message.role}`}
                >
                  {message.text}
                </div>
              ))}

              {chatLoading && (
                <p className="typing">Twiggy is thinking...</p>
              )}
            </div>

            <form className="chat-input-row" onSubmit={handleChat}>
              <input
                placeholder="Tell Twiggy what you're craving..."
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                maxLength={2000}
              />

              <button
                className="primary-btn"
                disabled={chatLoading}
              >
                Send ↑
              </button>
            </form>
          </section>
        )}

        {view === "tracking" && (
          <section className="section narrow">
            <p className="eyebrow">ORDER STATUS</p>
            <h2>Track your order</h2>

            <div className="search-row">
              <input
                type="number"
                placeholder="Enter order ID"
                value={orderId}
                onChange={(e) => setOrderId(e.target.value)}
              />

              <button
                className="primary-btn"
                onClick={() => handleTrackOrder()}
              >
                Track
              </button>
            </div>

            {trackedOrder && (
              <div className="checkout-card">
                <h3>Order #{trackedOrder.order_id}</h3>

                <p className="order-status">
                  {trackedOrder.status?.replaceAll("_", " ")}
                </p>

                <p>Total: ₹{trackedOrder.total_amount}</p>

                <p>
                  Delivery address: {trackedOrder.delivery_address}
                </p>

                <h4>Items</h4>

                {trackedOrder.items?.map((item) => (
                  <div className="cart-item" key={item.dish_id}>
                    <span>
                      {item.dish_name} × {item.quantity}
                    </span>

                    <strong>₹{item.item_total}</strong>
                  </div>
                ))}

                {["placed", "confirmed", "preparing"].includes(
                  trackedOrder.status
                ) && (
                  <button
                    className="danger-btn"
                    onClick={handleCancelOrder}
                  >
                    Cancel Order
                  </button>
                )}
              </div>
            )}
          </section>
        )}
      </main>

      <footer>
        <strong>🍽️ Twiggy Genie</strong>
        <p>Smart food ordering powered by AI and MCP.</p>
        <span>© 2026 Twiggy Genie</span>
      </footer>
    </div>
  );
}

export default App;
