document.addEventListener("DOMContentLoaded", async () => {
  const dashboard = document.querySelector(".dashboard");
  if (!dashboard || !window.Chart) return;

  document.querySelector(".currency-picker select")?.addEventListener("change", (event) => event.target.form.submit());

  const currency = dashboard.dataset.currency;
  const exponent = Number(dashboard.dataset.exponent);
  const formatter = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    minimumFractionDigits: exponent,
    maximumFractionDigits: exponent,
  });
  const displayMoney = (minor) => formatter.format(Number(minor) / 10 ** exponent);
  const response = await Promise.all([
    fetch(`/api/dashboard/monthly-overview?currency=${encodeURIComponent(currency)}`),
    fetch(`/api/dashboard/expense-distribution?currency=${encodeURIComponent(currency)}`),
  ]);
  if (response.some((item) => !item.ok)) return;
  const [overview, distribution] = await Promise.all(response.map((item) => item.json()));

  new Chart(document.querySelector("#monthly-overview-chart"), {
    type: "bar",
    data: {
      labels: overview.labels,
      datasets: [
        { label: "Income", data: overview.income, backgroundColor: "#16A34A", borderRadius: 6 },
        { label: "Expenses", data: overview.expenses, backgroundColor: "#635BFF", borderRadius: 6 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { tooltip: { callbacks: { label: (context) => `${context.dataset.label}: ${displayMoney(context.raw)}` } } },
      scales: { y: { ticks: { callback: (value) => displayMoney(value) }, beginAtZero: true }, x: { grid: { display: false } } },
    },
  });

  const emptyMessage = document.querySelector("#distribution-empty");
  if (!distribution.items.length) {
    emptyMessage.hidden = false;
    return;
  }
  new Chart(document.querySelector("#expense-distribution-chart"), {
    type: "doughnut",
    data: {
      labels: distribution.items.map((item) => item.name),
      datasets: [{ data: distribution.items.map((item) => item.amount), backgroundColor: distribution.items.map((item) => item.color), borderWidth: 0 }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { tooltip: { callbacks: { label: (context) => `${context.label}: ${displayMoney(context.raw)}` } }, legend: { position: "bottom" } }, cutout: "68%" },
  });
});
