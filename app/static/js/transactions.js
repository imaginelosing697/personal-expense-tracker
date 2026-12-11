function syncCategoryOptions(typeSelect, catSelect, preferredCatId = null) {
  const chosenType = typeSelect.value;
  let firstMatch = null;
  Array.from(catSelect.options).forEach((opt) => {
    const match = opt.dataset.type === chosenType;
    opt.hidden = !match;
    opt.disabled = !match;
    if (match && !firstMatch) firstMatch = opt;
  });
  if (preferredCatId) {
    catSelect.value = String(preferredCatId);
  } else if (firstMatch) {
    catSelect.value = firstMatch.value;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const txModal = document.getElementById("txModal");
  const txForm = document.getElementById("txForm");
  const txModalTitle = document.getElementById("txModalTitle");
  const txIdField = document.getElementById("txIdField");
  const txType = document.getElementById("txType");
  const txCategory = document.getElementById("txCategory");

  const closeTx = () => txModal.classList.remove("open");
  document.getElementById("closeTxModal").addEventListener("click", closeTx);
  document.getElementById("cancelTxModal").addEventListener("click", closeTx);

  txType.addEventListener("change", () => syncCategoryOptions(txType, txCategory));

  document.getElementById("addTxBtn").addEventListener("click", () => {
    txModalTitle.textContent = "Add Transaction";
    txForm.reset();
    txIdField.value = "";
    txType.value = "expense";
    syncCategoryOptions(txType, txCategory);
    txModal.classList.add("open");
  });

  document.querySelectorAll(".edit-tx-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = btn.closest("tr");
      const tx = JSON.parse(row.dataset.tx);
      txModalTitle.textContent = "Edit Transaction";
      txIdField.value = tx.id;
      document.getElementById("txTitle").value = tx.title;
      document.getElementById("txAmount").value = tx.amount;
      txType.value = tx.type;
      syncCategoryOptions(txType, txCategory, tx.category_id);
      document.getElementById("txDate").value = tx.transaction_date;
      document.getElementById("txPayment").value = tx.payment_method;
      document.getElementById("txDescription").value = tx.description || "";
      document.getElementById("txNotes").value = tx.notes || "";
      txModal.classList.add("open");
    });
  });

  document.querySelectorAll(".delete-tx-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Are you sure you want to delete this transaction?")) return;
      try {
        await apiFetch(`/api/transactions/${btn.dataset.id}`, { method: "DELETE" });
        window.location.reload();
      } catch (err) {
        showToast(err.message, "danger");
      }
    });
  });

  txForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(txForm).entries());
    const id = txIdField.value;
    const url = id ? `/api/transactions/${id}` : "/api/transactions";
    const method = id ? "PUT" : "POST";

    try {
      await apiFetch(url, { method, body: JSON.stringify(payload) });
      window.location.reload();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  // Custom Category Modal
  const catModal = document.getElementById("catModal");
  const catForm = document.getElementById("catForm");
  const closeCat = () => catModal.classList.remove("open");
  document.getElementById("addCatBtn").addEventListener("click", () => catModal.classList.add("open"));
  document.getElementById("closeCatModal").addEventListener("click", closeCat);
  document.getElementById("cancelCatModal").addEventListener("click", closeCat);

  catForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(catForm).entries());
    try {
      await apiFetch("/api/categories", { method: "POST", body: JSON.stringify(payload) });
      window.location.reload();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });
});
