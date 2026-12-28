// Mostra o nasconde il grafico
document.getElementById("toggleChartBtn").addEventListener("click", () => {
  const chart = document.getElementById("eventChart");
  chart.style.display = chart.style.display === "none" ? "block" : "none";
});

// Carica lo screenshot (decifrato dal server) quando si apre la finestra
document.getElementById("imageModal").addEventListener("show.bs.modal", (event) => {
  const nome = event.relatedTarget.getAttribute("data-image");
  document.getElementById("modalImage").src = `/image/${encodeURIComponent(nome)}`;
});
