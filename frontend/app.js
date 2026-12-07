const $ = (selector) => document.querySelector(selector);

const chatMessages = $("#chat-messages");
const chatForm = $("#chat-form");
const messageInput = $("#message-input");
const sendButton = $("#send-button");
const eventList = $("#event-list");
const toast = $("#toast");

let allEvents = [];
let toastTimer = null;

function localDateFromIso(value) {
  const [year, month, day] = String(value).split("-").map(Number);
  return new Date(year, month - 1, day);
}

function dateKey(value) {
  return String(value || "");
}

function formatDay(value) {
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric"
  }).format(localDateFromIso(value));
}

function formatTime(value) {
  const parts = String(value || "").split(":");
  if (parts.length !== 2) return value || "Time not set";
  const hour = Number(parts[0]);
  const minute = parts[1];
  const suffix = hour >= 12 ? "PM" : "AM";
  const displayHour = hour % 12 || 12;
  return displayHour + ":" + minute + " " + suffix;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 3200);
}

function setApiStatus(state, label) {
  const status = $("#api-status");
  status.classList.remove("connected", "offline");
  if (state === "connected") status.classList.add("connected");
  if (state === "offline") status.classList.add("offline");
  status.lastElementChild.textContent = label;
}

async function checkApi() {
  try {
    const response = await fetch("/health", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Health check returned " + response.status);
    const data = await response.json();
    if (data.status !== "healthy") throw new Error("API is not healthy");
    setApiStatus("connected", "Backend connected");
    return true;
  } catch (error) {
    setApiStatus("offline", "Backend unavailable");
    return false;
  }
}

function appendMessage(role, text, pending = false) {
  const row = document.createElement("div");
  row.className = "message " + role;
  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = role === "user" ? "You" : "✦";
  const bubble = document.createElement("div");
  bubble.className = "message-bubble" + (pending ? " pending" : "");
  bubble.textContent = text;
  row.append(avatar, bubble);
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return row;
}

function renderEvents(events) {
  eventList.replaceChildren();

  const sorted = [...events].sort((a, b) => {
    const left = dateKey(a.date) + "T" + String(a.start_time || "");
    const right = dateKey(b.date) + "T" + String(b.start_time || "");
    return left.localeCompare(right);
  });

  const active = sorted.filter((event) => String(event.status || "").toLowerCase() !== "cancelled");
  $("#schedule-meta-text").textContent = active.length + " active events in this browser session";

  if (active.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "No upcoming events found in this schedule.";
    eventList.appendChild(empty);
    return;
  }

  active.slice(0, 10).forEach((event) => {
    const item = document.createElement("article");
    item.className = "event-item";

    const date = document.createElement("div");
    date.className = "event-date";
    const dateValue = localDateFromIso(event.date);
    const day = document.createElement("strong");
    day.textContent = String(dateValue.getDate()).padStart(2, "0");
    const month = document.createElement("span");
    month.textContent = new Intl.DateTimeFormat(undefined, { month: "short" }).format(dateValue);
    date.append(day, month);

    const details = document.createElement("div");
    details.className = "event-details";
    const topline = document.createElement("div");
    topline.className = "event-topline";
    const title = document.createElement("div");
    title.className = "event-title";
    title.textContent = event.title || "Untitled event";
    const type = document.createElement("span");
    type.className = "event-type";
    type.textContent = event.event_type || "event";
    topline.append(title, type);

    const time = document.createElement("div");
    time.className = "event-time";
    time.textContent = formatDay(event.date) + " · " + formatTime(event.start_time) + " – " + formatTime(event.end_time);

    const location = document.createElement("div");
    location.className = "event-location";
    location.textContent = "⌖ " + (event.location || "Location not specified");

    details.append(topline, time, location);
    item.append(date, details);
    eventList.appendChild(item);
  });
}

function updateStats(events) {
  const today = new Date();
  const todayIso = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0")
  ].join("-");

  const active = events.filter((event) => String(event.status || "").toLowerCase() !== "cancelled");
  const todayEvents = active.filter((event) => event.date === todayIso);
  const nextEvent = [...active]
    .filter((event) => event.date >= todayIso)
    .sort((a, b) => (a.date + a.start_time).localeCompare(b.date + b.start_time))[0];

  $("#stat-total").textContent = String(active.length);
  $("#stat-today").textContent = String(todayEvents.length);
  $("#stat-next").textContent = nextEvent ? (nextEvent.title || "Untitled event") : "No upcoming events";
  $("#stat-next-time").textContent = nextEvent
    ? formatDay(nextEvent.date) + " · " + formatTime(nextEvent.start_time)
    : "Your schedule is clear";
}

async function loadSchedule(showMessage = false) {
  const refreshButton = $("#refresh-button");
  refreshButton.disabled = true;
  refreshButton.textContent = "…";

  try {
    const response = await fetch("/schedule", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Schedule request returned " + response.status);
    const data = await response.json();
    if (!Array.isArray(data.events)) throw new Error("Schedule response was not valid");
    allEvents = data.events;
    renderEvents(allEvents);
    updateStats(allEvents);
    if (showMessage) showToast("Schedule refreshed.");
  } catch (error) {
    eventList.innerHTML = "";
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "The schedule could not be loaded. Check the backend connection and refresh.";
    eventList.appendChild(empty);
    $("#schedule-meta-text").textContent = "Schedule unavailable";
    if (showMessage) showToast("Could not refresh the schedule.");
  } finally {
    refreshButton.disabled = false;
    refreshButton.textContent = "↻";
  }
}

async function sendMessage(message) {
  const cleanMessage = message.trim();
  if (!cleanMessage) return;

  appendMessage("user", cleanMessage);
  const pending = appendMessage("assistant", "Thinking through your schedule…", true);
  messageInput.value = "";
  sendButton.disabled = true;

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ message: cleanMessage })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = data.detail || data.message || ("Request failed with status " + response.status);
      throw new Error(detail);
    }
    pending.remove();
    appendMessage("assistant", data.response || "The assistant returned an empty response.");
    await loadSchedule(false);
  } catch (error) {
    pending.remove();
    appendMessage("assistant", "I couldn't complete that request. " + (error.message || "Please try again."));
    setApiStatus("offline", "Request failed");
  } finally {
    sendButton.disabled = false;
    messageInput.focus();
  }
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value);
});

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt || ""));
});

$("#refresh-button").addEventListener("click", () => loadSchedule(true));

(async function initialise() {
  await checkApi();
  await loadSchedule(false);
})();