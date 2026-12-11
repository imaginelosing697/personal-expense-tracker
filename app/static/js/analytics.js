document.addEventListener("DOMContentLoaded", () => {
  const data = window.ANALYTICS_DATA;
  if (!data) return;
  const c = data.charts;

  // 1. Pie chart: Category-wise expenditure
  const pieEl = document.getElementById("expensePieChart");
  if (pieEl) {
    const hasExp = c.expense_cat_values.length > 0;
    new Chart(pieEl, {
      type: "pie",
      data: {
        labels: hasExp ? c.expense_cat_labels : ["No Data"],
        datasets: [{
          data: hasExp ? c.expense_cat_values : [1],
          backgroundColor: hasExp ? c.expense_cat_colors : ["#cbd5e1"],
        }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }

  // 2. Bar chart: Monthly income vs expenses
  const barEl = document.getElementById("monthlyBarChart");
  if (barEl) {
    new Chart(barEl, {
      type: "bar",
      data: {
        labels: c.monthly_labels,
        datasets: [
          { label: "Income", data: c.monthly_income, backgroundColor: "#10b981", borderRadius: 6 },
          { label: "Expenses", data: c.monthly_expenses, backgroundColor: "#ef4444", borderRadius: 6 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }

  // 3. Line chart: Daily spending trend
  const lineEl = document.getElementById("spendingLineChart");
  if (lineEl) {
    new Chart(lineEl, {
      type: "line",
      data: {
        labels: c.daily_labels,
        datasets: [{
          label: "Daily Spending",
          data: c.daily_values,
          borderColor: "#4f46e5",
          backgroundColor: "rgba(79, 70, 229, 0.12)",
          fill: true,
          tension: 0.3,
        }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }

  // 4. Doughnut chart: Budget utilisation (or Income sources if no budget)
  const doughEl = document.getElementById("budgetDoughnutChart");
  if (doughEl) {
    const ov = c.budget_overall;
    if (ov) {
      const rem = Math.max(ov.remaining, 0);
      new Chart(doughEl, {
        type: "doughnut",
        data: {
          labels: ["Spent", "Remaining Budget"],
          datasets: [{
            data: [ov.spent, rem],
            backgroundColor: [ov.status === "exceeded" ? "#ef4444" : "#f59e0b", "#10b981"],
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      });
    } else {
      const hasInc = c.income_cat_values.length > 0;
      new Chart(doughEl, {
        type: "doughnut",
        data: {
          labels: hasInc ? c.income_cat_labels : ["No Budget / Income Data"],
          datasets: [{
            data: hasInc ? c.income_cat_values : [1],
            backgroundColor: hasInc ? c.income_cat_colors : ["#cbd5e1"],
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      });
    }
  }
});
