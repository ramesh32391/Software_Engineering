document.addEventListener("DOMContentLoaded", function () {
    
    // ✅ Register Form Validation
    const registerForm = document.querySelector("#registerForm");
    if (registerForm) {
        registerForm.addEventListener("submit", function (e) {
            let username = document.querySelector("#username").value.trim();
            let email = document.querySelector("#email").value.trim();
            let password = document.querySelector("#password").value.trim();

            if (username.length < 3) {
                alert("Username must be at least 3 characters!");
                e.preventDefault();
            }
            if (!email.includes("@") || !email.includes(".")) {
                alert("Enter a valid email!");
                e.preventDefault();
            }
            if (password.length < 6) {
                alert("Password must be at least 6 characters long!");
                e.preventDefault();
            }
        });
    }

    // ✅ Login Form Validation
    const loginForm = document.querySelector("#loginForm");
    if (loginForm) {
        loginForm.addEventListener("submit", function (e) {
            let username = document.querySelector("#loginUsername").value.trim();
            let password = document.querySelector("#loginPassword").value.trim();

            if (username === "") {
                alert("Username is required!");
                e.preventDefault();
            }
            if (password === "") {
                alert("Password is required!");
                e.preventDefault();
            }
        });
    }

    // ✅ Appointment Booking Validation
    const appointmentForm = document.querySelector("#appointmentForm");
    if (appointmentForm) {
        appointmentForm.addEventListener("submit", function (e) {
            let name = document.querySelector("#name").value.trim();
            let vehicle = document.querySelector("#vehicle").value.trim();
            let date = document.querySelector("#date").value;

            if (name.length < 3) {
                alert("Name must be at least 3 characters!");
                e.preventDefault();
            }
            if (vehicle === "") {
                alert("Enter your vehicle model!");
                e.preventDefault();
            }
            if (date === "") {
                alert("Select an appointment date!");
                e.preventDefault();
            }
        });
    }
});
