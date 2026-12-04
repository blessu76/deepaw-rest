"use strict";
const language = document.getElementById("language");
if (language) {
  language.addEventListener("change", () => {
    try { localStorage.setItem("ipe-language", language.value.split("/")[1] || "en"); } catch (_) {}
    window.location.href = language.value;
  });
}
// Shared ipe rule: explicit URL choice, saved choice, browser language, then English.
if (window.location.pathname === "/") {
  const supported = ["en", "ko", "ja", "zh-Hant", "es", "pt-BR", "fr", "de", "id", "th", "vi", "tr"];
  const params = new URLSearchParams(window.location.search);
  const requested = params.get("lang");
  const normalize = value => supported.find(code => code.toLowerCase() === value.toLowerCase()) ||
    (value.toLowerCase().startsWith("zh-") && /hant|tw|hk|mo/i.test(value) ? "zh-Hant" : null) ||
    (value.toLowerCase().startsWith("pt") ? "pt-BR" : null);
  let selected = normalize(requested || "");
  if (selected) {
    try { localStorage.setItem("ipe-language", selected); } catch (_) {}
  } else {
    try { selected = normalize(localStorage.getItem("ipe-language") || ""); } catch (_) {}
    if (!selected && Array.isArray(navigator.languages)) {
      selected = navigator.languages.map(normalize).find(Boolean) || null;
    }
    if (!selected) selected = normalize(navigator.language || "");
  }
  if (selected && selected !== "en") window.location.replace("/" + selected + "/");
}
