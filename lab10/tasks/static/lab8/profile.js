const result = document.getElementById("result");
document.getElementById("profile").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/profile/", { credentials: "same-origin", cache: "no-store" });
    const body = await response.json();
    result.textContent = `HTTP ${response.status}\n${JSON.stringify(body, null, 2)}`;
  } catch {
    result.textContent = "Не удалось получить ответ API.";
  }
});
