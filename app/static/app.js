const $ = (id) => document.getElementById(id);
const state = {
  profile: null,
  day: null,
  habits: null,
  entertainment: null,
  news: null,
  visible: 12,
};
let dayRequest = 0,
  newsRequest = 0,
  toastTimer;
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const dateOf = (day) => new Date(day + "T12:00:00");
const dateLabel = (day, opts = { day: "numeric", month: "long" }) =>
  dateOf(day).toLocaleDateString("ru-RU", opts);
const isoDate = (date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").hidden = true), 3500);
}
function showError(error) {
  $("global-error").textContent =
    error.message || "Не удалось выполнить действие";
  $("global-error").hidden = false;
}
async function api(path, method = "GET", data) {
  let response;
  try {
    response = await fetch("/api" + path, {
      method,
      headers: data ? { "Content-Type": "application/json" } : {},
      body: data ? JSON.stringify(data) : undefined,
      signal: AbortSignal.timeout(30000),
    });
  } catch (error) {
    throw new Error(
      "Нет ответа от сервера. Проверьте запуск приложения и повторите действие.",
    );
  }
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error("Сервер вернул некорректный ответ. Попробуйте ещё раз.");
  }
  if (!response.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map((e) => e.msg.replace("Value error, ", "")).join("; ")
      : body.detail;
    throw new Error(detail || "Не удалось выполнить действие");
  }
  return body;
}
async function action(button, fn) {
  if (button?.disabled) return;
  if (button) button.disabled = true;
  $("global-error").hidden = true;
  try {
    await fn();
  } catch (error) {
    showError(error);
  } finally {
    if (button) button.disabled = false;
  }
}
function renderProfile() {
  const p = state.profile;
  $("greeting").textContent = p.name
    ? `${p.name}, это ваш день.`
    : "Хороший день начинается здесь.";
  $("profile-label").textContent = p.name || "Мой профиль";
  $("avatar").textContent = p.name ? p.name[0].toUpperCase() : "Я";
  $("today-label").textContent = dateLabel(p.today, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  $("welcome").hidden = Boolean(p.birth_date);
  $("birth-date").max = p.today;
  $("interest-chips").innerHTML =
    p.interests
      .map((key) => `<span class="chip">${esc(p.categories[key])}</span>`)
      .join("") +
    '<button class="chip edit" id="edit-interests">+ Настроить интересы</button>';
  $("edit-interests").onclick = openProfile;
}
function openProfile() {
  if (!state.profile) return;
  const p = state.profile;
  $("profile-name").value = p.name;
  $("birth-date").value = p.birth_date || "";
  $("profile-facts").textContent = p.birth_date
    ? `Возраст: ${p.age} · ${p.zodiac}`
    : "Дата нужна для возраста и развлекательного гороскопа.";
  $("profile-interests").innerHTML = Object.entries(p.categories)
    .map(
      ([key, label]) =>
        `<label><input type="checkbox" name="interests" value="${esc(key)}" ${p.interests.includes(key) ? "checked" : ""}>${esc(label)}</label>`,
    )
    .join("");
  $("profile-error").hidden = true;
  $("profile-dialog").showModal();
}
function renderCalendar() {
  const date = dateOf(state.day),
    year = date.getFullYear(),
    month = date.getMonth();
  $("month-title").textContent = date
    .toLocaleDateString("ru-RU", { month: "long", year: "numeric" })
    .replace(" г.", "");
  const start = (new Date(year, month, 1).getDay() + 6) % 7,
    days = new Date(year, month + 1, 0).getDate();
  let html = "<span></span>".repeat(start);
  for (let n = 1; n <= days; n++) {
    const day = isoDate(new Date(year, month, n)),
      count = state.habits?.history[day] || 0;
    html += `<button data-day="${day}" class="${day === state.day ? "selected " : ""}${day === state.profile.today ? "today " : ""}${count ? "marked" : ""}" aria-pressed="${day === state.day}" ${day === state.profile.today ? 'aria-current="date"' : ""} aria-label="${esc(dateLabel(day))}${count ? `, выполнено привычек: ${count}` : ""}">${n}</button>`;
  }
  $("calendar").innerHTML = html;
}
function renderHabits() {
  const data = state.habits,
    done = data.habits.filter((h) => h.completed).length;
  $("selected-date").textContent = dateLabel(state.day, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  $("habit-count").textContent = `${done} / ${data.total}`;
  $("habit-progress").style.width =
    `${data.total ? (done / data.total) * 100 : 0}%`;
  $("habits-list").innerHTML = data.habits.length
    ? data.habits
        .map(
          (h) =>
            `<div class="habit-row ${h.completed ? "done" : ""}"><label><input type="checkbox" data-habit="${h.id}" ${h.completed ? "checked" : ""}><span>${esc(h.title)}</span></label><button class="habit-delete" data-delete="${h.id}" aria-label="Удалить привычку ${esc(h.title)}">×</button></div>`,
        )
        .join("")
    : '<p class="empty">Начните с одной небольшой привычки.<br>Отметки сохраняются отдельно для каждого дня.</p>';
}
function renderEntertainment() {
  const e = state.entertainment;
  $("affirmation").textContent = e.affirmation;
  $("affirmation-date").textContent = dateLabel(state.day);
  $("zodiac").textContent = e.zodiac
    ? `${e.zodiac} · ${dateLabel(state.day)}`
    : "Укажите дату рождения в профиле";
  $("horoscope-text").textContent =
    e.horoscope || "Для гороскопа нужна дата рождения.";
  $("horoscope-text").hidden = true;
  $("horoscope-open").hidden = false;
  $("card-name").textContent = e.card ? e.card.name : "Ваша карта дня";
  $("card-meaning").textContent = e.card
    ? e.card.meaning
    : "Небольшой повод взглянуть на день иначе.";
  $("tarot-art").firstElementChild.textContent = e.card ? e.card.symbol : "✦";
  $("draw-card").textContent = e.card
    ? "Карта на этот день сохранена"
    : "Вытянуть карту";
  $("draw-card").disabled = Boolean(e.card);
  $("dice-face").textContent = e.dice
    ? ["", "⚀", "⚁", "⚂", "⚃", "⚄", "⚅"][e.dice]
    : "?";
  $("dice-face").setAttribute(
    "aria-label",
    e.dice ? `Выпало ${e.dice}` : "Кубик ещё не брошен",
  );
  $("dice-count").textContent = e.dice
    ? `Выпало ${e.dice} · бросков: ${e.rolls}`
    : "Результата пока нет";
  $("roll-dice").textContent = e.dice ? "Бросить ещё раз" : "Бросить кубик";
}
async function loadDay(day = state.day) {
  const request = ++dayRequest;
  const [habits, entertainment] = await Promise.all([
    api(`/habits?day=${day}`),
    api(`/entertainment?day=${day}`),
  ]);
  if (request !== dayRequest) return;
  state.day = day;
  state.habits = habits;
  state.entertainment = entertainment;
  renderCalendar();
  renderHabits();
  renderEntertainment();
}
function renderNews() {
  const data = state.news;
  if (!data) return;
  const failures = data.sources.filter((s) => s.error),
    success = data.sources
      .filter((s) => s.last_success)
      .map((s) => new Date(s.last_success));
  $("news-status").className =
    "news-status" + (failures.length ? " warning" : "");
  const update = success.length
    ? new Date(Math.max(...success)).toLocaleString("ru-RU", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      })
    : null;
  $("news-status").textContent = failures.length
    ? `Недоступны темы: ${failures.map((s) => state.profile.categories[s.category]).join(", ")}. ${data.articles.length ? "Показываем доступные и сохранённые статьи." : "Попробуйте обновить позже."}${update ? " Последнее успешное обновление: " + update + "." : ""}`
    : `${data.articles.length} статей${update ? " · обновлено " + update : ""} · заголовки на языке источника`;
  $("news-list").innerHTML = data.articles.length
    ? data.articles
        .slice(0, state.visible)
        .map((article) => {
          const labels = article.categories
            .map((k) => state.profile.categories[k])
            .filter(Boolean)
            .join(" · ");
          const published = article.published_at
            ? new Date(article.published_at).toLocaleDateString("ru-RU", {
                day: "numeric",
                month: "short",
              })
            : "Дата не указана";
          const reasons = article.reasons
            .map(
              (r) =>
                `${r.label}: интересы ${r.interest > 0 ? "+" : ""}${r.interest}, реакции ${r.feedback > 0 ? "+" : ""}${r.feedback}`,
            )
            .join("; ");
          return `<article class="news-item"><span class="category-label">${esc(labels)}</span><h3><a href="${esc(article.url)}" target="_blank" rel="noopener noreferrer">${esc(article.title)}</a></h3><div class="article-bottom"><div class="article-meta"><strong>${esc(article.source)}</strong><span>·</span><time>${esc(published)}</time></div><details class="reason"><summary>Почему в ленте · ${article.score > 0 ? "+" : ""}${article.score} баллов</summary><p>${esc(reasons)}. При равных баллах учитываем свежесть.</p></details><div class="feedback-buttons"><button data-article="${article.id}" data-value="1" class="${article.feedback === 1 ? "active" : ""}" aria-pressed="${article.feedback === 1}">＋ Интересно</button><button data-article="${article.id}" data-value="-1" class="${article.feedback === -1 ? "negative" : ""}" aria-pressed="${article.feedback === -1}">− Не интересно</button></div></div></article>`;
        })
        .join("")
    : '<p class="empty">Новостей пока нет.<br>Нажмите «Обновить», чтобы загрузить реальные статьи из RSS.</p>';
  $("more-news").hidden = state.visible >= data.articles.length;
  $("reaction-count").textContent = `реакций: ${data.feedback_count}`;
  $("weight-list").innerHTML = Object.entries(data.weights)
    .map(
      ([key, w]) =>
        `<div class="weight-row"><span>${esc(state.profile.categories[key])}</span><span>Интерес ${w.interest} · реакции ${w.feedback} · <strong>итого ${w.total}</strong></span></div>`,
    )
    .join("");
}
async function loadNews(refresh = false) {
  const request = ++newsRequest;
  if (refresh)
    $("news-status").textContent = "Получаем свежие статьи из шести RSS-лент…";
  try {
    const data = await api(
      "/news" + (refresh ? "/refresh" : ""),
      refresh ? "POST" : "GET",
    );
    if (request !== newsRequest) return;
    state.news = data;
    renderNews();
  } catch (error) {
    if (request !== newsRequest) return;
    renderNews();
    $("news-status").className = "news-status warning";
    $("news-status").textContent = state.news?.articles.length
      ? "Обновление не удалось. На экране остаются ранее загруженные статьи."
      : "Не удалось загрузить новости. Нажмите «Обновить», чтобы попробовать снова.";
    throw error;
  }
}
$("profile-open").onclick = openProfile;
$("welcome-profile").onclick = openProfile;
$("profile-close").onclick = () => $("profile-dialog").close();
$("profile-form").onsubmit = async (event) => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  $("profile-error").hidden = true;
  try {
    state.profile = await api("/profile", "PUT", {
      name: $("profile-name").value.trim(),
      birth_date: $("birth-date").value,
      interests: [
        ...document.querySelectorAll('input[name="interests"]:checked'),
      ].map((e) => e.value),
    });
    renderProfile();
    $("profile-dialog").close();
    await Promise.all([loadDay(), loadNews()]);
    toast("Профиль сохранён. Лента пересчитана.");
  } catch (error) {
    if ($("profile-dialog").open) {
      $("profile-error").textContent = error.message;
      $("profile-error").hidden = false;
    } else showError(error);
  } finally {
    button.disabled = false;
  }
};
$("calendar").onclick = (event) => {
  const button = event.target.closest("[data-day]");
  if (button) action(null, () => loadDay(button.dataset.day));
};
function shiftMonth(delta) {
  if (!state.day) return;
  const d = dateOf(state.day);
  const target = new Date(d.getFullYear(), d.getMonth() + delta, 1);
  if (target.getFullYear() < 1900 || target.getFullYear() > 2100) return;
  action(null, () => loadDay(isoDate(target)));
}
$("prev-month").onclick = () => shiftMonth(-1);
$("next-month").onclick = () => shiftMonth(1);
$("go-today").onclick = () => {
  if (state.profile) action(null, () => loadDay(state.profile.today));
};
$("habit-form").onsubmit = (event) => {
  event.preventDefault();
  action(event.submitter, async () => {
    await api("/habits", "POST", { title: $("habit-title").value.trim() });
    $("habit-title").value = "";
    await loadDay();
    toast("Привычка добавлена");
  });
};
$("habits-list").onchange = (event) => {
  const input = event.target;
  if (!input.dataset.habit) return;
  const day = state.habits.day;
  action(input, async () => {
    try {
      await api(`/habits/${input.dataset.habit}/completion`, "PUT", {
        day,
        completed: input.checked,
      });
      await loadDay();
    } catch (error) {
      input.checked = !input.checked;
      throw error;
    }
  });
};
$("habits-list").onclick = (event) => {
  const button = event.target.closest("[data-delete]");
  if (button && confirm("Удалить привычку и всю историю её отметок?"))
    action(button, async () => {
      await api(`/habits/${button.dataset.delete}`, "DELETE");
      await loadDay();
    });
};
$("refresh-news").onclick = (event) =>
  action(event.currentTarget, () => loadNews(true));
$("more-news").onclick = () => {
  state.visible += 12;
  renderNews();
};
$("news-list").onclick = (event) => {
  const button = event.target.closest("[data-article]");
  if (!button) return;
  action(button, async () => {
    const id = Number(button.dataset.article),
      requested = Number(button.dataset.value),
      current = state.news.articles.find((a) => a.id === id)?.feedback;
    const request = ++newsRequest;
    const data = await api(`/news/${id}/feedback`, "PUT", {
      value: current === requested ? 0 : requested,
    });
    if (request === newsRequest) {
      state.news = data;
      renderNews();
    }
    toast("Реакция сохранена. Порядок новостей обновлён.");
  });
};
$("reset-adaptation").onclick = (event) => {
  if (confirm("Сбросить все реакции? Выбранные интересы сохранятся."))
    action(event.currentTarget, async () => {
      ++newsRequest;
      state.news = await api("/news/adaptation", "DELETE");
      renderNews();
      toast("Реакции сброшены");
    });
};
$("horoscope-open").onclick = () => {
  if (!state.entertainment?.zodiac) {
    openProfile();
    return;
  }
  $("horoscope-text").hidden = false;
  $("horoscope-open").hidden = true;
};
$("draw-card").onclick = (event) =>
  action(event.currentTarget, async () => {
    await api(`/entertainment/card?day=${state.day}`, "POST");
    await loadDay();
  }).then(() => {
    $("draw-card").disabled = Boolean(state.entertainment?.card);
  });
$("roll-dice").onclick = (event) =>
  action(event.currentTarget, async () => {
    await api(`/entertainment/dice?day=${state.day}`, "POST");
    await loadDay();
  });
async function init() {
  try {
    state.profile = await api("/profile");
    state.day = state.profile.today;
    renderProfile();
    await Promise.all([loadDay(), loadNews()]);
    if (!state.news.articles.length)
      await action($("refresh-news"), () => loadNews(true));
  } catch (error) {
    showError(error);
  }
}
init();
