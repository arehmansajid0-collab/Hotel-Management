/* Main Hotel Website Logic (index.html) */

document.addEventListener("DOMContentLoaded", () => {
    const ROOM_DESCRIPTIONS = {
        Single: "Cozy tailored retreat for solo business or leisure travelers with high-speed Wi-Fi and workspace.",
        Double: "Spacious dual-comfort room featuring plush bedding, ambient lighting, and city skyline views.",
        Deluxe: "Elevated luxury with designer furnishings, lounge seating, rainfall shower, and complimentary breakfast.",
        Suite: "Our flagship sanctuary with separate living parlor, panoramic views, and priority concierge care.",
    };

    let currentCurrency = "PKR";

    async function loadHotelOverview() {
        const roomsGrid = document.getElementById("roomsGrid");
        try {
            const data = await GothamAPI.request("/api/hotel-info");
            const settings = data.settings || {};
            const summary = data.room_summary || [];
            const availableRooms = data.available_rooms || [];

            currentCurrency = settings.currency || "PKR";
            const hotelName = (settings.hotel_name || "Gotham Hotel").toUpperCase();

            document.getElementById("navHotelName").textContent = hotelName;
            document.getElementById("heroHotelName").textContent = hotelName;
            document.getElementById("footerHotelName").textContent = hotelName;
            document.getElementById("footerEmail").textContent = settings.contact_email || "info@gothamhotel.com";
            document.getElementById("statCheckIn").textContent = settings.default_check_in_time || "14:00";
            document.getElementById("statCheckOut").textContent = settings.default_check_out_time || "12:00";
            document.getElementById("statAvailableCount").textContent = String(availableRooms.length);

            if (!summary.length) {
                roomsGrid.innerHTML = `<div class="card">No rooms are currently listed in the database.</div>`;
                return;
            }

            // Pick a first available room number per type for quick pre-selection
            const firstAvailableByType = {};
            for (const room of availableRooms) {
                if (!firstAvailableByType[room.room_type]) {
                    firstAvailableByType[room.room_type] = room.room_number;
                }
            }

            roomsGrid.innerHTML = summary
                .map((row) => {
                    const type = row.room_type;
                    const avail = Number(row.available_rooms || 0);
                    const total = Number(row.total_rooms || 0);
                    const sampleRoom = firstAvailableByType[type];
                    const bookingHref = sampleRoom
                        ? `/booking?room=${encodeURIComponent(sampleRoom)}`
                        : "/booking";
                    const badge =
                        avail > 0
                            ? `<span class="badge badge-success">${avail} of ${total} Available</span>`
                            : `<span class="badge badge-danger">Currently Full</span>`;

                    return `
                        <article class="room-card">
                            <div class="room-card-banner">
                                <div>${badge}</div>
                                <h3 class="room-card-title">${GothamAPI.escapeHtml(type)} Room</h3>
                            </div>
                            <div class="room-card-body">
                                <div class="room-card-price">
                                    ${GothamAPI.formatMoney(row.avg_price_per_night, currentCurrency)}
                                    <span>/ night</span>
                                </div>
                                <p class="room-card-desc">${GothamAPI.escapeHtml(
                                    ROOM_DESCRIPTIONS[type] || "Elegantly furnished Gotham Hotel accommodation."
                                )}</p>
                                <a href="${bookingHref}" class="btn ${avail > 0 ? "btn-primary" : "btn-secondary"} btn-sm">
                                    ${avail > 0 ? "Reserve Now" : "Check Availability"}
                                </a>
                            </div>
                        </article>
                    `;
                })
                .join("");
        } catch (err) {
            roomsGrid.innerHTML = `<div class="card">Unable to load live room inventory: ${GothamAPI.escapeHtml(err.message)}</div>`;
        }
    }

    const lookupForm = document.getElementById("lookupForm");
    const lookupInput = document.getElementById("lookupBookingId");
    const lookupResult = document.getElementById("lookupResult");

    lookupForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const bid = lookupInput.value.trim().toUpperCase();
        if (!bid) {
            GothamAPI.showToast("Please enter a Booking ID.", "warning");
            return;
        }

        lookupResult.classList.add("visible");
        lookupResult.innerHTML = "Searching reservation...";

        try {
            const data = await GothamAPI.request(`/api/bookings/lookup/${encodeURIComponent(bid)}`);
            const b = data.booking;
            const estTotal = Number(b.total_nights || 1) * Number(b.price_per_night || 0);

            lookupResult.innerHTML = `
                <div class="lookup-head">
                    <strong>Booking ${GothamAPI.escapeHtml(b.booking_id)}</strong>
                    ${GothamAPI.statusBadge(b.booking_status)}
                </div>
                <div class="lookup-grid">
                    <div>
                        <div class="lookup-item-label">Guest Name</div>
                        <div class="lookup-item-val">${GothamAPI.escapeHtml(b.customer_name)}</div>
                    </div>
                    <div>
                        <div class="lookup-item-label">Room</div>
                        <div class="lookup-item-val">${GothamAPI.escapeHtml(b.room_number)} (${GothamAPI.escapeHtml(b.room_type)})</div>
                    </div>
                    <div>
                        <div class="lookup-item-label">Check-In</div>
                        <div class="lookup-item-val">${GothamAPI.escapeHtml(b.check_in_date)}</div>
                    </div>
                    <div>
                        <div class="lookup-item-label">Check-Out</div>
                        <div class="lookup-item-val">${GothamAPI.escapeHtml(b.check_out_date)}</div>
                    </div>
                    <div>
                        <div class="lookup-item-label">Nights</div>
                        <div class="lookup-item-val">${GothamAPI.escapeHtml(b.total_nights)}</div>
                    </div>
                    <div>
                        <div class="lookup-item-label">Estimated Room Cost</div>
                        <div class="lookup-item-val">${GothamAPI.formatMoney(estTotal, currentCurrency)}</div>
                    </div>
                </div>
            `;
        } catch (err) {
            lookupResult.innerHTML = `<span class="text-error">${GothamAPI.escapeHtml(err.message)}</span>`;
        }
    });

    loadHotelOverview();
});
