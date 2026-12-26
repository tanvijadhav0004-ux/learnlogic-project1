# 🎉 EventPro - Event Management Software

A web application that connects **guests** and **event managers** in one place. Guests create events and share their budget, managers build an itemised cost, and the guest approves the final cost before the event is confirmed.

Built with **Flask**, **Bootstrap 5**, **SQLite** and **Chart.js**.

---

## 📸 Screenshots

### Home
![Home](assets/home.png)

### Dashboard (Analytics)
![Dashboard](assets/dashboard.png)

### Study Materials
![Study Materials](assets/study%20materials.png)

> Save your screenshots in the `assets/` folder with the names above.

---

## ✨ Features

### Guest
- Register, log in and log out
- Create, edit and delete events
- Inform and update the current budget (the newest entry is the current budget)
- Review the manager's itemised final cost
- Approve or reject the final cost
- Personal dashboard with charts
- Update profile

### Manager
- Maintain the price catalog (add, update, delete prices)
- Create, update and delete cost items for each event
- Compare costs with the guest's current budget
- Send the final cost to the guest for approval
- View all events and budgets
- Dashboard with analytics for all events

### Common
- Search, filters and pagination on Events and Budgets
- Dashboard with Chart.js charts (status, budget vs cost, monthly trend, type, cost by category)
- Select-a-question chatbot that fetches answers from the database (not a free-text chat)
- Responsive navbar and a professional Bootstrap UI
- Role-based access control and hashed passwords

---

## 🔄 Event Workflow

```
Requested → Cost Proposed → Approved
                 ↓
             Rejected
```

1. The guest creates an event, and its status is **Requested**.
2. The guest informs the current budget.
3. The manager adds costs and clicks **Send final cost for approval**, and the status becomes **Cost Proposed**.
4. The guest approves (**Approved**, locked) or rejects (**Rejected**) the cost.
5. Editing an event, or changing costs after a proposal, sends the event back to **Requested**.

---

## 🛠️ Tech Stack

| Layer      | Technology                        |
|------------|-----------------------------------|
| Backend    | Python, Flask                     |
| Frontend   | HTML, Bootstrap 5, Bootstrap Icons |
| Database   | SQLite (`db.sqlite`)              |
| Charts     | Chart.js                          |
| Security   | Werkzeug password hashing         |

---

## 📁 Project Structure

```
project/
├── app.py
├── db.sqlite                          # auto-generated on start
├── README.md
├── assets/
│   ├── home.png
│   ├── dashboard.png
│   └── study materials.png
└── templates/
    ├── index.html                     # homepage + shared macros
    ├── dashboard.html
    ├── profile.html
    ├── manager_guest_registration.html
    ├── manager_login.html
    ├── guest_login.html
    ├── about.html
    ├── add_event.html
    ├── add_budget.html
    ├── cost_management.html
    ├── view_event.html
    ├── view_budgets.html
    └── chatbot.html
```

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone <your-repository-url>
cd project
```

### 2. (Optional) Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install flask
```

### 4. Run the application
```bash
python app.py
```

### 5. Open in the browser
```
http://127.0.0.1:5000
```

> Every time the app starts, `db.sqlite` is deleted and regenerated with demo data, so data resets between runs. To start with an empty database, remove the `seed_demo_data(conn)` call in `init_db()` in `app.py`.

---

## 🔑 Demo Credentials

Password for all accounts: `password123`

| Role    | Email                  |
|---------|------------------------|
| Manager | manager@events.com     |
| Guest   | guest1@events.com      |
| Guest   | guest2@events.com      |

---

## 🗄️ Database Tables

| Table        | Purpose                                         |
|--------------|-------------------------------------------------|
| `users`      | Guests and managers (role, contact, password)   |
| `events`     | Events with status and approved cost            |
| `budgets`    | Budget history per event (latest is current)    |
| `price_list` | Manager's price catalog                         |
| `costs`      | Cost items per event (quantity × unit price)    |

---

## 🤖 Chatbot

The chatbot is a **select-a-question** assistant. Choose a question from the list and the answer is fetched from the database, for example:

- How many events are in each status?
- Which events are awaiting guest approval?
- How does each event's budget compare with its cost?
- Show the cost breakdown of a selected event
- What is the total value of approved events? (manager only)

Guests only see answers about their own events, while managers see all events.

---

## ⚙️ Configuration

Edit these values at the top of `app.py`:

| Setting      | Description                          | Default |
|--------------|--------------------------------------|---------|
| `CURRENCY`   | Currency symbol shown in the app     | `₹`     |
| `PER_PAGE`   | Rows per page in tables              | `6`     |
| `secret_key` | Flask session key (change in production) | demo key |

---

## 🔮 Future Improvements

- Email notifications for cost proposals and approvals
- Export events and costs to PDF or Excel
- Payment tracking
- Calendar view for events

---

## 📄 License

This project is created for learning and demonstration purposes.