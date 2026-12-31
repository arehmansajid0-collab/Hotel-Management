/* Online Customer Registration & Room Booking (booking.html)
   Mirrors all field rules and workflow from add_customer.py */

document.addEventListener("DOMContentLoaded", () => {
    const ID_RULES = {
        CNIC: {
            placeholder: "e.g. 31202-1234567-1",
            maxLength: 15,
            submitRegex: /^(\d{5}-\d{7}-\d|\d{13})$/,
            error: "CNIC must be 13 digits (e.g. 31202-1234567-1).",
        },
        Passport: {
            placeholder: "e.g. AB1234567",
            maxLength: 12,
            submitRegex: /^[A-Za-z0-9]{6,12}$/,
            error: "Passport number must be 6 to 12 letters or digits.",
        },
        "Driver License": {
            placeholder: "e.g. DL-987654",
            maxLength: 20,
            submitRegex: /^[A-Za-z0-9\-]{5,20}$/,
            error: "Driver License must be 5 to 20 letters, digits, or hyphens.",
        },
    };

    const EMAIL_REGEX = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/;
    const NAME_REGEX = /^[A-Za-z\s.'-]{2,60}$/;
    const PHONE_REGEX = /^\+?[\d\s\-()]{10,20}$/;
    const ADDRESS_REGEX = /^[A-Za-z0-9\s,./#\-'()]{5,150}$/;

    const form = document.getElementById("bookingForm");
    const fullNameEl = document.getElementById("fullName");
    const phoneEl = document.getElementById("phone");
    const emailEl = document.getElementById("email");
    const addressEl = document.getElementById("address");
    const idTypeEl = document.getElementById("idType");
    const idNumberEl = document.getElementById("idNumber");
    const bookingIdPreviewEl = document.getElementById("bookingIdPreview");
    const roomSelectEl = document.getElementById("roomSelect");
    const refreshRoomsBtn = document.getElementById("refreshRoomsBtn");
    const checkInEl = document.getElementById("checkInDate");
    const checkOutEl = document.getElementById("checkOutDate");
    const numGuestsEl = document.getElementById("numGuests");
    const remarksEl = document.getElementById("remarks");
    const estimateBreakdownEl = document.getElementById("estimateBreakdown");
    const estimateTotalEl = document.getElementById("estimateTotal");
    const clearBtn = document.getElementById("clearBookingBtn");
    const submitBtn = document.getElementById("submitBookingBtn");

    const confirmModal = document.getElementById("confirmModal");
    const confirmModalBody = document.getElementById("confirmModalBody");
    const closeConfirmModalBtn = document.getElementById("closeConfirmModal");
    const okConfirmModalBtn = document.getElementById("okConfirmModal");

    const customerVideo = document.getElementById("customerVideo");
    const customerVideoFallback = document.getElementById("customerVideoFallback");
    if (customerVideo) {
        const showFallback = () => {
            customerVideo.classList.add("hidden");
            customerVideoFallback.classList.add("visible");
        };
        customerVideo.addEventListener("error", showFallback);
        const srcEl = customerVideo.querySelector("source");
        if (srcEl) srcEl.addEventListener("error", showFallback);
    }

    let availableRooms = [];
    let taxRate = 10.0;
    let currency = "PKR";

    function setFieldError(id, message) {
        const el = document.getElementById(id);
        if (el) el.textContent = message || "";
    }

    function clearAllErrors() {
        [
            "errFullName",
            "errPhone",
            "errEmail",
            "errAddress",
            "errIdType",
            "errIdNumber",
            "errRoom",
            "errCheckIn",
            "errCheckOut",
            "errGuests",
            "errRemarks",
        ].forEach((id) => setFieldError(id, ""));
    }

    function updateIdConstraints() {
        const rule = ID_RULES[idTypeEl.value] || ID_RULES.CNIC;
        idNumberEl.placeholder = rule.placeholder;
        idNumberEl.maxLength = rule.maxLength;
        idNumberEl.value = "";
        setFieldError("errIdNumber", "");
    }

    function initDates() {
        const today = GothamAPI.todayISO(0);
        const tomorrow = GothamAPI.todayISO(1);
        checkInEl.min = today;
        checkInEl.value = today;
        checkOutEl.min = tomorrow;
        checkOutEl.value = tomorrow;
    }

    function updateEstimate() {
        const selectedNo = roomSelectEl.value;
        const room = availableRooms.find((r) => r.room_number === selectedNo);

        if (!room || !checkInEl.value || !checkOutEl.value) {
            estimateBreakdownEl.textContent = "Select a room and dates to see estimated stay total.";
            estimateTotalEl.textContent = `${currency} 0.00`;
            return;
        }

        const start = new Date(`${checkInEl.value}T00:00:00`);
        const end = new Date(`${checkOutEl.value}T00:00:00`);
        const diffDays = Math.round((end - start) / (1000 * 60 * 60 * 24));

        if (diffDays <= 0) {
            estimateBreakdownEl.textContent = "Check-Out Date must be after Check-In Date.";
            estimateTotalEl.textContent = `${currency} 0.00`;
            return;
        }

        const roomCharge = diffDays * Number(room.price_per_night || 0);
        const taxes = (roomCharge * taxRate) / 100;
        const total = roomCharge + taxes;

        estimateBreakdownEl.textContent = `${diffDays} night(s) × ${GothamAPI.formatMoney(
            room.price_per_night,
            currency
        )} + ${taxRate}% tax (${GothamAPI.formatMoney(taxes, currency)})`;
        estimateTotalEl.textContent = GothamAPI.formatMoney(total, currency);
    }

    async function loadHotelSettings() {
        try {
            const info = await GothamAPI.request("/api/hotel-info");
            if (info.settings) {
                taxRate = Number(info.settings.tax_rate ?? 10.0);
                currency = info.settings.currency || "PKR";
            }
        } catch (_) {
            // Keep default tax/currency if unavailable
        }
    }

    async function loadNextBookingId() {
        try {
            const data = await GothamAPI.request("/api/bookings/next-id");
            bookingIdPreviewEl.value = data.next_booking_id || "Auto-generated";
        } catch (_) {
            bookingIdPreviewEl.value = "Auto-generated";
        }
    }

    async function loadAvailableRooms(preferredRoom = null) {
        const previouslySelected = preferredRoom || roomSelectEl.value;
        roomSelectEl.innerHTML = `<option value="">Loading available rooms...</option>`;
        try {
            const data = await GothamAPI.request("/api/rooms/available");
            availableRooms = data.rooms || [];

            if (!availableRooms.length) {
                roomSelectEl.innerHTML = `<option value="">No Available Rooms</option>`;
                updateEstimate();
                return;
            }

            const options = [`<option value="">Select Available Room</option>`].concat(
                availableRooms.map((r) => {
                    const label = `${r.room_number} - ${r.room_type} (${GothamAPI.formatMoney(
                        r.price_per_night,
                        currency
                    )}/night)`;
                    return `<option value="${GothamAPI.escapeHtml(r.room_number)}">${GothamAPI.escapeHtml(label)}</option>`;
                })
            );
            roomSelectEl.innerHTML = options.join("");

            if (previouslySelected && availableRooms.some((r) => r.room_number === previouslySelected)) {
                roomSelectEl.value = previouslySelected;
            }
            updateEstimate();
        } catch (err) {
            roomSelectEl.innerHTML = `<option value="">Unable to load rooms</option>`;
            GothamAPI.showToast(err.message, "error");
        }
    }

    function validateForm() {
        clearAllErrors();
        let valid = true;

        const name = fullNameEl.value.trim();
        const phone = phoneEl.value.trim();
        const email = emailEl.value.trim();
        const address = addressEl.value.trim();
        const idType = idTypeEl.value;
        const idNumber = idNumberEl.value.trim();
        const roomNo = roomSelectEl.value;
        const ci = checkInEl.value;
        const co = checkOutEl.value;
        const guests = Number(numGuestsEl.value);

        const letterCount = (name.match(/[A-Za-z]/g) || []).length;
        if (!name || letterCount < 2 || !NAME_REGEX.test(name)) {
            setFieldError("errFullName", "Full Name must contain at least 2 letters.");
            valid = false;
        }

        const phoneDigits = phone.replace(/\D/g, "");
        if (!phone || !PHONE_REGEX.test(phone) || phoneDigits.length < 10 || phoneDigits.length > 15) {
            setFieldError("errPhone", "Phone Number must contain 10 to 15 digits.");
            valid = false;
        }

        if (!email || !EMAIL_REGEX.test(email)) {
            setFieldError("errEmail", "Please enter a valid email address (e.g. guest@example.com).");
            valid = false;
        }

        if (!address || !ADDRESS_REGEX.test(address)) {
            setFieldError("errAddress", "Address must be at least 5 valid characters.");
            valid = false;
        }

        const idRule = ID_RULES[idType];
        if (!idNumber || !idRule || !idRule.submitRegex.test(idNumber)) {
            setFieldError("errIdNumber", idRule ? idRule.error : "Invalid ID Number.");
            valid = false;
        }

        if (!roomNo) {
            setFieldError("errRoom", "Please select an available room to reserve.");
            valid = false;
        }

        if (!ci) {
            setFieldError("errCheckIn", "Check-In Date is required.");
            valid = false;
        }

        if (!co || (ci && co <= ci)) {
            setFieldError("errCheckOut", "Check-Out Date must be after Check-In Date.");
            valid = false;
        }

        if (!Number.isInteger(guests) || guests < 1 || guests > 10) {
            setFieldError("errGuests", "Guests must be between 1 and 10.");
            valid = false;
        }

        return valid;
    }

    function clearForm() {
        form.reset();
        clearAllErrors();
        updateIdConstraints();
        initDates();
        numGuestsEl.value = 1;
        updateEstimate();
    }

    function openConfirmModal(data) {
        confirmModalBody.innerHTML = `
            <div class="alert-box alert-success">
                <strong>Success!</strong> Your customer profile has been registered and your room is now reserved.
            </div>
            <div class="lookup-grid">
                <div>
                    <div class="lookup-item-label">Booking ID</div>
                    <div class="lookup-item-val">${GothamAPI.escapeHtml(data.booking_id)}</div>
                </div>
                <div>
                    <div class="lookup-item-label">Customer ID</div>
                    <div class="lookup-item-val">${GothamAPI.escapeHtml(data.customer_id)}</div>
                </div>
                <div>
                    <div class="lookup-item-label">Room Reserved</div>
                    <div class="lookup-item-val">${GothamAPI.escapeHtml(data.room_number)}</div>
                </div>
                <div>
                    <div class="lookup-item-label">Status</div>
                    <div class="lookup-item-val">${GothamAPI.statusBadge("Confirmed")}</div>
                </div>
            </div>
            <p class="text-muted-sm">
                Save your Booking ID <strong>${GothamAPI.escapeHtml(data.booking_id)}</strong> to check your reservation status or present it at check-in.
            </p>
        `;
        confirmModal.classList.add("open");
    }

    function closeConfirmModal() {
        confirmModal.classList.remove("open");
    }

    idTypeEl.addEventListener("change", updateIdConstraints);
    roomSelectEl.addEventListener("change", updateEstimate);
    checkInEl.addEventListener("change", () => {
        if (checkInEl.value) {
            const minOut = GothamAPI.addDaysISO(checkInEl.value, 1);
            checkOutEl.min = minOut;
            if (!checkOutEl.value || checkOutEl.value <= checkInEl.value) {
                checkOutEl.value = minOut;
            }
        }
        updateEstimate();
    });
    checkOutEl.addEventListener("change", updateEstimate);

    refreshRoomsBtn.addEventListener("click", async () => {
        await Promise.all([loadAvailableRooms(), loadNextBookingId()]);
        GothamAPI.showToast("Available rooms refreshed.", "success");
    });

    clearBtn.addEventListener("click", clearForm);
    closeConfirmModalBtn.addEventListener("click", closeConfirmModal);
    okConfirmModalBtn.addEventListener("click", closeConfirmModal);

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!validateForm()) {
            GothamAPI.showToast("Please fix the highlighted fields.", "warning");
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = "Reserving...";

        try {
            const payload = {
                full_name: fullNameEl.value.trim(),
                phone: phoneEl.value.trim(),
                email: emailEl.value.trim(),
                address: addressEl.value.trim(),
                id_type: idTypeEl.value,
                id_number: idNumberEl.value.trim(),
                room_number: roomSelectEl.value,
                check_in_date: checkInEl.value,
                check_out_date: checkOutEl.value,
                num_guests: Number(numGuestsEl.value || 1),
                remarks: remarksEl.value.trim(),
            };

            const res = await GothamAPI.request("/api/bookings/online", {
                method: "POST",
                body: JSON.stringify(payload),
            });

            bookingIdPreviewEl.value = res.booking_id;
            openConfirmModal(res);
            clearForm();
            await Promise.all([loadAvailableRooms(), loadNextBookingId()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
            await Promise.all([loadAvailableRooms(), loadNextBookingId()]);
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = "Save & Reserve Room";
        }
    });

    // Initial boot
    (async () => {
        initDates();
        updateIdConstraints();
        await loadHotelSettings();
        const urlRoom = new URLSearchParams(window.location.search).get("room");
        await Promise.all([loadAvailableRooms(urlRoom), loadNextBookingId()]);
    })();
});
