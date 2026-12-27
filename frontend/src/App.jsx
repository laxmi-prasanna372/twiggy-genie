
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Home,
  Minus,
  Plus,
  ShoppingCart,
  Sparkles,
  Star,
  Trash2,
  UtensilsCrossed,
  UserRound,
  X,
} from "lucide-react";

import {
  registerCustomer,
  verifyRegistrationOtp,
  resendRegistrationOtp,
  loginCustomer,
  getCustomerProfile,
  logoutCustomer,
  searchRestaurants,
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
  forgotPassword,
  resetPassword,
  requestPasswordChangeOtp,
  changePassword,
} from "./services/api";

import "./App.css";

const PAGE_SIZE = 10;

const EMPTY_RESTAURANT_FILTERS = {
  food_preference: "",
  cuisine: "",
  min_rating: "",
  is_open: "",
  price_range: "",
};

const EMPTY_MENU_FILTERS = {
  search: "",
  veg_type: "",
  min_price: "",
  max_price: "",
  jain_friendly: "",
};

const HOME_CATEGORIES = [
  { name: "Biryani", image: "/categories/biryani.svg", terms: ["biryani", "pulao"] },
  { name: "Pizza", image: "/categories/pizza.svg", terms: ["pizza"] },
  { name: "Burgers", image: "/categories/burgers.svg", terms: ["burger"] },
  { name: "Meals", image: "/categories/meals.svg", terms: ["thali", "meal", "combo"] },
  { name: "Desserts", image: "/categories/desserts.svg", terms: ["dessert", "sweet", "brownie", "jamun", "rasmalai", "custard"] },
  { name: "Drinks", image: "/categories/drinks.svg", terms: ["drink", "juice", "shake", "beverage"] },
];

function getPasswordRequirements(password) {
  return {
    minLength: password.length >= 8,
    maxLength: password.length <= 64,
    uppercase: /[A-Z]/.test(password),
    lowercase: /[a-z]/.test(password),
    number: /[0-9]/.test(password),
    special: /[@#$%&*!]/.test(password),
    noSpaces: !/\s/.test(password),
  };
}

const PASSWORD_LABELS = {
  minLength: "At least 8 characters",
  maxLength: "Maximum 64 characters",
  uppercase: "One uppercase letter (A-Z)",
  lowercase: "One lowercase letter (a-z)",
  number: "One number (0-9)",
  special: "One special character (@ # $ % & * !)",
  noSpaces: "No spaces",
};

function PasswordRequirements({ password }) {
  const requirements = getPasswordRequirements(password);

  return (
    <div className="password-requirements">
      <p>Password must contain:</p>

      {Object.entries(requirements).map(([key, valid]) => (
        <p
          key={key}
          style={{
            color: valid ? "green" : "gray",
            margin: "4px 0",
          }}
        >
          {valid ? "✓" : "○"} {PASSWORD_LABELS[key]}
        </p>
      ))}
    </div>
  );
}

function getDishImage(dish) {
  // The API returns only reviewed, dish-specific image URLs.
  return typeof dish.image_url === "string" && dish.image_url.trim()
    ? dish.image_url
    : null;
}

function DishThumbnail({ dish }) {
  const [failed, setFailed] = useState(false);
  const image = getDishImage(dish);

  if (!image || failed) {
    return (
      <div className="dish-thumbnail-placeholder" aria-label="Food photo unavailable">
        <span aria-hidden="true">🍽️</span>
      </div>
    );
  }

  return (
    <img
      className="dish-thumbnail"
      src={image}
      alt={dish.dish_name || dish.name || "Food item"}
      loading="lazy"
      onError={() => setFailed(true)}
    />
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [budgetInput, setBudgetInput] = useState("500");

  const [restaurants, setRestaurants] = useState([]);
  const [homeDishes, setHomeDishes] = useState([]);
  const [homeDishLoading, setHomeDishLoading] = useState(false);
  const [homeCategory, setHomeCategory] = useState("");
  const [restaurantTotal, setRestaurantTotal] = useState(0);
  const [restaurantPage, setRestaurantPage] = useState(0);

  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [menu, setMenu] = useState([]);
  const [menuTotal, setMenuTotal] = useState(0);
  const [menuPage, setMenuPage] = useState(0);

  const [cart, setCart] = useState(null);
  const [view, setView] = useState("home");
  const [authMode, setAuthMode] = useState("login");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [city, setCity] = useState("");
  const [search, setSearch] = useState("");

  const [restaurantFilters, setRestaurantFilters] = useState(
    EMPTY_RESTAURANT_FILTERS
  );

  const [menuFilters, setMenuFilters] = useState(EMPTY_MENU_FILTERS);

  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isChatOpen, setIsChatOpen] = useState(false);

  const [checkout, setCheckout] = useState(null);
  const [approved, setApproved] = useState(false);
  const [highValueApproved, setHighValueApproved] = useState(false);

  const [orderId, setOrderId] = useState("");
  const [trackedOrder, setTrackedOrder] = useState(null);

  useEffect(() => {
    if (!isCartOpen && !isChatOpen) return undefined;

    const previousOverflow = document.body.style.overflow;
    if (isCartOpen) document.body.style.overflow = "hidden";
    const closeOnEscape = (event) => {
      if (event.key === "Escape") {
        setIsCartOpen(false);
        setIsChatOpen(false);
      }
    };
    window.addEventListener("keydown", closeOnEscape);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [isCartOpen, isChatOpen]);

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirm_password: "",
    city: "Hyderabad",
    address: "",
    diet: "veg",
    allergens: [],
    budget: 500,
  });

  const [registrationEmail, setRegistrationEmail] = useState("");
  const [registrationOtp, setRegistrationOtp] = useState("");

  const [resetEmail, setResetEmail] = useState("");
  const [resetOtp, setResetOtp] = useState("");
  const [resetPasswordInput, setResetPasswordInput] = useState("");
  const [confirmResetPassword, setConfirmResetPassword] = useState("");

  const [changeOtp, setChangeOtp] = useState("");
  const [changePasswordInput, setChangePasswordInput] = useState("");
  const [confirmChangePassword, setConfirmChangePassword] = useState("");
  const [showChangePassword, setShowChangePassword] = useState(false);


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

  // INITIAL LOAD

  useEffect(() => {
    loadRestaurants();
    restoreSession();
    // Load once on mount; these handlers intentionally use their initial state.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // RESTORE SESSION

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

  // RESTAURANT SEARCH

  async function loadRestaurants(
    searchCity = city,
    page = 0,
    filters = restaurantFilters,
    searchText = search
  ) {
    try {
      setLoading(true);
      setError("");

      const priceRanges = {
        under150: { price_min: "", price_max: "149" },
        "150-300": { price_min: "150", price_max: "300" },
        "300-500": { price_min: "301", price_max: "500" },
        above500: { price_min: "501", price_max: "" },
      };

      const selectedPrice = priceRanges[filters.price_range] || {
        price_min: "",
        price_max: "",
      };

      const result = await searchRestaurants({
        city: searchCity.trim(),
        search: searchText.trim(),
        food_preference: filters.food_preference,
        cuisine: filters.cuisine,
        min_rating: filters.min_rating,
        is_open: filters.is_open,
        price_min: selectedPrice.price_min,
        price_max: selectedPrice.price_max,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      });

      setRestaurants(result.restaurants || []);
      setRestaurantTotal(result.total || 0);
      setRestaurantPage(page);

      const restaurantRows = result.restaurants || [];
      setHomeDishLoading(restaurantRows.length > 0);
      Promise.allSettled(
        restaurantRows.slice(0, 4).map(async (restaurant) => {
          const menuResult = await getRestaurantMenu(restaurant.id, {
            limit: 100,
            offset: 0,
          });
          return (menuResult.menu || []).map((dish) => ({
            ...dish,
            restaurant_name: restaurant.name,
            restaurant_rating: restaurant.rating,
          }));
        })
      ).then((menuResults) => {
        const nextDishes = menuResults
          .filter((item) => item.status === "fulfilled")
          .flatMap((item) => item.value)
          .filter((dish) => dish.is_available !== false)
          .sort((first, second) => Number(Boolean(second.image_url)) - Number(Boolean(first.image_url)));
        const seenDishKeys = new Set();
        setHomeDishes(nextDishes.filter((dish) => {
          const key = `${dish.restaurant_id}:${dish.name.trim().toLowerCase()}`;
          if (seenDishKeys.has(key)) return false;
          seenDishKeys.add(key);
          return true;
        }));
        setHomeDishLoading(false);
      });
    } catch (err) {
      setError(err.message || "Unable to load restaurants.");
    } finally {
      setLoading(false);
    }
  }

  function updateRestaurantFilter(field, value) {
    setRestaurantFilters((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function clearRestaurantFilters() {
    const cleared = { ...EMPTY_RESTAURANT_FILTERS };

    setRestaurantFilters(cleared);
    setSearch("");

    loadRestaurants(city, 0, cleared, "");
  }

  function removeRestaurantFilter(field) {
    const updated = {
      ...restaurantFilters,
      [field]: "",
    };

    setRestaurantFilters(updated);
    loadRestaurants(city, 0, updated, search);
  }

  // RESTAURANT MENU

  async function openRestaurant(restaurant) {
    setSelectedRestaurant(restaurant);
    setMenu([]);
    setMenuTotal(0);
    setMenuPage(0);
    setError("");
    setNotice("");
    setView("menu");

    const foodPreference = restaurantFilters.food_preference;

    const priceRanges = {
      under150: { min_price: "", max_price: "149" },
      under300: { min_price: "", max_price: "300" },
      "150-300": { min_price: "150", max_price: "300" },
      "300-500": { min_price: "301", max_price: "500" },
      above500: { min_price: "501", max_price: "" },
    };

    const selectedPrice = priceRanges[restaurantFilters.price_range] || {
      min_price: "",
      max_price: "",
    };

    const filters = {
      ...EMPTY_MENU_FILTERS,
      veg_type:
        foodPreference === "veg" || foodPreference === "nonveg"
          ? foodPreference
          : "",
      jain_friendly: foodPreference === "jain" ? "true" : "",
      ...selectedPrice,
    };

    setMenuFilters(filters);

    await loadMenu(restaurant.id, 0, filters);
  }

  async function loadMenu(
    restaurantId,
    page = 0,
    filters = menuFilters
  ) {
    if (!restaurantId) {
      setError("Restaurant ID is missing. Please select a restaurant again.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const result = await getRestaurantMenu(restaurantId, {
        search: filters.search,
        veg_type: filters.veg_type,
        min_price: filters.min_price,
        max_price: filters.max_price,
        jain_friendly: filters.jain_friendly,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      });

      setMenu(result.menu || []);
      setMenuTotal(result.total_dishes || 0);
      setMenuPage(page);
    } catch (err) {
      setMenu([]);
      setMenuTotal(0);
      setError(err.message || "Unable to load this restaurant's menu.");
    } finally {
      setLoading(false);
    }
  }

  function updateMenuFilter(field, value) {
    setMenuFilters((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function applyMenuFilters() {
    if (!selectedRestaurant) return;

    loadMenu(selectedRestaurant.id, 0, menuFilters);
  }

  function clearMenuFilters() {
    const cleared = { ...EMPTY_MENU_FILTERS };

    setMenuFilters(cleared);

    if (selectedRestaurant) {
      loadMenu(selectedRestaurant.id, 0, cleared);
    }
  }

  // CART

  async function loadCart() {
    try {
      const result = await getCart();
      setCart(result);
    } catch (err) {
      setError(err.message || "Unable to load cart.");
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
      setError(err.message || "Unable to add this item.");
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
      setError(err.message || "Unable to update cart.");
    }
  }

  // BUDGET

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
      setError(err.message || "Unable to update budget.");
    } finally {
      setLoading(false);
    }
  }

  // PROFILE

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

    if (cleanedProfile.email !== user.email.toLowerCase()) {
      setError(
        "Changing your email address is not available here. Your registered email is used for OTP verification."
      );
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
      setError(err.message || "Unable to update profile.");
    } finally {
      setLoading(false);
    }
  }

  function openProfile() {
    setIsCartOpen(false);
    setIsChatOpen(false);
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

    setShowChangePassword(false);
    setChangeOtp("");
    setChangePasswordInput("");
    setConfirmChangePassword("");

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

  // PASSWORD VALIDATION

  function handlePasswordChange(value) {
    setForm((previous) => ({
      ...previous,
      password: value,
    }));

  }

  function validatePassword(password) {
    const requirements = getPasswordRequirements(password);

    if (Object.values(requirements).some((value) => !value)) {
      throw new Error("Please satisfy all password requirements.");
    }
  }

  // AUTHENTICATION

  async function handleAuth(event) {
    event.preventDefault();

    setError("");
    setNotice("");
    setLoading(true);

    try {
      if (authMode === "register") {
        if (form.password !== form.confirm_password) {
          throw new Error("Passwords do not match.");
        }

        validatePassword(form.password);

        const email = form.email.trim().toLowerCase();

        await registerCustomer({
          ...form,
          email,
          budget: Number(form.budget),
        });

        setRegistrationEmail(email);
        setRegistrationOtp("");
        setAuthMode("verify-registration");

        setNotice(
          "A 6-digit verification code has been sent to your email. It expires in 5 minutes."
        );
      } else if (authMode === "login") {
        await loginCustomer(
          form.email.trim().toLowerCase(),
          form.password
        );

        const profile = await getCustomerProfile();

        setUser(profile);
        setBudgetInput(String(profile.budget ?? 500));

        await loadCart();

        setView("home");
        setNotice("Welcome to Twiggy Genie!");
      }
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  // VERIFY REGISTRATION OTP

  async function handleVerifyRegistration(event) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (!/^\d{6}$/.test(registrationOtp)) {
      setError("Please enter a valid 6-digit OTP.");
      return;
    }

    try {
      setLoading(true);

      await verifyRegistrationOtp(
        registrationEmail,
        registrationOtp.trim()
      );

      setRegistrationOtp("");

      setForm((previous) => ({
        ...previous,
        password: "",
        confirm_password: "",
      }));

      setAuthMode("login");

      setNotice(
        "Your account has been created successfully! Please log in."
      );
    } catch (err) {
      setError(err.message || "OTP verification failed.");
    } finally {
      setLoading(false);
    }
  }

  // RESEND REGISTRATION OTP

  async function handleResendRegistrationOtp() {
    setError("");
    setNotice("");

    if (!registrationEmail) {
      setError("Email address is missing. Please register again.");
      return;
    }

    try {
      setLoading(true);

      await resendRegistrationOtp(registrationEmail);

      setRegistrationOtp("");

      setNotice(
        "A new registration OTP has been sent. It expires in 5 minutes. Use the latest OTP."
      );
    } catch (err) {
      setError(err.message || "Unable to resend registration OTP.");
    } finally {
      setLoading(false);
    }
  }

  // FORGOT PASSWORD

  async function handleForgotPassword(event) {
    event.preventDefault();

    setError("");
    setNotice("");

    const email = form.email.trim().toLowerCase();

    if (!email) {
      setError("Please enter your email address.");
      return;
    }

    try {
      setLoading(true);

      await forgotPassword(email);

      setResetEmail(email);
      setResetOtp("");
      setResetPasswordInput("");
      setConfirmResetPassword("");

      setAuthMode("reset");

      setNotice(
        "If an account exists for this email, a 6-digit OTP has been sent. It expires in 5 minutes."
      );
    } catch (err) {
      setError(err.message || "Unable to process your request.");
    } finally {
      setLoading(false);
    }
  }

  // RESET PASSWORD

  async function handleResetPassword(event) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (!/^\d{6}$/.test(resetOtp)) {
      setError("Please enter a valid 6-digit OTP.");
      return;
    }

    if (resetPasswordInput !== confirmResetPassword) {
      setError("Passwords do not match.");
      return;
    }

    try {
      validatePassword(resetPasswordInput);

      setLoading(true);

      await resetPassword(
        resetEmail,
        resetOtp.trim(),
        resetPasswordInput,
        confirmResetPassword
      );

      setResetOtp("");
      setResetPasswordInput("");
      setConfirmResetPassword("");
      setResetEmail("");

      setForm((previous) => ({
        ...previous,
        password: "",
      }));

      setAuthMode("login");

      setNotice(
        "Your password has been reset successfully. Please log in with your new password."
      );
    } catch (err) {
      setError(err.message || "Unable to reset password.");
    } finally {
      setLoading(false);
    }
  }

  // RESEND FORGOT PASSWORD OTP

  async function handleResendResetOtp() {
    setError("");
    setNotice("");

    if (!resetEmail) {
      setError("Email address is missing. Please request an OTP again.");
      return;
    }

    try {
      setLoading(true);

      await forgotPassword(resetEmail);

      setResetOtp("");
      setResetPasswordInput("");
      setConfirmResetPassword("");

      setNotice(
        "A new OTP has been sent to your email. It expires in 5 minutes. Use the latest OTP."
      );
    } catch (err) {
      setError(err.message || "Unable to resend OTP.");
    } finally {
      setLoading(false);
    }
  }

  // CHANGE PASSWORD: SEND OTP

  async function handleRequestPasswordChangeOtp() {
    setError("");
    setNotice("");

    try {
      setLoading(true);

      await requestPasswordChangeOtp();

      setShowChangePassword(true);
      setChangeOtp("");
      setChangePasswordInput("");
      setConfirmChangePassword("");

      setNotice(
        "A password-change OTP has been sent to your registered email. It expires in 5 minutes."
      );
    } catch (err) {
      setError(err.message || "Unable to send password-change OTP.");
    } finally {
      setLoading(false);
    }
  }

  // RESEND CHANGE PASSWORD OTP

  async function handleResendChangeOtp() {
    setError("");
    setNotice("");

    try {
      setLoading(true);

      await requestPasswordChangeOtp();

      setChangeOtp("");
      setChangePasswordInput("");
      setConfirmChangePassword("");

      setNotice(
        "A new password-change OTP has been sent. It expires in 5 minutes. Use the latest OTP."
      );
    } catch (err) {
      setError(err.message || "Unable to resend password-change OTP.");
    } finally {
      setLoading(false);
    }
  }

  // CHANGE PASSWORD: VERIFY OTP

  async function handleChangePassword(event) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (!/^\d{6}$/.test(changeOtp)) {
      setError("Please enter a valid 6-digit OTP.");
      return;
    }

    if (changePasswordInput !== confirmChangePassword) {
      setError("Passwords do not match.");
      return;
    }

    try {
      validatePassword(changePasswordInput);

      setLoading(true);

      await changePassword(
        changeOtp.trim(),
        changePasswordInput,
        confirmChangePassword
      );

      setShowChangePassword(false);
      setChangeOtp("");
      setChangePasswordInput("");
      setConfirmChangePassword("");

      setNotice(
        "Your password has been changed successfully. Use your new password the next time you log in."
      );
    } catch (err) {
      setError(err.message || "Unable to change password.");
    } finally {
      setLoading(false);
    }
  }

  // LOGOUT

  function handleLogout() {
    setIsCartOpen(false);
    setIsChatOpen(false);
    logoutCustomer();

    setUser(null);
    setCart(null);
    setCheckout(null);
    setTrackedOrder(null);
    setChatMessages([]);

    setView("home");
    setNotice("You have logged out.");
  }

  // CHECKOUT AND APPROVAL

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
      setError(err.message || "Unable to preview your order.");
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
      setError(err.message || "Unable to approve order.");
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
      setError(err.message || "Unable to record additional approval.");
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
      setError(err.message || "Unable to place order.");
    } finally {
      setLoading(false);
    }
  }

  // ORDER TRACKING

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
      setError(err.message || "Unable to track order.");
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
      setError(err.message || "Unable to cancel order.");
    } finally {
      setLoading(false);
    }
  }

  // AI CHAT

  async function handleChat(event) {
    event.preventDefault();

    const message = chatInput.trim();

    if (!message) return;

    if (!user) {
      setNotice("Please log in to use the AI assistant.");
      setIsChatOpen(false);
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
      setError(err.message || "Twiggy could not respond. Please try again.");
    } finally {
      setChatLoading(false);
    }
  }

  const totalQuantity = cart?.total_quantity || 0;
  const selectedHomeCategory = HOME_CATEGORIES.find(
    (category) => category.name === homeCategory
  );
  const visibleHomeDishes = (selectedHomeCategory
    ? homeDishes.filter((dish) => {
        const searchable = `${dish.name} ${dish.category || ""} ${dish.description || ""}`.toLowerCase();
        return selectedHomeCategory.terms.some((term) => searchable.includes(term));
      })
    : homeDishes
  ).slice(0, 4);

  // UI STARTS HERE

  return (
    <div className="app">
      <header className="navbar">
        <button className="brand" onClick={() => { setIsCartOpen(false); setIsChatOpen(false); setView("home"); }}>
          🍽️ Twiggy Genie
        </button>

        <nav aria-label="Main navigation">
          <button className={view === "home" ? "nav-active" : ""} onClick={() => { setIsCartOpen(false); setIsChatOpen(false); setView("home"); }}><Home size={17} /> Home</button>

          <button onClick={() => { setIsCartOpen(false); setIsChatOpen(false); setView("home"); document.getElementById("explore-food")?.scrollIntoView({ behavior: "smooth", block: "center" }); }}>Explore Food</button>

          <button className={isCartOpen ? "nav-active" : ""} onClick={() => { setIsChatOpen(false); setIsCartOpen(true); }}>
            <ShoppingCart size={17} /> Cart <span className="nav-count">{totalQuantity}</span>
          </button>

          <button className={isChatOpen ? "nav-active" : ""} onClick={() => { setIsCartOpen(false); setIsChatOpen(true); }}><Sparkles size={17} /> AI Assistant</button>

          <button onClick={() => { setIsCartOpen(false); setIsChatOpen(false); setView("tracking"); }}>Track Order</button>

          <button onClick={openProfile}><UserRound size={16} /> My Profile</button>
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
            onClick={() => { setIsCartOpen(false); setIsChatOpen(false); setView("auth"); }}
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

        {/* HOME PAGE */}

        {view === "home" && (
          <div className="home-layout">
          <div className="home-content">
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
                  onClick={() => { setIsCartOpen(false); setIsChatOpen(true); }}
                >
                  Chat with Twiggy →
                </button>
              </div>

              <div className="hero-art" aria-label="Illustrated meal and snacks">
                <img className="hero-art-main" src="/categories/meals.svg" alt="Illustrated Indian meal platter" />
                <img className="hero-art-pizza" src="/categories/pizza.svg" alt="" />
                <img className="hero-art-drink" src="/categories/drinks.svg" alt="" />
              </div>
            </section>

            <section className="home-section explore-section" id="explore-food">
              <div className="home-section-heading">
                <div><p className="eyebrow">A LITTLE INSPIRATION</p><h2>Explore food</h2></div>
                {homeCategory && <button className="text-action" onClick={() => setHomeCategory("")}>View all <ArrowRight size={15} /></button>}
              </div>
              <div className="category-grid">
                {HOME_CATEGORIES.map((category) => (
                  <button type="button" key={category.name} className={`category-card ${homeCategory === category.name ? "category-active" : ""}`} onClick={() => setHomeCategory((current) => current === category.name ? "" : category.name)} aria-pressed={homeCategory === category.name}>
                    <span className="category-art"><img src={category.image} alt="" loading="lazy" /></span><span>{category.name}</span>
                  </button>
                ))}
              </div>
            </section>

            <section className="home-section">
              <div className="home-section-heading">
                <div><p className="eyebrow">PICKED FROM LIVE MENUS</p><h2>{homeCategory || "Popular dishes"}</h2></div>
                {homeDishLoading && <span className="subtle-label">Finding dishes…</span>}
              </div>
              {visibleHomeDishes.length ? (
                <div className="popular-grid">
                  {visibleHomeDishes.map((dish) => (
                    <article className="popular-card" key={`${dish.restaurant_id}-${dish.id}`}>
                      <div className="popular-image-wrap"><DishThumbnail dish={dish} />{dish.rating != null && <span className="rating-pill"><Star size={13} fill="currentColor" /> {dish.rating}</span>}</div>
                      <div className="popular-copy"><p className="dish-source">{dish.restaurant_name}</p><h3>{dish.name}</h3><p className="popular-description">{dish.description || dish.category || "From the restaurant menu"}</p>
                        <div className="popular-bottom"><strong>₹{dish.price}</strong><button type="button" className="small-add" onClick={() => handleAddToCart(dish)} aria-label={`Add ${dish.name} to cart`}><Plus size={16} /> Add</button></div>
                      </div>
                    </article>
                  ))}
                </div>
              ) : <div className="home-empty">{homeDishLoading ? "Loading current restaurant menus…" : homeCategory ? `No ${homeCategory.toLowerCase()} dishes in the currently loaded menus.` : "Restaurant dishes will appear here when the API returns menus."}</div>}
            </section>

            <section className="home-section featured-section">
              <div className="home-section-heading"><div><p className="eyebrow">GOOD PLACES, REAL MENUS</p><h2>Featured restaurants</h2></div><button className="text-action" onClick={() => document.getElementById("restaurant-discovery")?.scrollIntoView({ behavior: "smooth" })}>Browse all <ArrowRight size={15} /></button></div>
              <div className="featured-grid">
                {restaurants.slice(0, 3).map((restaurant, index) => (
                  <button type="button" className={`featured-card featured-tone-${index + 1}`} key={restaurant.id} onClick={() => openRestaurant(restaurant)}>
                    <span className="featured-art" aria-hidden="true">{["🍲", "🌿", "🥘"][index]}</span>
                    <span className="featured-info"><strong>{restaurant.name}</strong><span>{restaurant.cuisine || "Cuisine details unavailable"}</span><span className="featured-rating">{restaurant.rating != null && <><Star size={14} fill="currentColor" /> {restaurant.rating} · </>}{restaurant.city}</span></span><ArrowRight className="featured-arrow" size={17} />
                  </button>
                ))}
                {!restaurants.length && <div className="home-empty">Restaurants from the API will appear here.</div>}
              </div>
            </section>

            <section className="section discovery-section" id="restaurant-discovery">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">EXPLORE</p>
                  <h2>Find your next favourite meal</h2>
                </div>

                <span>{restaurantTotal} restaurants found</span>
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
                  disabled={loading}
                  onClick={() =>
                    loadRestaurants(city, 0, restaurantFilters, search)
                  }
                >
                  Search
                </button>
              </div>

              <div className="filter-panel">
                <h3>Filter Restaurants</h3>

                <div className="filter-grid">
                  <div>
                    <label>Food preference</label>

                    <select
                      value={restaurantFilters.food_preference}
                      onChange={(e) =>
                        updateRestaurantFilter(
                          "food_preference",
                          e.target.value
                        )
                      }
                    >
                      <option value="">All food types</option>
                      <option value="veg">Vegetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="jain">Jain</option>
                    </select>
                  </div>

                  <div>
                    <label>Cuisine</label>

                    <input
                      placeholder="e.g. Indian, Chinese, Italian"
                      value={restaurantFilters.cuisine}
                      onChange={(e) =>
                        updateRestaurantFilter("cuisine", e.target.value)
                      }
                    />
                  </div>

                  <div>
                    <label>Minimum rating</label>

                    <select
                      value={restaurantFilters.min_rating}
                      onChange={(e) =>
                        updateRestaurantFilter("min_rating", e.target.value)
                      }
                    >
                      <option value="">Any rating</option>
                      <option value="3">3+ stars</option>
                      <option value="4">4+ stars</option>
                      <option value="4.5">4.5+ stars</option>
                    </select>
                  </div>

                  <div>
                    <label>Availability</label>

                    <select
                      value={restaurantFilters.is_open}
                      onChange={(e) =>
                        updateRestaurantFilter("is_open", e.target.value)
                      }
                    >
                      <option value="">All restaurants</option>
                      <option value="true">Open now</option>
                      <option value="false">Closed</option>
                    </select>
                  </div>

                  <div>
                    <label>Estimated average dish price</label>

                    <select
                      value={restaurantFilters.price_range}
                      onChange={(e) =>
                        updateRestaurantFilter("price_range", e.target.value)
                      }
                    >
                      <option value="">Any price</option>
                      <option value="under150">Under ₹150</option>
                      <option value="150-300">₹150–₹300</option>
                      <option value="300-500">₹301–₹500</option>
                      <option value="above500">Above ₹500</option>
                    </select>
                  </div>
                </div>

                <div className="filter-actions">
                  <button
                    className="primary-btn"
                    disabled={loading}
                    onClick={() =>
                      loadRestaurants(city, 0, restaurantFilters, search)
                    }
                  >
                    Apply Filters
                  </button>

                  <button
                    className="outline-btn"
                    disabled={loading}
                    onClick={clearRestaurantFilters}
                  >
                    Clear All
                  </button>
                </div>

                <div className="selected-filters">
                  {Object.entries(restaurantFilters).map(
                    ([field, value]) =>
                      value && (
                        <button
                          key={field}
                          className="filter-chip"
                          onClick={() => removeRestaurantFilter(field)}
                        >
                          {field.replaceAll("_", " ")}: {value} ×
                        </button>
                      )
                  )}
                </div>
              </div>

              {loading && <p>Loading restaurants...</p>}

              <div className="restaurant-grid">
                {restaurants.map((restaurant) => (
                  <article className="restaurant-card" key={restaurant.id}>
                    <div className="restaurant-art">🍛</div>

                    <div className="card-content">
                      <div className="card-title">
                        <h3>{restaurant.name}</h3>
                        <span>⭐ {restaurant.rating ?? "—"}</span>
                      </div>

                      <p>{restaurant.cuisine || "Multi-cuisine"}</p>
                      <p>📍 {restaurant.city}</p>
                      <p>{restaurant.is_open ? "🟢 Open" : "🔴 Closed"}</p>

                      <p>
                        💰 Estimated average dish price:{" "}
                        {restaurant.estimated_price_per_person != null
                          ? `₹${restaurant.estimated_price_per_person}`
                          : "Not available"}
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

              {!loading && restaurants.length === 0 && (
                <p className="empty">
                  No restaurants found. Try changing your filters or city.
                </p>
              )}

              <div className="pagination">
                <button
                  className="outline-btn"
                  disabled={loading || restaurantPage === 0}
                  onClick={() =>
                    loadRestaurants(
                      city,
                      restaurantPage - 1,
                      restaurantFilters,
                      search
                    )
                  }
                >
                  ← Previous
                </button>

                <span>
                  Page {restaurantPage + 1} of{" "}
                  {Math.max(1, Math.ceil(restaurantTotal / PAGE_SIZE))}
                </span>

                <button
                  className="outline-btn"
                  disabled={
                    loading ||
                    (restaurantPage + 1) * PAGE_SIZE >= restaurantTotal
                  }
                  onClick={() =>
                    loadRestaurants(
                      city,
                      restaurantPage + 1,
                      restaurantFilters,
                      search
                    )
                  }
                >
                  Next →
                </button>
              </div>
            </section>
          </div>

          <aside hidden className="home-rail" aria-label="Your assistant and cart">
            <section className="rail-card assistant-card">
              <div className="rail-heading"><div className="rail-avatar"><Sparkles size={19} /></div><div><h2>Twiggy Genie</h2><p>Your AI food assistant</p></div><span className="online-dot" title="Assistant available" /></div>
              <div className="rail-messages" aria-live="polite">
                {!chatMessages.length ? <div className="assistant-welcome"><span className="assistant-mini-mark"><UtensilsCrossed size={17} /></span><p>Hi! Tell me what you’re craving and I’ll help you explore the live menu.</p></div> : chatMessages.slice(-5).map((message, index) => <div className={`rail-bubble ${message.role}`} key={`${message.role}-${index}`}>{message.text}</div>)}
                {chatLoading && <div className="rail-typing"><i /><i /><i /><span>Twiggy is thinking</span></div>}
              </div>
              <div className="quick-prompts">{["Vegetarian ideas", "Something under ₹300", "Show my cart"].map((prompt) => <button type="button" key={prompt} onClick={() => prompt === "Show my cart" ? setView("cart") : setChatInput(prompt)}>{prompt}</button>)}</div>
              <form className="rail-chat-form" onSubmit={handleChat}><label className="sr-only" htmlFor="home-chat-input">Ask Twiggy about food</label><input id="home-chat-input" value={chatInput} onChange={(event) => setChatInput(event.target.value)} placeholder="Ask anything about food…" maxLength={2000} /><button type="submit" disabled={chatLoading || !chatInput.trim()} aria-label="Send message"><ArrowRight size={19} /></button></form>
            </section>

            <section className="rail-card cart-card">
              <div className="cart-card-heading"><h2><ShoppingCart size={19} /> Your cart</h2><span>{totalQuantity} {totalQuantity === 1 ? "item" : "items"}</span></div>
              {!cart?.items?.length ? <div className="cart-empty"><ShoppingCart size={27} /><p>Your cart is ready for something delicious.</p><button type="button" className="text-action" onClick={() => document.getElementById("restaurant-discovery")?.scrollIntoView({ behavior: "smooth" })}>Explore restaurants <ArrowRight size={14} /></button></div> : <>
                <div className="rail-cart-items">{cart.items.slice(0, 3).map((item) => <div className="rail-cart-item" key={item.dish_id}><DishThumbnail dish={item} /><div className="rail-cart-copy"><strong>{item.dish_name}</strong><span>₹{item.unit_price}</span><div className="rail-quantity"><button type="button" aria-label={`Decrease ${item.dish_name}`} onClick={() => changeQuantity(item, item.quantity - 1)}><Minus size={13} /></button><span>{item.quantity}</span><button type="button" aria-label={`Increase ${item.dish_name}`} onClick={() => changeQuantity(item, item.quantity + 1)}><Plus size={13} /></button></div></div><button type="button" className="remove-cart-item" aria-label={`Remove ${item.dish_name}`} onClick={() => changeQuantity(item, 0)}><Trash2 size={15} /></button></div>)}</div>
                {cart.items.length > 3 && <p className="more-cart-items">+{cart.items.length - 3} more items</p>}
                <div className="rail-subtotal"><span>Subtotal</span><strong>₹{cart.subtotal}</strong></div><p className="delivery-note">Delivery and applicable charges are shown in order preview.</p><button type="button" className="primary-btn full-btn checkout-cta" onClick={openCheckout}>Proceed to order <ArrowRight size={17} /></button>
              </>}
              <div className="cart-promo"><Sparkles size={17} /><span>Need a hand choosing? Ask Twiggy to find your next favourite.</span></div>
            </section>
          </aside>
          </div>
        )}

        {/* RESTAURANT MENU PAGE */}

        {view === "menu" && selectedRestaurant && (
          <section className="section">
            <button
              className="back-btn"
              onClick={() => {
                setView("home");
                setMenu([]);
                setMenuTotal(0);
              }}
            >
              ← Back to Restaurants
            </button>

            <div className="section-heading">
              <div>
                <p className="eyebrow">EXPLORE OUR MENU</p>
                <h2>{selectedRestaurant.name}</h2>
                <p>
                  {selectedRestaurant.cuisine || "Multi-cuisine"} ·{" "}
                  {selectedRestaurant.city}
                </p>
              </div>

              <span>{menuTotal} dishes available in results</span>
            </div>

            <div className="filter-panel">
              <h3>Find your food</h3>

              <div className="filter-grid">
                <div>
                  <label>Search dishes</label>
                  <input
                    placeholder="Search dish name..."
                    value={menuFilters.search}
                    onChange={(e) =>
                      updateMenuFilter("search", e.target.value)
                    }
                  />
                </div>

                <div>
                  <label>Food type</label>
                  <select
                    value={menuFilters.veg_type}
                    onChange={(e) =>
                      updateMenuFilter("veg_type", e.target.value)
                    }
                  >
                    <option value="">All food types</option>
                    <option value="veg">Vegetarian</option>
                    <option value="nonveg">Non-vegetarian</option>
                    <option value="egg">Contains egg</option>
                  </select>
                </div>

                <div>
                  <label>Minimum price (₹)</label>
                  <input
                    type="number"
                    min="0"
                    placeholder="Minimum"
                    value={menuFilters.min_price}
                    onChange={(e) =>
                      updateMenuFilter("min_price", e.target.value)
                    }
                  />
                </div>

                <div>
                  <label>Maximum price (₹)</label>
                  <input
                    type="number"
                    min="0"
                    placeholder="Maximum"
                    value={menuFilters.max_price}
                    onChange={(e) =>
                      updateMenuFilter("max_price", e.target.value)
                    }
                  />
                </div>

                <div>
                  <label>Jain-friendly food</label>
                  <select
                    value={menuFilters.jain_friendly}
                    onChange={(e) =>
                      updateMenuFilter("jain_friendly", e.target.value)
                    }
                  >
                    <option value="">All dishes</option>
                    <option value="true">Jain-friendly only</option>
                    <option value="false">Not Jain-friendly</option>
                  </select>
                </div>
              </div>

              <div className="filter-actions">
                <button
                  className="primary-btn"
                  onClick={applyMenuFilters}
                  disabled={loading}
                >
                  Apply Filters
                </button>

                <button
                  className="outline-btn"
                  onClick={clearMenuFilters}
                  disabled={loading}
                >
                  Clear Filters
                </button>
              </div>
            </div>

            {loading && <p>Loading menu...</p>}

            {!loading && menu.length === 0 && (
              <p className="empty">
                No dishes found. Try changing your filters.
              </p>
            )}

            <div className="menu-grid">
              {menu.map((dish) => {
                const image = getDishImage(dish);

                return (
                  <article className="dish-card" key={dish.id}>
                    <div className="dish-image-wrapper">
                      {image && <img
                        className="dish-image"
                        src={image}
                        alt={dish.name}
                        loading="lazy"
                        onError={(event) => {
                          event.currentTarget.onerror = null;
                          event.currentTarget.style.display = "none";

                          const placeholder =
                            event.currentTarget.nextElementSibling;

                          if (placeholder) {
                            placeholder.style.display = "flex";
                          }
                        }}
                      />}

                      <div
                        className="dish-image-placeholder"
                        style={{ display: image ? "none" : "grid" }}
                      >
                        🍽️
                        <span>Image unavailable</span>
                      </div>
                    </div>

                    <div className="dish-info">
                      <div className="dish-name-row">
                        <h3>{dish.name}</h3>
                        {dish.rating != null && <span className="dish-menu-rating" aria-label={`Rating ${dish.rating} out of 5`}><Star size={14} fill="currentColor" /> {dish.rating}</span>}
                      </div>

                      <p className="dish-description">
                        {dish.description ||
                          "Freshly prepared with care."}
                      </p>

                      <p>
                        {dish.veg_type === "veg"
                          ? "🟢 Vegetarian"
                          : dish.veg_type === "egg"
                            ? "🟡 Contains egg"
                            : "🔴 Non-vegetarian"}
                      </p>

                      <p className="dish-category">
                        {dish.category || "Food"}
                      </p>

                      <div className="dish-meta">
                        <strong>₹{dish.price}</strong>
                        <span>{dish.prep_minutes ?? "—"} min</span>
                      </div>

                      {dish.jain_friendly && (
                        <span className="tag">Jain friendly</span>
                      )}

                      {dish.is_popular && (
                        <span className="tag">Popular</span>
                      )}

                      {dish.is_recommended && (
                        <span className="tag">Recommended</span>
                      )}

                      <button
                        className="primary-btn dish-add-btn"
                        disabled={dish.is_available === false}
                        onClick={() => handleAddToCart(dish)}
                      >
                        {dish.is_available === false
                          ? "Unavailable"
                          : "Add to Cart +"}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>

            {menuTotal > PAGE_SIZE && (
              <div className="pagination">
                <button
                  className="outline-btn"
                  disabled={loading || menuPage === 0}
                  onClick={() =>
                    loadMenu(
                      selectedRestaurant.id,
                      menuPage - 1,
                      menuFilters
                    )
                  }
                >
                  ← Previous
                </button>

                <span>
                  Page {menuPage + 1} of{" "}
                  {Math.max(1, Math.ceil(menuTotal / PAGE_SIZE))}
                </span>

                <button
                  className="outline-btn"
                  disabled={
                    loading ||
                    (menuPage + 1) * PAGE_SIZE >= menuTotal
                  }
                  onClick={() =>
                    loadMenu(
                      selectedRestaurant.id,
                      menuPage + 1,
                      menuFilters
                    )
                  }
                >
                  Next →
                </button>
              </div>
            )}
          </section>
        )}

        {/* AUTHENTICATION */}

        {view === "auth" && (
          <section className="auth-card">
            <p className="eyebrow">WELCOME TO TWIGGY GENIE</p>

            <h2>
              {authMode === "login" && "Welcome back!"}
              {authMode === "register" && "Create your account"}
              {authMode === "verify-registration" && "Verify your email"}
              {authMode === "forgot" && "Forgot your password?"}
              {authMode === "reset" && "Reset your password"}
            </h2>

            {(authMode === "login" || authMode === "register") && (
              <div className="auth-tabs">
                <button
                  className={authMode === "login" ? "active" : ""}
                  onClick={() => {
                    setAuthMode("login");
                    setError("");
                    setNotice("");
                  }}
                >
                  Login
                </button>

                <button
                  className={authMode === "register" ? "active" : ""}
                  onClick={() => {
                    setAuthMode("register");
                    setError("");
                    setNotice("");
                  }}
                >
                  Register
                </button>
              </div>
            )}

            {authMode === "login" && (
              <form onSubmit={handleAuth}>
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
                  value={form.password}
                  onChange={(e) =>
                    setForm({ ...form, password: e.target.value })
                  }
                />

                <button
                  type="button"
                  className="back-btn"
                  onClick={() => {
                    setAuthMode("forgot");
                    setError("");
                    setNotice("");
                  }}
                >
                  Forgot password?
                </button>

                <button
                  className="primary-btn full-btn"
                  disabled={loading}
                >
                  {loading ? "Please wait..." : "Login"}
                </button>
              </form>
            )}

            {authMode === "register" && (
              <form onSubmit={handleAuth}>
                <label>Full name</label>
                <input
                  required
                  minLength="2"
                  maxLength="100"
                  value={form.name}
                  onChange={(e) =>
                    setForm({ ...form, name: e.target.value })
                  }
                />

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
                  maxLength="64"
                  value={form.password}
                  onChange={(e) => handlePasswordChange(e.target.value)}
                />

                <PasswordRequirements password={form.password} />

                <label>Confirm password</label>
                <input
                  required
                  type="password"
                  value={form.confirm_password}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      confirm_password: e.target.value,
                    })
                  }
                />

                {form.confirm_password && (
                  <p
                    style={{
                      color:
                        form.password === form.confirm_password
                          ? "green"
                          : "red",
                    }}
                  >
                    {form.password === form.confirm_password
                      ? "✓ Passwords match"
                      : "✗ Passwords do not match"}
                  </p>
                )}

                <label>City</label>
                <input
                  required
                  value={form.city}
                  onChange={(e) =>
                    setForm({ ...form, city: e.target.value })
                  }
                />

                <label>Delivery address (optional)</label>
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

                <button
                  className="primary-btn full-btn"
                  disabled={loading}
                >
                  {loading ? "Sending OTP..." : "Create Account"}
                </button>
              </form>
            )}

            {authMode === "verify-registration" && (
              <form onSubmit={handleVerifyRegistration}>
                <p>We sent a 6-digit verification code to:</p>
                <strong>{registrationEmail}</strong>

                <p className="expiry-note">
                  Enter the code within 5 minutes to create your account.
                </p>

                <label>6-digit OTP</label>
                <input
                  required
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength="6"
                  pattern="[0-9]{6}"
                  placeholder="Enter 6-digit OTP"
                  value={registrationOtp}
                  onChange={(e) =>
                    setRegistrationOtp(
                      e.target.value.replace(/\D/g, "").slice(0, 6)
                    )
                  }
                />

                <button
                  className="primary-btn full-btn"
                  disabled={loading || registrationOtp.length !== 6}
                >
                  {loading ? "Verifying..." : "Verify OTP and Create Account"}
                </button>

                <button
                  type="button"
                  className="outline-btn full-btn"
                  onClick={handleResendRegistrationOtp}
                  disabled={loading}
                >
                  Resend OTP
                </button>

                <button
                  type="button"
                  className="back-btn"
                  onClick={() => {
                    setAuthMode("register");
                    setRegistrationOtp("");
                    setError("");
                  }}
                >
                  ← Back to Registration
                </button>
              </form>
            )}

            {authMode === "forgot" && (
              <form onSubmit={handleForgotPassword}>
                <p>
                  Enter your registered email address. We will send you a
                  6-digit OTP to reset your password.
                </p>

                <label>Email address</label>
                <input
                  required
                  type="email"
                  value={form.email}
                  onChange={(e) =>
                    setForm({ ...form, email: e.target.value })
                  }
                />

                <button
                  className="primary-btn full-btn"
                  disabled={loading}
                >
                  {loading ? "Sending OTP..." : "Send OTP"}
                </button>

                <button
                  type="button"
                  className="back-btn"
                  onClick={() => setAuthMode("login")}
                >
                  ← Back to Login
                </button>
              </form>
            )}

            {authMode === "reset" && (
              <form onSubmit={handleResetPassword}>
                <p>Reset password for:</p>
                <strong>{resetEmail}</strong>

                <p className="expiry-note">
                  Your OTP is valid for 5 minutes. If it expires, request a
                  new OTP below.
                </p>

                <label>6-digit OTP</label>
                <input
                  required
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength="6"
                  pattern="[0-9]{6}"
                  placeholder="Enter OTP"
                  value={resetOtp}
                  onChange={(e) =>
                    setResetOtp(
                      e.target.value.replace(/\D/g, "").slice(0, 6)
                    )
                  }
                />

                <label>New password</label>
                <input
                  required
                  type="password"
                  minLength="8"
                  maxLength="64"
                  value={resetPasswordInput}
                  onChange={(e) => setResetPasswordInput(e.target.value)}
                />

                <PasswordRequirements password={resetPasswordInput} />

                <label>Confirm new password</label>
                <input
                  required
                  type="password"
                  value={confirmResetPassword}
                  onChange={(e) =>
                    setConfirmResetPassword(e.target.value)
                  }
                />

                <button
                  className="primary-btn full-btn"
                  disabled={loading || resetOtp.length !== 6}
                >
                  {loading ? "Resetting..." : "Verify OTP and Reset Password"}
                </button>

                <button
                  type="button"
                  className="outline-btn full-btn"
                  onClick={handleResendResetOtp}
                  disabled={loading}
                >
                  Resend OTP
                </button>

                <button
                  type="button"
                  className="back-btn"
                  onClick={() => {
                    setAuthMode("forgot");
                    setResetOtp("");
                    setResetPasswordInput("");
                    setConfirmResetPassword("");
                    setError("");
                    setNotice("");
                  }}
                >
                  ← Change email address
                </button>

                <button
                  type="button"
                  className="back-btn"
                  onClick={() => {
                    setAuthMode("login");
                    setResetOtp("");
                    setResetPasswordInput("");
                    setConfirmResetPassword("");
                    setError("");
                    setNotice("");
                  }}
                >
                  ← Back to Login
                </button>
              </form>
            )}
          </section>
        )}

        {/* PROFILE */}

        {view === "profile" && user && (
          <section className="section narrow">
            <button className="back-btn" onClick={() => setView("home")}>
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
                  readOnly
                  value={profileForm.email}
                />

                <p className="expiry-note">
                  Your registered email is used for password OTP verification.
                </p>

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

              <h3>Change Password</h3>

              {!showChangePassword ? (
                <>
                  <p>
                    Request a verification code to change your account password.
                  </p>

                  <button
                    type="button"
                    className="outline-btn full-btn"
                    onClick={handleRequestPasswordChangeOtp}
                    disabled={loading}
                  >
                    {loading ? "Sending OTP..." : "Send Password Change OTP"}
                  </button>
                </>
              ) : (
                <form onSubmit={handleChangePassword}>
                  <p>
                    Enter the 6-digit OTP sent to your registered email:
                  </p>

                  <strong>{user.email}</strong>

                  <p className="expiry-note">
                    This OTP expires in 5 minutes.
                  </p>

                  <label>6-digit OTP</label>
                  <input
                    required
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength="6"
                    pattern="[0-9]{6}"
                    placeholder="Enter OTP"
                    value={changeOtp}
                    onChange={(e) =>
                      setChangeOtp(
                        e.target.value.replace(/\D/g, "").slice(0, 6)
                      )
                    }
                  />

                  <label>New password</label>
                  <input
                    required
                    type="password"
                    minLength="8"
                    maxLength="64"
                    value={changePasswordInput}
                    onChange={(e) =>
                      setChangePasswordInput(e.target.value)
                    }
                  />

                  <PasswordRequirements password={changePasswordInput} />

                  <label>Confirm new password</label>
                  <input
                    required
                    type="password"
                    value={confirmChangePassword}
                    onChange={(e) =>
                      setConfirmChangePassword(e.target.value)
                    }
                  />

                  <button
                    className="primary-btn full-btn"
                    disabled={loading || changeOtp.length !== 6}
                  >
                    {loading ? "Updating..." : "Verify OTP and Change Password"}
                  </button>

                  <button
                    type="button"
                    className="outline-btn full-btn"
                    onClick={handleResendChangeOtp}
                    disabled={loading}
                  >
                    Resend OTP
                  </button>

                  <button
                    type="button"
                    className="back-btn"
                    onClick={() => {
                      setShowChangePassword(false);
                      setChangeOtp("");
                      setChangePasswordInput("");
                      setConfirmChangePassword("");
                      setError("");
                      setNotice("");
                    }}
                  >
                    Cancel
                  </button>
                </form>
              )}

              <hr />

              <h3>Food Budget</h3>

              <p>
                Current budget: <strong>₹{user.budget ?? 500}</strong>
              </p>

              <form onSubmit={handleUpdateBudget}>
                <label htmlFor="budgetInput">New food budget (₹)</label>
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

        {/* CART */}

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
                    <DishThumbnail dish={item} />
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

        {/* CHECKOUT */}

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
                  <DishThumbnail dish={item} />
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
                  Additional approval is required because this order exceeds
                  ₹2,000.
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

              <button className="back-btn" onClick={() => { setView("home"); setIsCartOpen(true); }}>
                Back to Cart
              </button>
            </div>
          </section>
        )}

        {/* AI CHAT */}

        {view === "chat" && (
          <section className="chat-section">
            <div className="chat-heading">
              <div className="chat-avatar">🤖</div>

              <div>
                <p className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</p>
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

              <button className="primary-btn" disabled={chatLoading}>
                Send ↑
              </button>
            </form>
          </section>
        )}

        {/* ORDER TRACKING */}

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
                disabled={loading}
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

                <p>Delivery address: {trackedOrder.delivery_address}</p>

                <h4>Items</h4>

                {trackedOrder.items?.map((item) => (
                  <div className="cart-item" key={item.dish_id}>
                    <DishThumbnail dish={item} />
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
                    disabled={loading}
                  >
                    Cancel Order
                  </button>
                )}
              </div>
            )}
          </section>
        )}
      </main>

      {isCartOpen && (
        <div className="drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setIsCartOpen(false); }}>
          <aside className="cart-drawer" role="dialog" aria-modal="true" aria-labelledby="cart-drawer-title">
            <div className="drawer-heading">
              <div><p className="eyebrow">YOUR SELECTION</p><h2 id="cart-drawer-title">Shopping cart <span className="drawer-count">{totalQuantity}</span></h2></div>
              <button type="button" className="icon-button" onClick={() => setIsCartOpen(false)} aria-label="Close cart"><X size={21} /></button>
            </div>
            {!user ? (
              <div className="drawer-empty"><ShoppingCart size={34} /><h3>Log in to see your cart</h3><p>Your saved items will be here when you sign in.</p><button className="primary-btn" onClick={() => { setIsCartOpen(false); setView("auth"); }}>Log in</button></div>
            ) : !cart?.items?.length ? (
              <div className="drawer-empty"><ShoppingCart size={34} /><h3>Your cart is empty</h3><p>Explore the live menus and add a dish you love.</p><button className="outline-btn" onClick={() => { setIsCartOpen(false); document.getElementById("restaurant-discovery")?.scrollIntoView({ behavior: "smooth" }); }}>Explore restaurants</button></div>
            ) : (
              <>
                <div className="drawer-items">
                  {cart.items.map((item) => (
                    <div className="drawer-item" key={item.dish_id}>
                      <DishThumbnail dish={item} />
                      <div className="drawer-item-copy"><strong>{item.dish_name}</strong><span>₹{item.unit_price} each</span><div className="drawer-quantity"><button type="button" aria-label={`Decrease ${item.dish_name}`} onClick={() => changeQuantity(item, item.quantity - 1)}><Minus size={15} /></button><span>{item.quantity}</span><button type="button" aria-label={`Increase ${item.dish_name}`} onClick={() => changeQuantity(item, item.quantity + 1)}><Plus size={15} /></button></div></div>
                      <div className="drawer-item-end"><strong>₹{item.item_total}</strong><button type="button" className="remove-cart-item" aria-label={`Remove ${item.dish_name}`} onClick={() => changeQuantity(item, 0)}><Trash2 size={16} /></button></div>
                    </div>
                  ))}
                </div>
                <div className="drawer-summary"><div><span>Subtotal</span><strong>₹{cart.subtotal}</strong></div><p>Delivery and applicable charges are calculated in the order preview.</p><button type="button" className="primary-btn full-btn" onClick={async () => { setIsCartOpen(false); await openCheckout(); }}>Proceed to order <ArrowRight size={17} /></button></div>
              </>
            )}
          </aside>
        </div>
      )}

      {isChatOpen && (
        <section className="floating-chat" role="dialog" aria-label="Chat with Twiggy" aria-modal="false">
          <div className="floating-chat-heading"><div className="rail-avatar"><Sparkles size={19} /></div><div><h2>Twiggy Genie</h2><p>Your AI food assistant</p></div><span className="online-dot" /><button type="button" className="icon-button" onClick={() => setIsChatOpen(false)} aria-label="Close assistant"><X size={20} /></button></div>
          <div className="floating-chat-messages" aria-live="polite">
            {!chatMessages.length ? <div className="assistant-welcome"><span className="assistant-mini-mark"><UtensilsCrossed size={17} /></span><p>Hi! Tell me what you’re craving and I’ll help you explore the live menu.</p></div> : chatMessages.slice(-8).map((message, index) => <div className={`rail-bubble ${message.role}`} key={`${message.role}-${index}`}>{message.text}</div>)}
            {chatLoading && <div className="rail-typing"><i /><i /><i /><span>Twiggy is thinking</span></div>}
          </div>
          <div className="quick-prompts">{["Vegetarian ideas", "Something under ₹300"].map((prompt) => <button type="button" key={prompt} onClick={() => setChatInput(prompt)}>{prompt}</button>)}</div>
          <form className="rail-chat-form" onSubmit={handleChat}><label className="sr-only" htmlFor="floating-chat-input">Ask Twiggy about food</label><input id="floating-chat-input" value={chatInput} onChange={(event) => setChatInput(event.target.value)} placeholder="Ask anything about food…" maxLength={2000} /><button type="submit" disabled={chatLoading || !chatInput.trim()} aria-label="Send message"><ArrowRight size={19} /></button></form>
        </section>
      )}

      <footer>
        <strong>🍽️ Twiggy Genie</strong>
        <p>Smart food ordering powered by AI and MCP.</p>
        <span>© 2026 Twiggy Genie</span>
      </footer>
    </div>
  );
}

export default App;
