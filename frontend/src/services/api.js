
const API_BASE = "http://127.0.0.1:8000";

// ==========================================
// COMMON API REQUEST FUNCTION
// ==========================================

export async function apiRequest(path, options = {}) {
  const token = sessionStorage.getItem("twiggy_token");

  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...options.headers,
  };

  // Attach JWT token to authenticated requests
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;

  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch (error) {
    throw new Error(
      "Cannot connect to Twiggy Genie backend. Check whether FastAPI is running."
    );
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Your login session is invalid or expired. Please log in again."
      );
    }

    if (response.status === 403) {
      throw new Error("You do not have permission to perform this action.");
    }

    throw new Error(
      data.detail || data.message || `Request failed: ${response.status}`
    );
  }

  return data;
}

// ==========================================
// AUTHENTICATION
// ==========================================

export async function registerCustomer(customerData) {
  return apiRequest("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(customerData),
  });
}

export async function loginCustomer(email, password) {
  const data = await apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  if (!data.access_token) {
    throw new Error("Login failed: backend did not return an access token.");
  }

  sessionStorage.setItem("twiggy_token", data.access_token);

  return data;
}

export async function getCustomerProfile() {
  return apiRequest("/api/auth/me");
}

export function logoutCustomer() {
  sessionStorage.removeItem("twiggy_token");
}

// ==========================================
// RESTAURANTS
// ==========================================

export async function getRestaurants(city = "") {
  const params = new URLSearchParams({
    limit: "100",
    offset: "0",
  });

  if (city.trim()) {
    params.set("city", city.trim());
  }

  return apiRequest(`/api/search/restaurants?${params.toString()}`);
}

export async function searchRestaurants(filters = {}) {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "" && value !== null && value !== undefined) {
      params.set(key, String(value));
    }
  });

  return apiRequest(`/api/search/restaurants?${params.toString()}`);
}

export async function getRestaurantMenu(restaurantId) {
  return apiRequest(
    `/api/restaurants/${encodeURIComponent(restaurantId)}/menu?limit=100&offset=0`
  );
}

// ==========================================
// CART
// ==========================================

export async function getCart() {
  return apiRequest("/api/cart/");
}

export async function addToCart(dishId, quantity = 1) {
  return apiRequest("/api/cart/items", {
    method: "POST",
    body: JSON.stringify({
      dish_id: dishId,
      quantity,
    }),
  });
}

export async function updateCartItem(dishId, quantity) {
  return apiRequest(
    `/api/cart/items/${encodeURIComponent(dishId)}`,
    {
      method: "PUT",
      body: JSON.stringify({ quantity }),
    }
  );
}

export async function removeCartItem(dishId) {
  return apiRequest(
    `/api/cart/items/${encodeURIComponent(dishId)}`,
    {
      method: "DELETE",
    }
  );
}

// ==========================================
// ORDER PREVIEW AND APPROVAL
// ==========================================

export async function previewOrder() {
  return apiRequest("/api/orders/preview");
}

export async function approveOrder(confirmationId) {
  return apiRequest("/api/orders/approve", {
    method: "POST",
    body: JSON.stringify({
      confirmation_id: confirmationId,
    }),
  });
}

export async function approveHighValueOrder(confirmationId) {
  return apiRequest("/api/orders/approve-high-value", {
    method: "POST",
    body: JSON.stringify({
      confirmation_id: confirmationId,
    }),
  });
}

export async function placeOrder(confirmationId) {
  return apiRequest("/api/orders/place", {
    method: "POST",
    body: JSON.stringify({
      confirmation_id: confirmationId,
    }),
  });
}

// ==========================================
// ORDER TRACKING
// ==========================================

export async function trackOrder(orderId) {
  return apiRequest(`/api/orders/${encodeURIComponent(orderId)}/track`);
}

export async function cancelOrder(orderId) {
  return apiRequest(
    `/api/orders/${encodeURIComponent(orderId)}/cancel`,
    {
      method: "PATCH",
    }
  );
}

// ==========================================
// AI ASSISTANT
// ==========================================

export async function sendChatMessage(message) {
  if (!message || !message.trim()) {
    throw new Error("Please enter a message.");
  }

  return apiRequest("/api/chat/", {
    method: "POST",
    body: JSON.stringify({
      message: message.trim(),
    }),
  });
}

// ==========================================
// UPDATE CUSTOMER BUDGET
// ==========================================

export async function updateCustomerBudget(budget) {
  const amount = Number(budget);

  if (!Number.isInteger(amount) || amount <= 0) {
    throw new Error("Please enter a valid budget.");
  }

  return apiRequest("/api/auth/budget", {
    method: "PATCH",
    body: JSON.stringify({
      budget: amount,
    }),
  });
}

// ==========================================
// UPDATE CUSTOMER PROFILE
// ==========================================

export async function updateCustomerProfile(profileData) {
  return apiRequest("/api/auth/profile", {
    method: "PATCH",
    body: JSON.stringify(profileData),
  });
}
