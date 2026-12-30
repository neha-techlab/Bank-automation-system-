# Apex Cloud Bank – Cloud-Based Bank Automation System

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Flask 3.1](https://img.shields.io/badge/Framework-Flask%203.1-black.svg)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/Database-PostgreSQL-blue.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Container-Docker%20Ready-2496ED.svg)](https://www.docker.com/)
[![API](https://img.shields.io/badge/API-REST%20%7C%20Swagger-green.svg)]()

**A Secure, Scalable, and Intelligent Cloud-Based Banking Automation Platform**

Apex Cloud Bank is a cloud-enabled core banking automation system designed to digitize and streamline banking operations for customers, bank employees, and system administrators.The platform integrates role-based access control (RBAC), multi-rail fund transfers, dynamic EMI loan management, fixed deposits, multi-cloud storage, rule-based fraud detection, REST APIs, and executive reporting into a centralized banking solution.

---

## 🏛️ System Features

### 1. Role-Based Access Control (RBAC)

The application provides three dedicated portals with role-specific permissions and functionality.

#### 👤 Customer Portal
- Secure customer registration and login.
- Two-Factor Authentication (2FA) using simulated OTP verification.
- Digital passbook with Savings and Current account balances.
- Multi-rail fund transfers:
  - NEFT
  - RTGS
  - IMPS
  - UPI
  - Internal Transfers
- Download account statements in:
  - PDF using ReportLab.
  - Excel (.xlsx).
  - CSV.
- Apply for loans with a dynamic EMI calculator.
- Open and manage Fixed Deposits.
- Quarterly compound interest calculation.
- Premature Fixed Deposit withdrawal simulation.
- Utility and recurring bill payments:
  - Electricity
  - Water
  - Gas
  - Internet
  - Mobile
  - Credit Cards
- Beneficiary address book with transaction limits.
- Floating AI Banking Chatbot Assistant available 24/7.

#### 🏦 Bank Employee Desk
- KYC verification queue with document inspection.
- Approve or reject customer KYC applications.
- Customer search and management directory.
- Account freeze, unfreeze, and closure operations.
- Instant customer onboarding through the branch desk.
- Loan application verification and credit underwriting.
- Approve or reject loan applications.
- Automated loan fund disbursement.
- Branch transaction ledger auditing.

#### 🛡️ System Administrator HQ
- Centralized banking administration dashboard.
- Key Performance Indicators (KPIs) and liquidity metrics.
- Interactive financial analytics using Chart.js.
- Staff management and branch network directory.
- IFSC-based branch routing.
- Rule-Based Fraud Detection Desk.
- Security audit logs with CSV export.
- Database snapshot creation for disaster recovery.
- Backup catalog and snapshot downloads.
- Executive report generation for:
  - Customer master records.
  - Transaction ledger.
  - Loan portfolios.

### 2. Rule-Based Fraud Detection

The system includes a fraud monitoring mechanism that identifies potentially suspicious transaction activities.

**Fraud Detection Rules:**
- High-value transactions exceeding ₹50,000.
- Unusual transaction frequency or transfer velocity.
- Rapid account balance depletion.
- Transactions occurring during unusual hours.

Suspicious transactions are flagged for administrative monitoring and investigation.

### 3. Multi-Cloud Storage Architecture

The application provides a cloud storage abstraction layer supporting multiple storage providers.

**Supported Cloud Providers:**
- Amazon Web Services (AWS S3).
- Microsoft Azure Blob Storage.
- Google Cloud Storage.

**Key Capabilities:**
- Provider configuration through environment variables.
- Centralized cloud storage abstraction.
- Automated fallback to local mirrored storage.
- Flexible storage integration across supported providers.

### 4. REST APIs & Interactive Swagger Documentation

The application provides a RESTful API gateway for integrating banking functionality with external applications.

**API Features:**
- JWT-authenticated REST APIs.
- API gateway available at `/api/v1`.
- Interactive Swagger documentation.
- Endpoint testing through Swagger UI.
- Structured API responses.

**Swagger UI:**

```text
http://127.0.0.1:5000/api/docs
```

---

## 🔐 Default Demo Accounts

The application automatically initializes demo data during its first launch.

| Role | Username | Password | Access |
|---|---|---|---|
| Administrator | `admin` | `Admin@123` | System administration, fraud monitoring, backups, analytics |
| Bank Employee | `employee` | `Employee@123` | Customer onboarding, KYC verification, loan approvals |
| Customer 1 | `customer1` | `Customer@123` | Verified KYC, active accounts and loans |
| Customer 2 | `customer2` | `Customer@123` | Pending KYC submission for testing |

**Demo OTP Verification:**  
During login, a six-digit OTP is simulated and displayed in a blue alert banner for convenient verification.

*Note: These are demonstration credentials. Do not use them in a production banking environment.*

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.11+ |
| Backend Framework | Flask 3.1 |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Bootstrap 5 |
| Data Visualization | Chart.js |
| Authentication | JWT, OTP Simulation, RBAC |
| API Documentation | OpenAPI / Swagger |
| PDF Generation | ReportLab |
| Excel Generation | OpenPyXL |
| Cloud Storage | AWS S3, Azure Blob Storage, Google Cloud Storage |
| Containerization | Docker, Docker Compose |
| Testing | Python unittest |

---

## 🏗️ System Architecture

Apex Cloud Bank follows a modular Flask application architecture.

```text
                   APEX CLOUD BANK
                          |
             +------------+------------+
             |            |            |
             v            v            v
          Customer     Employee      Admin
           Portal        Desk          HQ
             |            |            |
             +------------+------------+
                          |
                          v
                  Flask Application
                          |
          +---------------+---------------+
          |               |               |
          v               v               v
     Authentication   Banking Services   REST APIs
          |               |               |
          v               v               v
       RBAC / JWT     Transactions      Swagger
                      Loans / FD
                      Fraud Detection
                          |
                          v
                   Database Layer
                          |
                          v
                      PostgreSQL
                          |
             +------------+------------+
             |            |            |
             v            v            v
           AWS S3      Azure Blob     Google Cloud
                          |
                          v
                   Local Fallback
```



## 📁 Repository Structure

```text
bank-automation-system/
│
├── app/
│   ├── __init__.py                # App factory, blueprints and DB initialization
│   │
│   ├── models/                    # SQLAlchemy database models
│   │
│   ├── authentication/            # Login, registration, OTP and lockout routes
│   │
│   ├── customer/                  # Customer banking portal and AI chatbot
│   │
│   ├── employee/                  # Employee operations, KYC and loan approvals
│   │
│   ├── admin/                     # Admin analytics, fraud monitoring and backups
│   │
│   ├── api/                       # REST API v1 endpoints and Swagger specification
│   │
│   ├── services/                  # Banking, loans, FD, fraud, cloud and reports
│   │
│   ├── utils/                     # Decorators, CAPTCHA and seed data
│   │
│   ├── static/                    # CSS, JavaScript, Chart.js and assets
│   │
│   └── templates/                 # Responsive Bootstrap 5 HTML templates
│
├── config.py                      # Application configurations
├── run.py                         # Application entry point
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Docker image configuration
├── docker-compose.yml             # Flask and PostgreSQL containers
│
├── tests/                         # Automated unit and integration tests
│
├── docs/                          # Architecture, UML and API documentation
│
└── README.md                      # Project documentation
```

---

##  Real-World Applications

- Digital banking and account management.
- Automated customer onboarding and KYC verification.
- Secure online fund transfers.
- Loan application and EMI management.
- Fixed Deposit management.
- Suspicious transaction monitoring.
- Multi-branch banking administration.
- Financial reporting and transaction auditing.
- Cloud-based banking infrastructure.

---

##  Future Enhancements

- Integrate real OTP delivery through SMS or email providers.
- Implement advanced machine learning-based fraud detection.
- Integrate real banking payment gateways.
- Add biometric authentication.
- Introduce advanced financial analytics and forecasting.
- Expand cloud deployment with high availability and automated recovery.
- Strengthen security with additional transaction verification mechanisms.

---


## 🎯 Project Objective

The primary objective of Apex Cloud Bank is to demonstrate how cloud computing, web technologies, database management, automation, and security mechanisms can be combined to simplify banking operations.By integrating customer services, employee workflows, administrative controls, financial reporting, and fraud monitoring into one platform, the system demonstrates a centralized approach to modern digital banking automation.

