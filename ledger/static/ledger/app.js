const periodForm = document.querySelector("[data-month-filter]");
if (periodForm) {
    periodForm.querySelector("button").hidden = true;
    periodForm.querySelector("select").addEventListener("change", () => {
        periodForm.requestSubmit();
    });
}

const transactionForm = document.querySelector("[data-transaction-form]");
if (transactionForm) {
    const category = transactionForm.elements.category;
    const groups = category.querySelectorAll("optgroup");

    function matchCategories() {
        const kind = transactionForm.elements.kind.value;
        for (const group of groups) {
            const available = group.label.toLowerCase() === kind;
            if (!available && group.contains(category.selectedOptions[0])) {
                category.value = "";
            }
            group.disabled = !available;
            group.hidden = !available;
        }
    }

    transactionForm.addEventListener("change", (event) => {
        if (event.target.name === "kind") {
            matchCategories();
        }
    });
    matchCategories();
}

const historySection = document.querySelector("#transactions");
if (historySection) {
    const overviewLink = document.querySelector("[data-overview-link]");
    const historyLink = document.querySelector("[data-history-link]");

    function setActiveNavigation() {
        if (window.location.hash === "#transactions") {
            overviewLink.removeAttribute("aria-current");
            historyLink.setAttribute("aria-current", "location");
        } else {
            historyLink.removeAttribute("aria-current");
            overviewLink.setAttribute("aria-current", "page");
        }
    }

    setActiveNavigation();
    window.addEventListener("hashchange", setActiveNavigation);
}
