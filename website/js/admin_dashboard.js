/* Admin Dashboard Full CRUD Logic (admin_dashboard.html)
   Supports viewing, searching, adding, editing, and deleting Rooms, Customers, and Employees,
   plus front-desk booking actions (Check-In / Check-Out / Cancel). */

document.addEventListener("DOMContentLoaded", () => {
    const state = {
        rooms: [],
        customers: [],
        employees: [],
        bookings: [],
        pendingDelete: null,
    };

    // ---------------- Modal Helpers ----------------

    function openModal(id) {
        const el = document.getElementById(id);
        if (el) el.classList.add("open");
    }

    function closeModal(id) {
        const el = document.getElementById(id);
        if (el) el.classList.remove("open");
    }

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
        backdrop.addEventListener("click", (e) => {
            if (e.target === backdrop) backdrop.classList.remove("open");
        });
    });

    // ---------------- Tab Switching ----------------

    document.querySelectorAll(".tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const tab = btn.dataset.tab;
            document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
            document.querySelectorAll(".tab-panel").forEach((panel) => {
                panel.classList.toggle("active", panel.id === `panel-${tab}`);
            });
        });
    });

    // ---------------- Auth & KPI Overview ----------------

    async function loadAdminProfile() {
        const data = await GothamAPI.request("/api/admin/me");
        const admin = data.admin;
        document.getElementById("adminIdentity").textContent = `${admin.full_name} (${admin.role})`;
    }

    async function loadOverview() {
        try {
            const data = await GothamAPI.request("/api/admin/overview");
            const s = data.stats;
            document.getElementById("kpiTotalRooms").textContent = s.total_rooms;
            document.getElementById("kpiRoomBreakdown").textContent =
                `Available: ${s.available_rooms} | Occupied: ${s.occupied_rooms} | Maint: ${s.maintenance_rooms}`;
            document.getElementById("kpiTotalCustomers").textContent = s.total_customers;
            document.getElementById("kpiTotalEmployees").textContent = s.total_employees;
            document.getElementById("kpiActiveEmployees").textContent = `Active: ${s.active_employees}`;
            document.getElementById("kpiActiveBookings").textContent = s.active_bookings;
            document.getElementById("kpiTotalBookings").textContent = `Total bookings: ${s.total_bookings}`;
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    }

    document.getElementById("logoutBtn").addEventListener("click", async () => {
        try {
            await GothamAPI.request("/api/admin/logout", { method: "POST" });
        } finally {
            window.location.href = "/admin/login";
        }
    });

    // ================= ROOMS CRUD =================

    const roomsTableBody = document.getElementById("roomsTableBody");
    const roomSearchEl = document.getElementById("roomSearch");
    const roomStatusFilterEl = document.getElementById("roomStatusFilter");

    async function loadRooms() {
        const q = roomSearchEl.value.trim();
        const url = q ? `/api/admin/rooms?q=${encodeURIComponent(q)}` : "/api/admin/rooms";
        try {
            const data = await GothamAPI.request(url);
            state.rooms = data.rooms || [];
            renderRooms();
        } catch (err) {
            roomsTableBody.innerHTML = `<tr><td colspan="5" class="empty-cell">${GothamAPI.escapeHtml(err.message)}</td></tr>`;
        }
    }

    function renderRooms() {
        const filter = roomStatusFilterEl.value;
        const rows = filter === "ALL" ? state.rooms : state.rooms.filter((r) => r.status === filter);

        if (!rows.length) {
            roomsTableBody.innerHTML = `<tr><td colspan="5" class="empty-cell">No rooms found.</td></tr>`;
            return;
        }

        roomsTableBody.innerHTML = rows
            .map(
                (r) => `
            <tr>
                <td><strong>${GothamAPI.escapeHtml(r.room_number)}</strong></td>
                <td>${GothamAPI.escapeHtml(r.room_type)}</td>
                <td>${GothamAPI.formatMoney(r.price_per_night)}</td>
                <td>${GothamAPI.statusBadge(r.status)}</td>
                <td>
                    <div class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" data-action="edit-room" data-id="${GothamAPI.escapeHtml(r.room_number)}">Edit</button>
                        <button type="button" class="btn btn-danger btn-sm" data-action="delete-room" data-id="${GothamAPI.escapeHtml(r.room_number)}">Delete</button>
                    </div>
                </td>
            </tr>
        `
            )
            .join("");
    }

    document.getElementById("openAddRoomBtn").addEventListener("click", () => {
        document.getElementById("roomFormMode").value = "add";
        document.getElementById("roomModalTitle").textContent = "Add New Room";
        const numInput = document.getElementById("modalRoomNumber");
        numInput.value = "";
        numInput.readOnly = false;
        document.getElementById("modalRoomType").value = "Single";
        document.getElementById("modalRoomPrice").value = "";
        document.getElementById("modalRoomStatus").value = "Available";
        openModal("roomModal");
    });

    function openEditRoom(roomNumber) {
        const room = state.rooms.find((r) => r.room_number === roomNumber);
        if (!room) return;
        document.getElementById("roomFormMode").value = "edit";
        document.getElementById("roomModalTitle").textContent = `Edit Room ${room.room_number}`;
        const numInput = document.getElementById("modalRoomNumber");
        numInput.value = room.room_number;
        numInput.readOnly = true;
        document.getElementById("modalRoomType").value = room.room_type;
        document.getElementById("modalRoomPrice").value = Number(room.price_per_night).toFixed(2);
        document.getElementById("modalRoomStatus").value = room.status;
        openModal("roomModal");
    }

    document.getElementById("roomForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const mode = document.getElementById("roomFormMode").value;
        const roomNumber = document.getElementById("modalRoomNumber").value.trim().toUpperCase();
        const payload = {
            room_number: roomNumber,
            room_type: document.getElementById("modalRoomType").value,
            price_per_night: document.getElementById("modalRoomPrice").value,
            status: document.getElementById("modalRoomStatus").value,
        };

        try {
            const url = mode === "add" ? "/api/admin/rooms" : `/api/admin/rooms/${encodeURIComponent(roomNumber)}`;
            const method = mode === "add" ? "POST" : "PUT";
            const res = await GothamAPI.request(url, { method, body: JSON.stringify(payload) });
            GothamAPI.showToast(res.message || "Room saved.", "success");
            closeModal("roomModal");
            await Promise.all([loadRooms(), loadOverview()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    });

    async function promptDeleteRoom(roomNumber) {
        try {
            const data = await GothamAPI.request(`/api/admin/rooms/${encodeURIComponent(roomNumber)}/delete-info`);
            const info = data.info;
            const confirmBtn = document.getElementById("confirmDeleteBtn");
            document.getElementById("deleteModalTitle").textContent = `Delete Room ${info.room_number}`;

            if (info.status === "Occupied" || info.active_bookings > 0) {
                document.getElementById("deleteModalMessage").innerHTML = `
                    <div class="alert-box alert-danger">
                        Room <strong>${GothamAPI.escapeHtml(info.room_number)}</strong> cannot be deleted right now because it is
                        <strong>${GothamAPI.escapeHtml(info.status)}</strong> or has <strong>${info.active_bookings}</strong> active booking(s).
                        Check out or cancel active bookings first.
                    </div>
                `;
                confirmBtn.disabled = true;
                state.pendingDelete = null;
            } else {
                const extraNote =
                    info.total_bookings > 0
                        ? `<div class="alert-box alert-warning">This room has ${info.total_bookings} past booking record(s) that will also be cleared.</div>`
                        : "";
                document.getElementById("deleteModalMessage").innerHTML = `
                    ${extraNote}
                    <p>Are you sure you want to permanently delete Room <strong>${GothamAPI.escapeHtml(info.room_number)}</strong>?</p>
                `;
                confirmBtn.disabled = false;
                state.pendingDelete = { type: "room", id: info.room_number };
            }
            openModal("deleteModal");
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    }

    roomsTableBody.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-action]");
        if (!btn) return;
        const { action, id } = btn.dataset;
        if (action === "edit-room") openEditRoom(id);
        if (action === "delete-room") promptDeleteRoom(id);
    });

    roomSearchEl.addEventListener("input", loadRooms);
    roomStatusFilterEl.addEventListener("change", renderRooms);
    document.getElementById("refreshRoomsAdminBtn").addEventListener("click", loadRooms);

    // ================= CUSTOMERS CRUD =================

    const customersTableBody = document.getElementById("customersTableBody");
    const customerSearchEl = document.getElementById("customerSearch");

    async function loadCustomers() {
        const q = customerSearchEl.value.trim();
        const url = q ? `/api/admin/customers?q=${encodeURIComponent(q)}` : "/api/admin/customers";
        try {
            const data = await GothamAPI.request(url);
            state.customers = data.customers || [];
            renderCustomers();
        } catch (err) {
            customersTableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">${GothamAPI.escapeHtml(err.message)}</td></tr>`;
        }
    }

    function renderCustomers() {
        if (!state.customers.length) {
            customersTableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">No customers found.</td></tr>`;
            return;
        }

        customersTableBody.innerHTML = state.customers
            .map(
                (c) => `
            <tr>
                <td><strong>${GothamAPI.escapeHtml(c.customer_id)}</strong></td>
                <td>${GothamAPI.escapeHtml(c.full_name)}</td>
                <td>${GothamAPI.escapeHtml(c.phone)}</td>
                <td>${GothamAPI.escapeHtml(c.email)}</td>
                <td>${GothamAPI.escapeHtml(c.address)}</td>
                <td>${GothamAPI.escapeHtml(c.id_type)}: ${GothamAPI.escapeHtml(c.id_number)}</td>
                <td>
                    <div class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" data-action="edit-customer" data-id="${GothamAPI.escapeHtml(c.customer_id)}">Edit</button>
                        <button type="button" class="btn btn-danger btn-sm" data-action="delete-customer" data-id="${GothamAPI.escapeHtml(c.customer_id)}">Delete</button>
                    </div>
                </td>
            </tr>
        `
            )
            .join("");
    }

    const modalCustomerIdTypeEl = document.getElementById("modalCustomerIdType");
    const modalCustomerIdNumEl = document.getElementById("modalCustomerIdNumber");
    const ID_PLACEHOLDERS = {
        CNIC: { placeholder: "e.g. 31202-1234567-1", maxLength: 15 },
        Passport: { placeholder: "e.g. AB1234567", maxLength: 12 },
        "Driver License": { placeholder: "e.g. DL-987654", maxLength: 20 },
    };
    function syncCustomerIdHint() {
        const cfg = ID_PLACEHOLDERS[modalCustomerIdTypeEl.value] || ID_PLACEHOLDERS.CNIC;
        modalCustomerIdNumEl.placeholder = cfg.placeholder;
        modalCustomerIdNumEl.maxLength = cfg.maxLength;
    }
    modalCustomerIdTypeEl.addEventListener("change", syncCustomerIdHint);
    syncCustomerIdHint();

    document.getElementById("openAddCustomerBtn").addEventListener("click", () => {
        document.getElementById("customerFormMode").value = "add";
        document.getElementById("modalCustomerId").value = "";
        document.getElementById("customerModalTitle").textContent = "Add New Customer";
        document.getElementById("customerForm").reset();
        openModal("customerModal");
    });

    function openEditCustomer(customerId) {
        const c = state.customers.find((item) => item.customer_id === customerId);
        if (!c) return;
        document.getElementById("customerFormMode").value = "edit";
        document.getElementById("modalCustomerId").value = c.customer_id;
        document.getElementById("customerModalTitle").textContent = `Edit Customer ${c.customer_id}`;
        document.getElementById("modalCustomerName").value = c.full_name;
        document.getElementById("modalCustomerPhone").value = c.phone;
        document.getElementById("modalCustomerEmail").value = c.email;
        document.getElementById("modalCustomerAddress").value = c.address;
        document.getElementById("modalCustomerIdType").value = c.id_type;
        document.getElementById("modalCustomerIdNumber").value = c.id_number;
        openModal("customerModal");
    }

    document.getElementById("customerForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const mode = document.getElementById("customerFormMode").value;
        const cid = document.getElementById("modalCustomerId").value;
        const payload = {
            full_name: document.getElementById("modalCustomerName").value.trim(),
            phone: document.getElementById("modalCustomerPhone").value.trim(),
            email: document.getElementById("modalCustomerEmail").value.trim(),
            address: document.getElementById("modalCustomerAddress").value.trim(),
            id_type: document.getElementById("modalCustomerIdType").value,
            id_number: document.getElementById("modalCustomerIdNumber").value.trim(),
        };

        try {
            const url = mode === "add" ? "/api/admin/customers" : `/api/admin/customers/${encodeURIComponent(cid)}`;
            const method = mode === "add" ? "POST" : "PUT";
            const res = await GothamAPI.request(url, { method, body: JSON.stringify(payload) });
            GothamAPI.showToast(res.message || "Customer saved.", "success");
            closeModal("customerModal");
            await Promise.all([loadCustomers(), loadOverview()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    });

    function promptDeleteCustomer(customerId) {
        const c = state.customers.find((item) => item.customer_id === customerId);
        const label = c ? `${c.full_name} (${c.customer_id})` : customerId;
        document.getElementById("deleteModalTitle").textContent = "Delete Customer";
        document.getElementById("deleteModalMessage").innerHTML = `
            <p>Are you sure you want to delete customer <strong>${GothamAPI.escapeHtml(label)}</strong>?</p>
            <p class="text-muted-sm">
                Note: Customers with existing booking history are protected from deletion by the database.
            </p>
        `;
        document.getElementById("confirmDeleteBtn").disabled = false;
        state.pendingDelete = { type: "customer", id: customerId };
        openModal("deleteModal");
    }

    customersTableBody.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-action]");
        if (!btn) return;
        const { action, id } = btn.dataset;
        if (action === "edit-customer") openEditCustomer(id);
        if (action === "delete-customer") promptDeleteCustomer(id);
    });

    customerSearchEl.addEventListener("input", loadCustomers);
    document.getElementById("refreshCustomersAdminBtn").addEventListener("click", loadCustomers);

    // ================= EMPLOYEES CRUD =================

    const employeesTableBody = document.getElementById("employeesTableBody");
    const employeeSearchEl = document.getElementById("employeeSearch");
    const employeeStatusFilterEl = document.getElementById("employeeStatusFilter");

    async function loadEmployees() {
        const q = employeeSearchEl.value.trim();
        const url = q ? `/api/admin/employees?q=${encodeURIComponent(q)}` : "/api/admin/employees";
        try {
            const data = await GothamAPI.request(url);
            state.employees = data.employees || [];
            renderEmployees();
        } catch (err) {
            employeesTableBody.innerHTML = `<tr><td colspan="8" class="empty-cell">${GothamAPI.escapeHtml(err.message)}</td></tr>`;
        }
    }

    function renderEmployees() {
        const filter = employeeStatusFilterEl.value;
        const rows = filter === "ALL" ? state.employees : state.employees.filter((e) => e.status === filter);

        if (!rows.length) {
            employeesTableBody.innerHTML = `<tr><td colspan="8" class="empty-cell">No employees found.</td></tr>`;
            return;
        }

        employeesTableBody.innerHTML = rows
            .map(
                (emp) => `
            <tr>
                <td><strong>${GothamAPI.escapeHtml(emp.employee_id)}</strong></td>
                <td>${GothamAPI.escapeHtml(emp.full_name)}</td>
                <td>${GothamAPI.escapeHtml(emp.position)}</td>
                <td>${GothamAPI.escapeHtml(emp.join_date)}</td>
                <td>${GothamAPI.escapeHtml(emp.phone)}</td>
                <td>${GothamAPI.escapeHtml(emp.email)}</td>
                <td>${GothamAPI.statusBadge(emp.status)}</td>
                <td>
                    <div class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" data-action="edit-employee" data-id="${GothamAPI.escapeHtml(emp.employee_id)}">Edit</button>
                        <button type="button" class="btn btn-danger btn-sm" data-action="delete-employee" data-id="${GothamAPI.escapeHtml(emp.employee_id)}">Delete</button>
                    </div>
                </td>
            </tr>
        `
            )
            .join("");
    }

    document.getElementById("openAddEmployeeBtn").addEventListener("click", () => {
        document.getElementById("employeeFormMode").value = "add";
        document.getElementById("modalEmployeeId").value = "";
        document.getElementById("employeeModalTitle").textContent = "Add New Employee";
        document.getElementById("employeeForm").reset();
        document.getElementById("modalEmployeeJoinDate").value = GothamAPI.todayISO(0);
        document.getElementById("modalEmployeeStatus").value = "Active";
        openModal("employeeModal");
    });

    function openEditEmployee(employeeId) {
        const emp = state.employees.find((item) => item.employee_id === employeeId);
        if (!emp) return;
        document.getElementById("employeeFormMode").value = "edit";
        document.getElementById("modalEmployeeId").value = emp.employee_id;
        document.getElementById("employeeModalTitle").textContent = `Edit Employee ${emp.employee_id}`;
        document.getElementById("modalEmployeeName").value = emp.full_name;
        document.getElementById("modalEmployeePosition").value = emp.position;
        document.getElementById("modalEmployeeJoinDate").value = emp.join_date;
        document.getElementById("modalEmployeePhone").value = emp.phone;
        document.getElementById("modalEmployeeEmail").value = emp.email;
        document.getElementById("modalEmployeeStatus").value = emp.status;
        openModal("employeeModal");
    }

    document.getElementById("employeeForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const mode = document.getElementById("employeeFormMode").value;
        const eid = document.getElementById("modalEmployeeId").value;
        const payload = {
            full_name: document.getElementById("modalEmployeeName").value.trim(),
            position: document.getElementById("modalEmployeePosition").value,
            join_date: document.getElementById("modalEmployeeJoinDate").value,
            phone: document.getElementById("modalEmployeePhone").value.trim(),
            email: document.getElementById("modalEmployeeEmail").value.trim(),
            status: document.getElementById("modalEmployeeStatus").value,
        };

        try {
            const url = mode === "add" ? "/api/admin/employees" : `/api/admin/employees/${encodeURIComponent(eid)}`;
            const method = mode === "add" ? "POST" : "PUT";
            const res = await GothamAPI.request(url, { method, body: JSON.stringify(payload) });
            GothamAPI.showToast(res.message || "Employee saved.", "success");
            closeModal("employeeModal");
            await Promise.all([loadEmployees(), loadOverview()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    });

    function promptDeleteEmployee(employeeId) {
        const emp = state.employees.find((item) => item.employee_id === employeeId);
        const label = emp ? `${emp.full_name} (${emp.employee_id})` : employeeId;
        document.getElementById("deleteModalTitle").textContent = "Delete Employee";
        document.getElementById("deleteModalMessage").innerHTML = `
            <p>Are you sure you want to permanently delete employee <strong>${GothamAPI.escapeHtml(label)}</strong>?</p>
        `;
        document.getElementById("confirmDeleteBtn").disabled = false;
        state.pendingDelete = { type: "employee", id: employeeId };
        openModal("deleteModal");
    }

    employeesTableBody.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-action]");
        if (!btn) return;
        const { action, id } = btn.dataset;
        if (action === "edit-employee") openEditEmployee(id);
        if (action === "delete-employee") promptDeleteEmployee(id);
    });

    employeeSearchEl.addEventListener("input", loadEmployees);
    employeeStatusFilterEl.addEventListener("change", renderEmployees);
    document.getElementById("refreshEmployeesAdminBtn").addEventListener("click", loadEmployees);

    // ================= SHARED DELETE EXECUTOR =================

    document.getElementById("confirmDeleteBtn").addEventListener("click", async () => {
        if (!state.pendingDelete) return;
        const { type, id } = state.pendingDelete;

        const endpointMap = {
            room: `/api/admin/rooms/${encodeURIComponent(id)}`,
            customer: `/api/admin/customers/${encodeURIComponent(id)}`,
            employee: `/api/admin/employees/${encodeURIComponent(id)}`,
        };

        try {
            const res = await GothamAPI.request(endpointMap[type], { method: "DELETE" });
            GothamAPI.showToast(res.message || "Record deleted.", "success");
            closeModal("deleteModal");
            state.pendingDelete = null;
            await Promise.all([loadRooms(), loadCustomers(), loadEmployees(), loadBookings(), loadOverview()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    });

    // ================= BOOKINGS FRONT DESK =================

    const bookingsTableBody = document.getElementById("bookingsTableBody");
    const bookingSearchEl = document.getElementById("bookingSearch");

    async function loadBookings() {
        const q = bookingSearchEl.value.trim();
        const url = q ? `/api/admin/bookings?q=${encodeURIComponent(q)}` : "/api/admin/bookings";
        try {
            const data = await GothamAPI.request(url);
            state.bookings = data.bookings || [];
            renderBookings();
        } catch (err) {
            bookingsTableBody.innerHTML = `<tr><td colspan="8" class="empty-cell">${GothamAPI.escapeHtml(err.message)}</td></tr>`;
        }
    }

    function renderBookings() {
        if (!state.bookings.length) {
            bookingsTableBody.innerHTML = `<tr><td colspan="8" class="empty-cell">No bookings found.</td></tr>`;
            return;
        }

        bookingsTableBody.innerHTML = state.bookings
            .map((b) => {
                const st = b.booking_status;
                let actionButtons = `<span class="text-dim-sm">No actions</span>`;
                if (st === "Confirmed") {
                    actionButtons = `
                        <button type="button" class="btn btn-success btn-sm" data-booking-action="checkin" data-id="${GothamAPI.escapeHtml(b.booking_id)}">Check-In</button>
                        <button type="button" class="btn btn-danger btn-sm" data-booking-action="cancel" data-id="${GothamAPI.escapeHtml(b.booking_id)}">Cancel</button>
                    `;
                } else if (st === "Checked-In") {
                    actionButtons = `
                        <button type="button" class="btn btn-primary btn-sm" data-booking-action="checkout" data-id="${GothamAPI.escapeHtml(b.booking_id)}">Check-Out</button>
                    `;
                }

                return `
                    <tr>
                        <td><strong>${GothamAPI.escapeHtml(b.booking_id)}</strong></td>
                        <td>${GothamAPI.escapeHtml(b.customer_name)}</td>
                        <td>${GothamAPI.escapeHtml(b.room_number)} (${GothamAPI.escapeHtml(b.room_type)})</td>
                        <td>${GothamAPI.escapeHtml(b.check_in_date)}</td>
                        <td>${GothamAPI.escapeHtml(b.check_out_date)}</td>
                        <td>${GothamAPI.escapeHtml(b.total_nights)}</td>
                        <td>${GothamAPI.statusBadge(st)}</td>
                        <td><div class="table-actions">${actionButtons}</div></td>
                    </tr>
                `;
            })
            .join("");
    }

    bookingsTableBody.addEventListener("click", async (e) => {
        const btn = e.target.closest("button[data-booking-action]");
        if (!btn) return;
        const action = btn.dataset.bookingAction;
        const id = btn.dataset.id;

        try {
            const res = await GothamAPI.request(`/api/admin/bookings/${encodeURIComponent(id)}/${action}`, {
                method: "POST",
            });
            GothamAPI.showToast(res.message, "success");
            await Promise.all([loadBookings(), loadRooms(), loadOverview()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    });

    bookingSearchEl.addEventListener("input", loadBookings);
    document.getElementById("refreshBookingsAdminBtn").addEventListener("click", loadBookings);

    // ================= INITIALIZE =================

    (async () => {
        try {
            await loadAdminProfile();
            await Promise.all([loadOverview(), loadRooms(), loadCustomers(), loadEmployees(), loadBookings()]);
        } catch (err) {
            GothamAPI.showToast(err.message, "error");
        }
    })();
});
