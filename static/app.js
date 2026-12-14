const analyzeForm = document.getElementById("analyze-form");
const mediaFileInput = document.getElementById("media-file");
const mediaCaptionInput = document.getElementById("media-caption");
const analyzeBtn = document.getElementById("analyze-btn");
const analyzeProgressWrap = document.getElementById("analyze-progress-wrap");
const analyzeError = document.getElementById("analyze-error");

const previewBox = document.getElementById("preview-box");
const imagePreview = document.getElementById("image-preview");
const audioPreview = document.getElementById("audio-preview");

const crawlForm = document.getElementById("crawl-form");
const contextQueryInput = document.getElementById("context-query");
const crawlBtn = document.getElementById("crawl-btn");
const crawlProgressWrap = document.getElementById("crawl-progress-wrap");
const crawlError = document.getElementById("crawl-error");
const answerCard = document.getElementById("answer-card");
const answerText = document.getElementById("answer-text");
const newsSection = document.getElementById("news-section");
const newsQueryMeta = document.getElementById("news-query-meta");
const newsList = document.getElementById("news-list");

const resultSection = document.getElementById("result-section");
const resultKindBadge = document.getElementById("result-kind-badge");
const scoresContainer = document.getElementById("scores-container");
const screenshotNote = document.getElementById("screenshot-note");
const contextSummaryText = document.getElementById("context-summary-text");
const metadataText = document.getElementById("metadata-text");
const sha256Code = document.getElementById("sha256-code");
const tabayyunNotice = document.getElementById("tabayyun-notice");
const liveStatus = document.getElementById("live-status");

let lastMedia = null;
let previewObjectUrl = null;
let lastCopyMessage = "";
const copyTimers = new WeakMap();

function announce(message) {
  liveStatus.textContent = "";
  requestAnimationFrame(() => {
    liveStatus.textContent = message;
  });
}

mediaFileInput.addEventListener("change", () => {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl);
    previewObjectUrl = null;
  }
  const file = mediaFileInput.files?.[0];
  if (!file) {
    previewBox.hidden = true;
    imagePreview.hidden = true;
    audioPreview.hidden = true;
    return;
  }

  previewObjectUrl = URL.createObjectURL(file);
  previewBox.hidden = false;
  if (file.type.startsWith("image/")) {
    imagePreview.src = previewObjectUrl;
    imagePreview.hidden = false;
    audioPreview.hidden = true;
  } else {
    audioPreview.src = previewObjectUrl;
    audioPreview.hidden = false;
    imagePreview.hidden = true;
  }
});

function renderScores(scores) {
  scoresContainer.replaceChildren();
  for (const item of scores || []) {
    const pct = Math.round((item.score || 0) * 1000) / 10;
    const row = document.createElement("div");
    row.className = "score-row";

    const head = document.createElement("div");
    head.className = "score-head";
    const labelSpan = document.createElement("span");
    labelSpan.textContent = item.label;
    const valSpan = document.createElement("span");
    valSpan.textContent = `${pct.toFixed(1)}%`;
    head.append(labelSpan, valSpan);

    const track = document.createElement("div");
    track.className = "score-bar-track";
    const fill = document.createElement("div");
    const isFake = /fake|spoof|synthetic|ai/i.test(item.label || "");
    fill.className = isFake ? "score-bar-fill is-fake" : "score-bar-fill";
    fill.style.width = `${Math.min(100, Math.max(0, pct))}%`;
    track.append(fill);

    row.append(head, track);
    scoresContainer.append(row);
  }
}

function renderAnalysisResult(data) {
  resultSection.hidden = false;
  resultKindBadge.textContent =
    data.kind === "image" ? `Gambar (${data.filename})` : `Audio (${data.filename})`;

  renderScores(data.scores);

  if (data.is_likely_screenshot && data.screenshot_note) {
    screenshotNote.textContent = data.screenshot_note;
    screenshotNote.hidden = false;
  } else {
    screenshotNote.hidden = true;
  }

  contextSummaryText.textContent = data.context_summary || "-";
  metadataText.textContent = data.metadata || "-";
  sha256Code.textContent = data.sha256 || "-";
  tabayyunNotice.textContent = data.notice || "";
}

function renderNews(data) {
  answerText.textContent = data.answer || "";
  answerCard.hidden = !data.answer;

  newsSection.hidden = false;
  newsQueryMeta.textContent = `Kata kunci pencarian: "${data.search_terms}"`;
  newsList.replaceChildren();

  if (!data.articles || data.articles.length === 0) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent =
      "Belum ditemukan berita yang cocok secara otomatis. Coba ubah kata kunci konteks yang lebih spesifik.";
    newsList.append(empty);
    return;
  }

  for (const art of data.articles) {
    const card = document.createElement("article");
    card.className = "card news-card";

    const title = document.createElement("h4");
    title.className = "news-card-title";
    const link = document.createElement("a");
    link.href = art.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = art.title;
    title.append(link);

    const meta = document.createElement("p");
    meta.className = "news-card-meta";
    meta.textContent = art.published
      ? `${art.source} • ${art.published.slice(0, 16)}`
      : art.source;

    card.append(title, meta);
    newsList.append(card);
  }
}

async function runCrawl(queryText) {
  crawlError.hidden = true;
  crawlProgressWrap.hidden = false;
  crawlBtn.disabled = true;

  try {
    const res = await fetch("/api/crawl", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: queryText,
        ocr_text: lastMedia?.ocr_text || "",
        last_media: lastMedia,
      }),
    });

    const body = await res.json();
    if (!res.ok) {
      throw new Error(body.detail || "Gagal melakukan crawling berita.");
    }

    renderNews(body);
    announce(`Ditemukan ${body.articles.length} berita terkait.`);
  } catch (err) {
    crawlError.textContent = err.message;
    crawlError.hidden = false;
  } finally {
    crawlProgressWrap.hidden = true;
    crawlBtn.disabled = false;
  }
}

analyzeForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  analyzeError.hidden = true;

  const file = mediaFileInput.files?.[0];
  if (!file) {
    analyzeError.textContent = "Pilih file gambar atau audio terlebih dahulu.";
    analyzeError.hidden = false;
    mediaFileInput.focus();
    return;
  }

  analyzeBtn.disabled = true;
  analyzeProgressWrap.hidden = false;
  announce("Mengidentifikasi media dan konteksnya...");

  try {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("caption", mediaCaptionInput.value.trim());

    const res = await fetch("/api/analyze", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Gagal menganalisis media.");
    }

    lastMedia = {
      kind: data.kind,
      top_indication: data.top_indication,
      ocr_text: data.ocr_text || "",
    };

    renderAnalysisResult(data);
    announce("Identifikasi awal selesai.");

    if (data.search_query) {
      contextQueryInput.value = data.search_query;
      await runCrawl(data.search_query);
    } else {
      answerText.textContent =
        "Media tidak memiliki caption maupun teks terbaca. Ketikkan pertanyaan atau konteks di atas untuk mencari berita terkait.";
      answerCard.hidden = false;
      newsSection.hidden = true;
      contextQueryInput.focus();
    }
  } catch (err) {
    analyzeError.textContent = err.message;
    analyzeError.hidden = false;
  } finally {
    analyzeProgressWrap.hidden = true;
    analyzeBtn.disabled = false;
  }
});

crawlForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = contextQueryInput.value.trim();
  if (!query) {
    crawlError.textContent = "Masukkan pertanyaan atau konteks terlebih dahulu.";
    crawlError.hidden = false;
    contextQueryInput.focus();
    return;
  }
  await runCrawl(query);
});

function reportCopy(button, ok) {
  const tip = button.nextElementSibling;
  clearTimeout(copyTimers.get(button));
  button.removeAttribute("data-copied");
  button.removeAttribute("data-failed");
  let msg = ok ? "Tersalin" : "Gagal menyalin";
  if (msg === lastCopyMessage) msg += "\u00A0";
  lastCopyMessage = msg;
  tip.textContent = "";
  void button.offsetWidth;
  button.setAttribute(ok ? "data-copied" : "data-failed", "");
  requestAnimationFrame(() => {
    tip.textContent = msg;
  });
  copyTimers.set(
    button,
    setTimeout(() => {
      button.removeAttribute("data-copied");
      button.removeAttribute("data-failed");
      tip.textContent = "";
    }, 2000)
  );
}

async function copyTarget(button, target) {
  const text = target.innerText.trim();
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    reportCopy(button, true);
  } catch {
    reportCopy(button, false);
  }
}

document.addEventListener(
  "command",
  (event) => {
    if (event.command === "--copy") {
      copyTarget(event.source, event.target);
    }
  },
  true
);

if (!("CommandEvent" in window)) {
  document.addEventListener("click", (event) => {
    if (event.defaultPrevented) return;
    const button = event.target.closest('button[command="--copy"]');
    if (!button) return;
    const target = document.getElementById(button.getAttribute("commandfor"));
    if (target) copyTarget(button, target);
  });
}
