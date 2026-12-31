/* Shared API client, sanitization, and UI helpers for Gotham Hotel */

const GothamAPI = (() => {
    async function request(url, options = {}) {
        const config = {
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {}),
            },
            ...options,
        };

        const response = await fetch(url, config);
        let payload = {};
        try {
            payload = await response.json();
        } catch (_) {
            payload = { ok: false, error: `Unexpected server response (${response.status}).` };
        }

        if (response.status === 401 && window.location.pathname.startsWith("/admin/dashboard")) {
            window.location.href = "/admin/login";
            throw new Error("Session expired. Redirecting to login.");
        }

        if (!response.ok || payload.ok === false) {
            throw new Error(payload.error || `Request failed (${response.status}).`);
        }

        return payload;
    }

    function escapeHtml(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function formatMoney(amount, currency = "PKR") {
        const num = Number(amount || 0);
        return `${currency} ${num.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        })}`;
    }

    function showToast(message, type = "success") {
        const container = document.getElementById("toastContainer");
        if (!container) return;

        const toast = document.createElement("div");
        toast.className = `toast ${type}`;
        toast.textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 4200);
    }

    function statusBadge(status) {
        const normalized = String(status || "").toLowerCase();
        let cls = "badge-info";
        if (normalized === "available" || normalized === "active" || normalized === "checked-in") {
            cls = "badge-success";
        } else if (normalized === "maintenance" || normalized === "confirmed") {
            cls = "badge-warning";
        } else if (normalized === "occupied" || normalized === "inactive" || normalized === "cancelled") {
            cls = "badge-danger";
        }
        return `<span class="badge ${cls}">${escapeHtml(status)}</span>`;
    }

    function formatLocalISO(d) {
        const yyyy = d.getFullYear();
        const mm = String(d.getMonth() + 1).padStart(2, "0");
        const dd = String(d.getDate()).padStart(2, "0");
        return `${yyyy}-${mm}-${dd}`;
    }

    function todayISO(offsetDays = 0) {
        const d = new Date();
        d.setDate(d.getDate() + offsetDays);
        return formatLocalISO(d);
    }

    function addDaysISO(isoDate, days) {
        const parts = String(isoDate).split("-").map(Number);
        const d = new Date(parts[0], parts[1] - 1, parts[2]);
        d.setDate(d.getDate() + days);
        return formatLocalISO(d);
    }

    return {
        request,
        escapeHtml,
        formatMoney,
        showToast,
        statusBadge,
        formatLocalISO,
        todayISO,
        addDaysISO,
    };
})();
