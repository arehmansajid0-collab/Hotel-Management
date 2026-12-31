/* Admin Login Page Logic (admin_login.html) */

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("adminLoginForm");
    const usernameEl = document.getElementById("username");
    const passwordEl = document.getElementById("password");
    const submitBtn = document.getElementById("loginSubmitBtn");
    const errorBox = document.getElementById("loginError");
    const forgotBtn = document.getElementById("forgotPasswordBtn");

    function showError(msg) {
        errorBox.textContent = msg;
        errorBox.classList.remove("hidden");
    }

    function hideError() {
        errorBox.textContent = "";
        errorBox.classList.add("hidden");
    }

    forgotBtn.addEventListener("click", () => {
        GothamAPI.showToast("Contact the Super Admin to reset your credentials.", "warning");
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideError();

        const username = usernameEl.value.trim();
        const password = passwordEl.value;

        if (!username || !password) {
            showError("Please enter both username and password.");
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = "AUTHENTICATING...";

        try {
            const res = await GothamAPI.request("/api/admin/login", {
                method: "POST",
                body: JSON.stringify({ username, password }),
            });

            GothamAPI.showToast(`Welcome ${res.admin.full_name} (${res.admin.role})!`, "success");
            setTimeout(() => {
                window.location.href = "/admin/dashboard";
            }, 350);
        } catch (err) {
            showError(err.message);
            submitBtn.disabled = false;
            submitBtn.textContent = "LOGIN";
        }
    });
});
