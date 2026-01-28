console.log("app.js loaded");

/* ===============================
   LOGIN → BACKEND
================================ */

document.addEventListener("DOMContentLoaded", () => {

    const loginForm = document.getElementById("loginForm");
    const errorMsg = document.getElementById("errorMsg");

    // 🔒 SAFETY CHECK (VERY IMPORTANT)
    if (!loginForm) {
        console.error("❌ loginForm not found in HTML");
        return;
    }

    loginForm.addEventListener("submit", function (e) {
        e.preventDefault(); // page reload stop

        const emailInput = document.getElementById("email");
        const passwordInput = document.getElementById("password");

        if (!emailInput || !passwordInput) {
            console.error("❌ Email or Password input not found");
            return;
        }

        const email = emailInput.value;
        const password = passwordInput.value;

        fetch("/login", {
            method: "POST",
            credentials: "include",   // ✅ TYPO FIXED
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        })
        .then(response => response.json())
        .then(data => {
            console.log("Response:", data);

            if (data.status === "success") {

                // 🔑 ROLE AUTO DETECTED FROM SQLITE
                if (data.role === "admin") {
                    window.location.href = "/admin/home";
                } 
                else if (data.role === "student") {
                    window.location.href = "/student/home";
                }

            } else {
                errorMsg.textContent = data.message;
            }
        })
        .catch(error => {
            console.error(error);
            errorMsg.textContent = "Server error. Try again.";
        });
    });

});
