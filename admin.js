const BACKEND = "http://localhost:8000";

const FETCH_OPTIONS = {
    credentials: "include"
};


// SHOW MESSAGE
function showMessage(id, message, type = "") {

    const element = document.getElementById(id);

    element.textContent = message;
    element.className = "message " + type;
}


// DISPLAY GENERATED PASSWORD
function displayPassword(messageId, password, heading) {

    const container = document.getElementById(messageId);

    container.innerHTML = "";
    container.className = "message success";

    const title = document.createElement("div");
    title.textContent = heading;

    const passwordBox = document.createElement("div");
    passwordBox.className = "password-display";

    const passwordText = document.createElement("span");
    passwordText.className = "password-value";
    passwordText.textContent = password;

    const copyButton = document.createElement("button");

    copyButton.type = "button";
    copyButton.className = "copy-btn";
    copyButton.textContent = "Copy";

    copyButton.addEventListener("click", async function () {

        try {
            await navigator.clipboard.writeText(password);
            copyButton.textContent = "Copied!";
        } catch (error) {
            alert("Please select and copy the password.");
        }

    });

    passwordBox.appendChild(passwordText);
    passwordBox.appendChild(copyButton);

    container.appendChild(title);
    container.appendChild(passwordBox);
}


// ADMIN LOGIN
async function adminLogin() {

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    if (!username || !password) {
        showMessage("login-error", "Enter admin email and password.", "error");
        return;
    }

    try {

        const response = await fetch(BACKEND + "/admin_login", {
            ...FETCH_OPTIONS,
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showMessage("login-error", data.error || "Login failed.", "error");
            return;
        }

        document.getElementById("login-screen").style.display = "none";
        document.getElementById("admin-panel").style.display = "block";
        document.getElementById("password").value = "";

        loadUsers();

    } catch (error) {

        console.error(error);

        showMessage(
            "login-error",
            "Cannot connect to Flask backend.",
            "error"
        );
    }
}


// CREATE EMPLOYEE WITH AUTOMATIC SIX-DIGIT PASSWORD
async function createUser() {

    const email = document.getElementById("new-email").value.trim();

    if (!email) {
        showMessage("create-msg", "Enter employee email.", "error");
        return;
    }

    try {

        const response = await fetch(BACKEND + "/admin_create_user", {
            ...FETCH_OPTIONS,
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showMessage("create-msg", data.error || "Could not create employee.", "error");
            return;
        }

        displayPassword(
            "create-msg",
            data.password,
            "Employee created. Generated 6-digit password:"
        );

        document.getElementById("new-email").value = "";

        loadUsers();

    } catch (error) {

        console.error(error);

        showMessage("create-msg", "Cannot connect to backend.", "error");
    }
}


// RESET EMPLOYEE PASSWORD
async function changePassword() {

    const email = document.getElementById("change-email").value.trim();

    if (!email) {
        showMessage("change-msg", "Enter employee email.", "error");
        return;
    }

    try {

        const response = await fetch(BACKEND + "/admin_change_password", {
            ...FETCH_OPTIONS,
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showMessage("change-msg", data.error || "Password reset failed.", "error");
            return;
        }

        displayPassword(
            "change-msg",
            data.password,
            "New password generated:"
        );

        document.getElementById("change-email").value = "";

        loadUsers();

    } catch (error) {

        console.error(error);

        showMessage("change-msg", "Cannot connect to backend.", "error");
    }
}


// DELETE EMPLOYEE
async function deleteUser() {

    const email = document.getElementById("delete-email").value.trim();

    if (!email) {
        showMessage("delete-msg", "Enter employee email.", "error");
        return;
    }

    if (!confirm("Are you sure you want to delete " + email + "?")) {
        return;
    }

    try {

        const response = await fetch(BACKEND + "/admin_delete_user", {
            ...FETCH_OPTIONS,
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showMessage("delete-msg", data.error || "Could not delete employee.", "error");
            return;
        }

        showMessage("delete-msg", "Employee deleted successfully.", "success");

        document.getElementById("delete-email").value = "";

        loadUsers();

    } catch (error) {

        console.error(error);

        showMessage("delete-msg", "Cannot connect to backend.", "error");
    }
}


// LOAD EMPLOYEE LIST
async function loadUsers() {

    const tbody = document.getElementById("employee-body");

    tbody.innerHTML = `
        <tr>
            <td colspan="5" class="empty-message">Loading employees...</td>
        </tr>
    `;

    try {

        const response = await fetch(BACKEND + "/admin_list_users", {
            ...FETCH_OPTIONS
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Could not load employees.");
        }

        const employees = data.employees || [];

        tbody.innerHTML = "";

        if (employees.length === 0) {

            tbody.innerHTML = `
                <tr>
                    <td colspan="5" class="empty-message">No employees found.</td>
                </tr>
            `;

            return;
        }

        employees.forEach((employee, index) => {

            const row = document.createElement("tr");

            const values = [
                index + 1,
                employee.email,
                employee.created_at || "-",
                employee.last_reset_at || "Never",
                employee.generated_password || "Not available"
            ];

            values.forEach(value => {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.appendChild(cell);
            });

            tbody.appendChild(row);
        });

    } catch (error) {

        console.error(error);

        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-message">
                    Could not load employees. Please log in again or check Flask.
                </td>
            </tr>
        `;
    }
}


// DOWNLOAD EMPLOYEE LIST AS CSV
function downloadCSV() {

    const rows = document.querySelectorAll("#employee-body tr");

    const csvRows = [
        ["No", "Employee Email", "Created At", "Last Password Reset", "Password"]
    ];

    let count = 0;

    rows.forEach(row => {

        const cells = row.querySelectorAll("td");

        if (cells.length === 5) {

            csvRows.push(
                Array.from(cells).map(cell => cell.innerText)
            );

            count++;
        }
    });

    if (count === 0) {
        alert("No employees available to download.");
        return;
    }

    const csv = csvRows.map(row =>
        row.map(value =>
            '"' + String(value).replace(/"/g, '""') + '"'
        ).join(",")
    ).join("\n");

    const blob = new Blob(["\uFEFF" + csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "DocChat_Employees.csv";

    document.body.appendChild(link);

    link.click();
    link.remove();

    URL.revokeObjectURL(url);
}


// ADMIN LOGOUT
async function logout() {

    try {

        await fetch(BACKEND + "/admin_logout", {
            ...FETCH_OPTIONS,
            method: "POST"
        });

    } catch (error) {
        console.error(error);
    }

    document.getElementById("admin-panel").style.display = "none";
    document.getElementById("login-screen").style.display = "flex";

    document.getElementById("username").value = "";
    document.getElementById("password").value = "";

    document.getElementById("new-email").value = "";
    document.getElementById("change-email").value = "";
    document.getElementById("delete-email").value = "";

    showMessage("login-error", "");
    showMessage("create-msg", "");
    showMessage("change-msg", "");
    showMessage("delete-msg", "");
}


// PRESS ENTER TO LOGIN
document.addEventListener("keydown", function (event) {

    if (
        event.key === "Enter" &&
        document.getElementById("login-screen").style.display !== "none"
    ) {
        adminLogin();
    }

});
