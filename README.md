# 💰 Smart BachatGat Pro

### A Smart Self-Help Group (Bachat Gat) Management System

<p align="center">

**Smart BachatGat Pro v2.1.0**  
A digital platform designed to simplify Self-Help Group (SHG) management through member tracking, savings, loan management, repayment monitoring, penalty tracking, and automated notifications.

</p>

---

## 📌 Overview

**Smart BachatGat Pro** is a web-based application designed to digitize and streamline the operations of Self-Help Groups (Bachat Gats). It helps group leaders and members manage financial activities, maintain transparency, track loans, monitor deposits, and manage overdue payments efficiently.

Version **2.1.0** introduces a Late Deposit Penalty System and Email/SMS notifications to improve payment tracking and communication.


## 🎯 Problem Statement

Traditionally, Self-Help Groups (Bachat Gats) manage member details, savings, loan distributions, repayments, and financial records manually using notebooks and registers. Maintaining these records manually is time-consuming, difficult to track, and prone to calculation errors, missing entries, and inconsistencies. Tracking overdue deposits, loan balances, repayment schedules, and penalties becomes increasingly challenging as the group grows.

**Smart BachatGat Pro aims to digitize the traditional Bachat Gat management process** by providing a centralized platform to manage member records, deposits, loans, repayments, loan schemes, and penalty tracking. It reduces manual paperwork, improves financial transparency, simplifies record maintenance, and enables timely communication through automated email and SMS notifications.

---

## ✨ Features

### 👥 Member & Group Management
- Create and manage Self-Help Groups.
- Register and maintain member information.
- Manage group members and their activities.
- Separate leader and member functionalities.

### 💵 Deposit Management
- Record member deposits and savings.
- Track deposit transactions.
- Monitor deposit history and payment status.

### 🏦 Loan Management
- Manage loan applications and approvals.
- Track loan distribution and repayment.
- Monitor outstanding loan balances.
- Manage loan schemes and eligibility.

### 📋 Loan Schemes & Application Workflow
- Create and manage loan schemes.
- Handle loan application workflows.
- Track application statuses and approvals.

### 🚨 Late Deposit Penalty System — NEW
- Configure monthly deposit schedules.
- Track missed or overdue deposits.
- Automatically generate penalties for late deposits.
- Manually add penalties when required.
- Mark penalties as paid.
- Allow administrators to waive penalties.
- Monitor penalty records and payment status.

### 📧 Email & 📱 SMS Notifications — NEW
- Send deposit reminders to members.
- Notify members when penalties are added.
- Email notifications through SMTP.
- SMS notifications using Twilio.
- Improve communication between group leaders and members.

---

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React.js, JavaScript |
| Backend | Python, FastAPI |
| API | REST API |
| Database | SQLAlchemy, configured database |
| Authentication | Authentication & role-based access |
| Email | SMTP / Gmail |
| SMS | Twilio |
| API Documentation | Swagger UI / OpenAPI |

---

## 📂 Project Structure

```text
Smart-BachatGat-Pro/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── penalties.py
│   │   │   ├── routes.py
│   │   │   ├── auth.py
│   │   │   ├── groups.py
│   │   │   ├── members.py
│   │   │   └── loan_schemes.py
│   │   │
│   │   ├── models/
│   │   │   └── models.py
│   │   │
│   │   ├── schemas/
│   │   │   └── schemas.py
│   │   │
│   │   ├── services/
│   │   │   └── notifications.py
│   │   │
│   │   └── main.py
│   │
│   ├── .env
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── components/
│       │   └── common/
│       │       └── Sidebar.jsx
│       │
│       └── pages/
│           ├── leader/
│           │   └── LeaderPenalties.jsx
│           │
│           └── member/
│                └── MemberPenalties.jsx
│
└── README.md
```

---

## ⚙️ Installation & Setup

### 📋 Prerequisites

Make sure you have the following installed:

- Python 3.10+
- Node.js & npm
- Git
- Database configured for the application

---

### 🐍 Backend Setup (FastAPI)

**1. Navigate to the backend directory**

```bash
cd backend
```

**2. Create a virtual environment**

```bash
python -m venv venv
```

**3. Activate the virtual environment**

Windows:

```bash
venv\Scripts\activate
```

Mac/Linux:

```bash
source venv/bin/activate
```

**4. Install dependencies**

```bash
pip install -r requirements.txt
```

**5. Configure environment variables**

Create a `.env` file inside the backend directory.

```env
DATABASE_URL=your_database_url

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password

TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_PHONE=your_twilio_phone_number
```

**6. Start the backend server**

```bash
uvicorn app.main:app --reload
```

📍 Backend URL: `http://localhost:8000`

📚 API Documentation: `http://localhost:8000/docs`

---

### ⚛️ Frontend Setup (React)

**1. Navigate to the frontend directory**

```bash
cd frontend
```

**2. Install dependencies**

```bash
npm install
```

**3. Start the frontend application**

```bash
npm start
```

📍 Frontend URL: `http://localhost:3000`

---

## 📧 Email Configuration (Gmail SMTP)

To enable email notifications:

1. Enable **2-Step Verification** in your Google Account.
2. Open Google Account → Security → App Passwords.
3. Generate a new App Password.
4. Add your Gmail address and App Password to the backend `.env` file.

```env
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_16_character_app_password
```

> 🔐 Never commit your credentials or `.env` file to GitHub.

---

## 📱 SMS Configuration (Twilio)

SMS notifications are optional and require a Twilio account.

1. Create an account at [Twilio](https://www.twilio.com/).
2. Obtain your Account SID and Auth Token.
3. Configure your Twilio phone number.
4. Add the credentials to your `.env` file.

```env
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_PHONE=your_twilio_phone_number
```

---

## 🔄 Penalty Management Workflow

```mermaid
flowchart TD
    A[Leader Configures Deposit Schedule] --> B[Monthly Deposit Due Date]
    B --> C{Member Deposited?}
    C -->|Yes| D[Payment Recorded]
    C -->|No| E[Send Email / SMS Reminder]
    E --> F[Monthly Penalty Check]
    F --> G[Penalty Generated]
    G --> H[Member Notified]
    H --> I{Penalty Status}
    I -->|Paid| J[Mark Penalty Paid]
    I -->|Waived| K[Admin Waives Penalty]
```

### Workflow Explanation

1. The group leader configures the monthly deposit amount and due date.
2. The system tracks deposit schedules and payment records.
3. Members who have not deposited receive reminders.
4. The monthly penalty check identifies missed deposits.
5. Penalties are generated for eligible members.
6. Members receive notifications about newly generated penalties.
7. Leaders update penalty status after payment collection.
8. Administrators can waive penalties when necessary.

---

## 🔗 API Endpoints

### 📅 Deposit Schedule APIs

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/deposit-schedules` | Retrieve all deposit schedules |
| `POST` | `/deposit-schedules` | Create or update group deposit schedules |

### 🚨 Penalty APIs

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/penalties` | Retrieve penalties with optional filters |
| `POST` | `/penalties` | Create a penalty and send notification |
| `PATCH` | `/penalties/{id}/pay` | Mark penalty as paid |
| `PATCH` | `/penalties/{id}/waive` | Waive a penalty (Admin only) |
| `POST` | `/penalties/run-monthly-check` | Automatically generate penalties for missed deposits |
| `POST` | `/penalties/send-reminders?group_id=` | Send deposit reminders to group members |

---

## 🔐 Security & Configuration

- Store sensitive credentials in environment variables.
- Never expose SMTP passwords, Twilio tokens, or database credentials.
- Restrict administrative operations based on user roles.
- Secure API endpoints with appropriate authentication and authorization.
- Exclude `.env`, virtual environments, and cache files from version control.

### Recommended `.gitignore`

```gitignore
# Environment variables
.env
*.env

# Python
venv/
.venv/
__pycache__/
*.pyc

# Node
node_modules/

# Build
build/
dist/

# IDE
.vscode/
.idea/
```

---

## 🚀 Future Enhancements

- 📊 Financial analytics and group savings dashboards
- 📈 Monthly savings and loan reports
- 🔔 Scheduled automated notifications
- 📄 PDF receipts and financial statements
- 📱 Mobile-friendly responsive UI
- 📉 Loan repayment analytics
- 🔎 Transaction history and audit logs

---

## 👨‍💻 Project Information

| | |
|---|---|
| **Project Name** | Smart BachatGat Pro |
| **Version** | 2.1.0 |
| **Category** | Financial Management / SHG Management |
| **Backend** | FastAPI |
| **Frontend** | React.js |
| **Primary Focus** | Group savings, loans, repayments, penalties & notifications |

---

<p align="center">

### 💡 Digitizing Savings. Simplifying Finance. Empowering Communities.

**Smart BachatGat Pro — Built for better financial management of Self-Help Groups.**

</p>
