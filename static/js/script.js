// Client-side form validation and instant result sorting
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("studentForm");
    const errorBanner = document.getElementById("formErrorBanner");

    if (form) {
        form.addEventListener("submit", function (event) {
            const name = form.elements["name"].value.trim();
            const marks = Number(form.elements["marks"].value);
            const income = Number(form.elements["income"].value);
            const category = form.elements["category"].value.trim();
            const state = form.elements["state"].value.trim();

            const errors = [];

            if (!name) {
                errors.push("Please enter the student's name.");
            }
            if (Number.isNaN(marks) || form.elements["marks"].value === "" || marks < 0 || marks > 100) {
                errors.push("Academic marks must be between 0 and 100.");
            }
            if (Number.isNaN(income) || form.elements["income"].value === "" || income < 0) {
                errors.push("Annual family income cannot be negative.");
            }
            if (!category) {
                errors.push("Please select a category.");
            }
            if (!state) {
                errors.push("Please enter your state.");
            }

            if (errors.length > 0) {
                event.preventDefault();
                if (errorBanner) {
                    errorBanner.textContent = errors.join(" ");
                    errorBanner.classList.remove("d-none");
                } else {
                    alert(errors.join("\n"));
                }
            } else if (errorBanner) {
                errorBanner.classList.add("d-none");
            }
        });
    }

    const sortSelect = document.getElementById("sortSelect");
    const grid = document.getElementById("scholarshipGrid");

    if (sortSelect && grid) {
        sortSelect.addEventListener("change", function () {
            const items = Array.from(grid.querySelectorAll(".scholarship-item"));
            const mode = sortSelect.value;

            items.sort(function (a, b) {
                const amountA = Number(a.dataset.amount);
                const amountB = Number(b.dataset.amount);
                const deadlineA = a.dataset.deadline;
                const deadlineB = b.dataset.deadline;

                if (mode === "low") {
                    return amountA - amountB;
                }
                if (mode === "deadline") {
                    return deadlineA.localeCompare(deadlineB);
                }
                return amountB - amountA;
            });

            items.forEach(function (item) {
                grid.appendChild(item);
            });
        });
    }
});
