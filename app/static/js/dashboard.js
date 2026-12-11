let incomeExpenseChart = null;
let categoryPieChart = null;

function fmtMoney(val) {
  const num = Number(val || 0);
  const sign = num < 0 ? "-" : "";
  return `${sign}${window.CURRENCY_SYMBOL}${Math.abs(num).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function renderDashboardCharts(charts) {
  const ctx1 = document.getElementById("incomeExpenseChart");
  if (ctx1) {
    if (incomeExpenseChart) incomeExpenseChart.destroy();
    incomeExpenseChart = new Chart(ctx1, {
      type: "bar",
      data: {
        labels: charts.trend_labels,
        datasets: [
          {
            label: "Income",
            data: charts.trend_income,
            backgroundColor: "#10b981",
            borderRadius: 6,
          },
          {
            label: "Expenses",
            data: charts.trend_expenses,
            backgroundColor: "#ef4444",
            borderRadius: 6,
          },
          {
            label: "Savings",
            data: charts.trend_savings,
            type: "line",
            borderColor: "#4f46e5",
            backgroundColor: "rgba(79, 70, 229, 0.15)",
            tension: 0.3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom" } },
      },
    });
  }

  const ctx2 = document.getElementById("categoryPieChart");
  if (ctx2) {
    if (categoryPieChart) categoryPieChart.destroy();
    const hasData = charts.category_values && charts.category_values.length > 0;
    categoryPieChart = new Chart(ctx2, {
      type: "doughnut",
      data: {
        labels: hasData ? charts.category_labels : ["No Expenses Yet"],
        datasets: [
          {
            data: hasData ? charts.category_values : [1],
            backgroundColor: hasData ? charts.category_colors : ["#cbd5e1"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom" } },
      },
    });
  }
}

function updateDashboardUI(summary) {
  const c = summary.cards;
  document.getElementById("cardBalance").textContent = fmtMoney(c.total_balance);
  document.getElementById("cardIncome").textContent = fmtMoney(c.total_income);
  document.getElementById("cardExpenses").textContent = fmtMoney(c.total_expenses);
  document.getElementById("cardSavings").textContent = fmtMoney(c.total_savings);
  document.getElementById("cardBudget").textContent = fmtMoney(c.monthly_budget);
  document.getElementById("cardRemaining").textContent = fmtMoney(c.remaining_budget);
  document.getElementById("cardUtilText").textContent = `${c.budget_utilization}% utilized`;

  const bar = document.getElementById("budgetProgressBar");
  if (bar) {
    bar.style.width = `${Math.min(c.budget_utilization, 100)}%`;
    bar.className = `progress-fill ${c.budget_status}`;
  }

  const tbody = document.getElementById("recentTxBody");
  if (tbody) {
    if (!summary.recent_transactions.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-muted" style="text-align: center;">No transactions recorded yet.</td></tr>';
    } else {
      tbody.innerHTML = summary.recent_transactions
        .map(
          (tx) => `
        <tr>
          <td style="font-weight: 500;">${tx.title}</td>
          <td><i class="fa-solid ${tx.category_icon}" style="color: ${tx.category_color};"></i> ${tx.category_name}</td>
          <td><span class="badge badge-${tx.type}">${tx.type.charAt(0).toUpperCase() + tx.type.slice(1)}</span></td>
          <td>${tx.transaction_date}</td>
          <td>${tx.payment_method}</td>
          <td class="${tx.type === "income" ? "text-success" : "text-danger"}" style="font-weight: 600;">
            ${tx.type === "income" ? "+" : "-"}${fmtMoney(tx.amount)}
          </td>
        </tr>`
        )
        .join("");
    }
  }

  renderDashboardCharts(summary.charts);
}

function filterCategoryOptions(typeSelect, catSelect) {
  const chosenType = typeSelect.value;
  let firstVisible = null;
  Array.from(catSelect.options).forEach((opt) => {
    const match = opt.dataset.type === chosenType;
    opt.hidden = !match;
    opt.disabled = !match;
    if (match && !firstVisible) firstVisible = opt;
  });
  if (firstVisible) catSelect.value = firstVisible.value;
}

document.addEventListener("DOMContentLoaded", () => {
  if (window.DASHBOARD_INIT) {
    renderDashboardCharts(window.DASHBOARD_INIT.charts);
  }

  const modal = document.getElementById("quickTxModal");
  const openBtn = document.getElementById("openQuickTxModal");
  const closeBtn = document.getElementById("closeQuickTxModal");
  const cancelBtn = document.getElementById("cancelQuickTxBtn");
  const typeSelect = document.getElementById("quickTxType");
  const catSelect = document.getElementById("quickTxCategory");
  const form = document.getElementById("quickTxForm");

  if (typeSelect && catSelect) {
    filterCategoryOptions(typeSelect, catSelect);
    typeSelect.addEventListener("change", () => filterCategoryOptions(typeSelect, catSelect));
  }

  const closeModal = () => modal && modal.classList.remove("open");
  if (openBtn) openBtn.addEventListener("click", () => modal.classList.add("open"));
  if (closeBtn) closeBtn.addEventListener("click", closeModal);
  if (cancelBtn) cancelBtn.addEventListener("click", closeModal);

  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(form).entries());
      try {
        await apiFetch("/api/transactions", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        closeModal();
        form.reset();
        filterCategoryOptions(typeSelect, catSelect);
        const updated = await apiFetch(`/api/dashboard?month=${window.DASH_MONTH}&year=${window.DASH_YEAR}`);
        updateDashboardUI(updated);
        showToast("Transaction added and dashboard updated!");
      } catch (err) {
        showToast(err.message, "danger");
      }
    });
  }
});
