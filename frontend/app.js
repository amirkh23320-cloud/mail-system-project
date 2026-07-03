const API_URL = "http://localhost:8000";
let isLoginMode = true;

function toggleMode() {
    isLoginMode = !isLoginMode;
    document.getElementById("title").innerText = isLoginMode ? "ورود به سیستم" : "ثبت نام جدید";
    document.getElementById("mainBtn").innerText = isLoginMode ? "ورود" : "ثبت نام";
    document.getElementById("toggleText").innerText = isLoginMode ? "حساب کاربری ندارید؟ ثبت نام کنید" : "حساب دارید؟ وارد شوید";
}

async function handleAuth() {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const endpoint = isLoginMode ? "/login" : "/register";

    const response = await fetch(API_URL + endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });

    const data = await response.json();
    if (response.ok) {
        if (isLoginMode) {
            localStorage.setItem("token", data.access_token);
            window.location.href = "dashboard.html";
        } else {
            alert("ثبت نام با موفقیت انجام شد. حالا وارد شوید.");
            toggleMode();
        }
    } else {
        alert(data.detail || "خطایی رخ داد");
    }
}

async function sendLetter() {
    const receiver_username = document.getElementById("receiver").value;
    const subject = document.getElementById("subject").value;
    const body = document.getElementById("body").value;
    const fileInput = document.getElementById("fileInput").files[0];
    const token = localStorage.getItem("token");

    const formData = new FormData();
    formData.append("receiver_username", receiver_username);
    formData.append("subject", subject);
    formData.append("body", body);
    formData.append("token", token);
    if (fileInput) {
        formData.append("file", fileInput);
    }

    const response = await fetch(API_URL + "/letters/send", {
        method: "POST",
        body: formData
    });

    if (response.ok) {
        alert("نامه با موفقیت ارسال شد");
        document.getElementById("receiver").value = "";
        document.getElementById("subject").value = "";
        document.getElementById("body").value = "";
        document.getElementById("fileInput").value = "";
    } else {
        alert("خطا در ارسال نامه");
    }
}

async function loadInbox() {
    const token = localStorage.getItem("token");
    const response = await fetch(API_URL + `/letters/inbox?token=${token}`);
    if (response.ok) {
        const letters = await response.json();
        const container = document.getElementById("inboxList");
        container.innerHTML = "";
        letters.forEach(l => {
            container.innerHTML += `
                <div class="letter-item">
                    <strong>فرستنده:</strong> ${l.sender} <br>
                    <strong>موضوع:</strong> ${l.subject} <br>
                    <strong>متن:</strong> ${l.body} <br>
                    <strong>پیوست:</strong> ${l.attachment ? l.attachment : 'ندارد'} <br>
                    <small>تاریخ: ${l.created_at}</small>
                </div>
            `;
        });
    }
}

function logout() {
    localStorage.removeItem("token");
    window.location.href = "index.html";
}
