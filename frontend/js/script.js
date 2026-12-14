console.log("SCRIPT LOADED SUCCESSFULLY");
// ================= PAGE SWITCHING =================
function showPage(pageId){
    const pages = document.querySelectorAll(".page");
    pages.forEach(page => page.style.display = "none");

    const target = document.getElementById(pageId);
    if(target) target.style.display = "block";
}

// ================= ADMIN LOGIN =================
function adminLogin(){
    const username = document.getElementById("adminUsername").value.trim();
    const password = document.getElementById("adminPassword").value.trim();

    if(username === "admin" && password === "admin123"){
        window.location.href = "admin.html";
    } else {
        document.getElementById("adminError").innerText = "Invalid Admin Credentials!";
    }
}

// ================= STUDENT LOGIN =================
function studentLogin(){
    const username = document.getElementById("studentUsername").value.trim();
    const password = document.getElementById("studentPassword").value.trim();

    fetch("http://3.111.38.83:5000/student/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ username, password })
    })
    .then(response => {
        if(response.ok){
            localStorage.setItem("roll_no", username);
            window.location.href = "student.html";
        } else {
            document.getElementById("studentError").innerText = "Invalid Credentials!";
        }
    })
    .catch(error => {
        document.getElementById("studentError").innerText = "Server Error!";
        console.error(error);
    });
}

// ================= WINDOW LOAD =================
window.onload = function(){

    // ================= STUDENT REPORT LOAD =================
    const studentTable = document.getElementById("studentReportTable");

    if(studentTable){
        const roll_no = localStorage.getItem("roll_no");
        if(!roll_no) return;

        fetch("http://3.111.38.83:5000/student/report/" + roll_no)
        .then(res => res.json())
        .then(data => {

            let present = 0;
            studentTable.innerHTML = `
                <tr>
                    <th>Date</th>
                    <th>Status</th>
                </tr>
            `;

            data.forEach(item => {
                const timestamp = new Date(item.Timestamp);
                const date = timestamp.toLocaleDateString();

                const row = studentTable.insertRow();
                row.insertCell(0).innerText = date;
                row.insertCell(1).innerText = "Present";

                present++;
            });

            const absent = 0;
            const percent = present > 0 ? "100%" : "0%";

            const stats = document.querySelectorAll(".stats .glass p");
            if(stats.length >= 3){
                stats[0].innerText = present;
                stats[1].innerText = absent;
                stats[2].innerText = percent;
            }
        })
        .catch(err => console.error(err));
    }

    // ================= ADMIN REPORT LOAD =================
    const adminTable = document.getElementById("adminReportTable");

if(adminTable){
    fetch("http://3.111.38.83:5000/admin/records")
    .then(res => res.json())
    .then(data => {

        const header = `
            <tr>
                <th>Timestamp</th>
                <th>Roll No</th>
                <th>Student Name</th>
            </tr>
        `;

        adminTable.innerHTML = header;

        data.forEach(item => {
            const row = document.createElement("tr");

            const timestamp = new Date(item.Timestamp);
            const formatted = timestamp.toLocaleString();

            row.innerHTML = `
                <td>${formatted}</td>
                <td>${item.RollNo}</td>
                <td>${item.StudentName}</td>
            `;

            adminTable.appendChild(row);
        });

    })
    .catch(error => console.error("Admin Load Error:", error));
}
}

// ================= FILTER FUNCTIONS =================
function filterStudentReports(){
    alert("Filter feature can be connected to backend date filter API.");
}

function filterAdminReports(){
    alert("Filter feature can be connected to backend date filter API.");
}

// ================= CSV DOWNLOAD =================
function downloadStudentCSV(){
    exportTableToCSV("studentReportTable", "student_report.csv");
}

function downloadAdminCSV(){
    exportTableToCSV("adminReportTable", "admin_report.csv");
}

function exportTableToCSV(tableId, filename){
    const table = document.getElementById(tableId);
    let csv = [];

    for(let row of table.rows){
        let cols = Array.from(row.cells).map(cell => cell.innerText);
        csv.push(cols.join(","));
    }

    const blob = new Blob([csv.join("\n")], { type: "text/csv" });
    const link = document.createElement("a");

    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
}

// ================= LOGOUT =================
function logout(){
    localStorage.clear();
    window.location.href = "index.html";
}