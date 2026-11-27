document.addEventListener("DOMContentLoaded", async () => {
  const chartElement = document.querySelector("#analytics-trend-chart");
  if (!chartElement || !window.Chart) return;

  const response = await fetch(chartElement.dataset.url);
  if (!response.ok) return;
  const data = await response.json();
  const exponent = data.currency === "KRW" ? 0 : 2;
  const formatter = new Intl.NumberFormat(undefined, { style: "currency", currency: data.currency, minimumFractionDigits: exponent });
  const savings = data.income.map((income, index) => income - data.expenses[index]);

  new Chart(chartElement, {
    type: "line",
    data: {
      labels: data.labels,
      datasets: [
        { label: "Income", data: data.income, borderColor: "#16A34A", backgroundColor: "#16A34A", tension: 0.3 },
        { label: "Expenses", data: data.expenses, borderColor: "#635BFF", backgroundColor: "#635BFF", tension: 0.3 },
        { label: "Savings", data: savings, borderColor: "#F59E0B", backgroundColor: "#F59E0B", tension: 0.3 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { tooltip: { callbacks: { label: (context) => `${context.dataset.label}: ${formatter.format(Number(context.raw) / 10 ** exponent)}` } } },
      scales: { y: { ticks: { callback: (value) => formatter.format(Number(value) / 10 ** exponent) } }, x: { grid: { display: false } } },
    },
  });
});
