/**
 * user-journey.js - Alur pengguna realistis: Login -> Cari Produk -> Checkout.
 * Menyediakan: SharedArray user, custom metrics, dan fungsi userJourney().
 */
import http from "k6/http";
import { check, group, sleep } from "k6";
import { SharedArray } from "k6/data";
import { Counter, Trend } from "k6/metrics";

export const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";

// SharedArray: data dimuat sekali dan dipakai bersama semua VU (hemat memori).
// Path relatif terhadap file ini (sejajar dengan folder scenarios/, jadi aman).
const users = new SharedArray("users", function () {
  return JSON.parse(open("../data/users.json"));
});

// --- Custom Metrics ---
export const checkoutDuration = new Trend("checkout_duration", true); // true = nilai dalam ms
export const businessErrors = new Counter("business_errors");

const JSON_HEADERS = { "Content-Type": "application/json" };
const REQUEST_TIMEOUT = "10s";

const CATEGORIES = [
  "electronics",
  "fashion",
  "home",
  "beauty",
  "sports",
  "books",
  "toys",
  "grocery",
  "automotive",
  "health",
];
const KEYWORDS = [
  "smart",
  "premium",
  "eco",
  "pro",
  "classic",
  "ultra",
  "compact",
  "deluxe",
];
const SORTS = ["price_asc", "price_desc", "newest"];

function pick(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function randInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

// ---------------------------------------------------------------------------
// Step 1: Login
// ---------------------------------------------------------------------------
function login(user) {
  let token = null;
  group("01_login", function () {
    const res = http.post(
      `${BASE_URL}/login`,
      JSON.stringify({ username: user.username, password: user.password }),
      {
        headers: JSON_HEADERS,
        tags: { endpoint: "login", name: "POST /login" },
        timeout: REQUEST_TIMEOUT,
      },
    );

    const ok = check(res, {
      "login: status is 200": (r) => r.status === 200,
      "login: has access_token": (r) => {
        try {
          return !!r.json("access_token");
        } catch (e) {
          return false;
        }
      },
    });

    if (ok) {
      token = res.json("access_token");
    } else {
      businessErrors.add(1, { step: "login" });
    }
  });
  return token;
}

// ---------------------------------------------------------------------------
// Step 2: Cari produk (filter kategori + keyword + sort + pagination)
// ---------------------------------------------------------------------------
function searchProducts() {
  let items = [];
  group("02_search_products", function () {
    const url =
      `${BASE_URL}/products?category=${pick(CATEGORIES)}&q=${pick(KEYWORDS)}` +
      `&sort=${pick(SORTS)}&page=${randInt(1, 5)}&page_size=20`;

    const res = http.get(url, {
      tags: { endpoint: "products", name: "GET /products" }, // `name` mencegah ledakan cardinality per-URL
      timeout: REQUEST_TIMEOUT,
    });

    const ok = check(res, {
      "products: status is 200": (r) => r.status === 200,
      "products: items not empty": (r) => {
        try {
          return r.json("items").length > 0;
        } catch (e) {
          return false;
        }
      },
      "products: total is number": (r) => {
        try {
          return typeof r.json("total") === "number";
        } catch (e) {
          return false;
        }
      },
    });

    if (ok) {
      items = res.json("items");
    } else {
      businessErrors.add(1, { step: "products" });
    }
  });
  return items;
}

// ---------------------------------------------------------------------------
// Step 3: Checkout 1-3 produk dari hasil pencarian
// ---------------------------------------------------------------------------
function buildCart(items) {
  if (!items || items.length === 0) {
    return [{ product_id: randInt(1, 20000), quantity: 1 }]; // fallback
  }
  const n = randInt(1, Math.min(3, items.length));
  const start = randInt(0, items.length - n);
  return items.slice(start, start + n).map((p) => ({
    product_id: p.id,
    quantity: randInt(1, 2),
  }));
}

function checkout(token, items) {
  group("03_checkout", function () {
    const res = http.post(
      `${BASE_URL}/checkout`,
      JSON.stringify({ items: buildCart(items) }),
      {
        headers: Object.assign({}, JSON_HEADERS, {
          Authorization: `Bearer ${token}`,
        }),
        tags: { endpoint: "checkout", name: "POST /checkout" },
        timeout: REQUEST_TIMEOUT,
      },
    );

    checkoutDuration.add(res.timings.duration);

    const ok = check(res, {
      "checkout: status is 201": (r) => r.status === 201,
      "checkout: has order_id": (r) => {
        try {
          return !!r.json("order_id");
        } catch (e) {
          return false;
        }
      },
      "checkout: status is PAID": (r) => {
        try {
          return r.json("status") === "PAID";
        } catch (e) {
          return false;
        }
      },
    });

    if (!ok) {
      businessErrors.add(1, { step: "checkout" });
    }
  });
}

// ---------------------------------------------------------------------------
// Entry point yang dipanggil oleh setiap skenario
// ---------------------------------------------------------------------------
export function userJourney(opts) {
  const thinkMin = (opts && opts.thinkMin) || 1;
  const thinkMax = (opts && opts.thinkMax) || 3;
  const think = () => sleep(thinkMin + Math.random() * (thinkMax - thinkMin));

  businessErrors.add(0); // pastikan metric selalu muncul di report walau tanpa error

  const user = users[(__VU - 1) % users.length]; // tiap VU = satu identitas user tetap

  const token = login(user);
  if (!token) {
    think(); // jeda agar VU tidak menembak ulang tanpa henti
    return;
  }
  think();

  const items = searchProducts();
  think();

  checkout(token, items);
  think();
}
