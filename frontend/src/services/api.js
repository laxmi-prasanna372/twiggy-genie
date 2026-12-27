
// Leave empty for same-origin production deployments. Local Vite requests use
// the dev-server proxy; separate frontend/backend hosts set this at build time.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

// ==========================================
// COMMON API REQUEST
// ==========================================

export async function apiRequest(path, options = {}) {
  const token = sessionStorage.getItem("twiggy_token");

  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...options.headers,
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;

  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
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
      throw new Error(
        "You do not have permission to perform this action."
      );
    }

    throw new Error(
      data.detail || data.message || `Request failed: ${response.status}`
    );
  }

  return data;
}

// ==========================================
// QUERY PARAMETER HELPERS
// ==========================================

function appendFilters(params, filters, supportedFilters) {
  supportedFilters.forEach((key) => {
    const value = filters[key];

    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  });

  return params;
}

function buildPaginationParams(options = {}) {
  const params = new URLSearchParams();

  const limit = Number(options.limit ?? 10);
  const offset = Number(options.offset ?? 0);

  params.set(
    "limit",
    String(
      Number.isInteger(limit) && limit >= 1 && limit <= 100
        ? limit
        : 10
    )
  );

  params.set(
    "offset",
    String(
      Number.isInteger(offset) && offset >= 0 ? offset : 0
    )
  );

  return params;
}

// ==========================================
// REGISTRATION
// ==========================================

export async function registerCustomer(customerData) {
  return apiRequest("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(customerData),
  });
}

export async function verifyRegistrationOtp(email, otp) {
  return apiRequest("/api/auth/verify-registration-otp", {
    method: "POST",
    body: JSON.stringify({
      email,
      otp,
    }),
  });
}

// RESEND REGISTRATION OTP

export async function resendRegistrationOtp(email) {
  return apiRequest("/api/auth/resend-registration-otp", {
    method: "POST",
    body: JSON.stringify({
      email,
    }),
  });
}

// ==========================================
// LOGIN AND LOGOUT
// ==========================================

export async function loginCustomer(email, password) {
  const data = await apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({
      email,
      password,
    }),
  });

  if (!data.access_token) {
    throw new Error(
      "Login failed: backend did not return an access token."
    );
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
// FORGOT PASSWORD / RESEND RESET OTP
// ==========================================

export async function forgotPassword(email) {
  return apiRequest("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({
      email,
    }),
  });
}

export async function resetPassword(
  email,
  otp,
  password,
  confirmPassword
) {
  return apiRequest("/api/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({
      email,
      otp,
      password,
      confirm_password: confirmPassword,
    }),
  });
}

// ==========================================
// CHANGE PASSWORD / RESEND CHANGE OTP
// ==========================================

export async function requestPasswordChangeOtp() {
  return apiRequest("/api/auth/request-password-change-otp", {
    method: "POST",
  });
}

export async function changePassword(
  otp,
  password,
  confirmPassword
) {
  return apiRequest("/api/auth/change-password", {
    method: "POST",
    body: JSON.stringify({
      otp,
      password,
      confirm_password: confirmPassword,
    }),
  });
}

// ==========================================
// RESTAURANT SEARCH
// ==========================================

export async function getRestaurants(city = "", options = {}) {
  return searchRestaurants({
    ...options,
    city,
  });
}

export async function searchRestaurants(filters = {}) {
  const params = buildPaginationParams(filters);

  appendFilters(params, filters, [
    "city",
    "search",
    "cuisine",
    "food_preference",
    "min_rating",
    "is_open",
    "price_min",
    "price_max",
    "price_band",
  ]);

  return apiRequest(
    `/api/search/restaurants?${params.toString()}`
  );
}

// ==========================================
// RESTAURANT MENU
// ==========================================

export async function getRestaurantMenu(restaurantId, options = {}) {
  const params = buildPaginationParams(options);

  appendFilters(params, options, [
    "search",
    "veg_type",
    "min_price",
    "max_price",
    "jain_friendly",
  ]);

  return apiRequest(
    `/api/restaurants/${encodeURIComponent(restaurantId)}/menu?${params.toString()}`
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
      body: JSON.stringify({
        quantity,
      }),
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
  return apiRequest(
    `/api/orders/${encodeURIComponent(orderId)}/track`
  );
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
