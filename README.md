# 🚀 Store Control Plane

A Kubernetes-powered control plane that provisions, manages, and deletes isolated stores using Helm charts, lifecycle controllers, and guardrails — with a modern dashboard UI.

This project simulates how real SaaS platforms orchestrate tenant environments using operator-style reconciliation loops.

---

## ✨ Features

- Lifecycle controller with retry & healing
- Safe delete + namespace cleanup
- Resource quotas per store namespace
- Rate limiting & guardrails
- Declarative API architecture
- Background reconciliation loop
- Modern React dashboard UI
- Animated SaaS-style interface
- Kubernetes Helm orchestration
- Multi-store management

---

## 🧠 Architecture

User → Dashboard → API → Lifecycle Controller → Kubernetes → Helm Stores

The API is declarative.  
The controller performs reconciliation and healing — similar to a Kubernetes operator.

---

## 🛠 Tech Stack

- FastAPI (backend API)
- React (dashboard UI)
- Kubernetes + Helm
- SQLAlchemy + SQLite
- Lifecycle controller pattern
- Rate limiting & guardrails

---

## ▶ Running Locally

### Backend

```bash
cd backend
uvicorn app:app --reload
```

### Dashboard

```bash
cd dashboard
npm install
npm start
```

Open:

http://localhost:3000

---

## 📌 Why this project matters

This project demonstrates:

- operator-style system design
- control plane architecture
- platform engineering patterns
- SaaS tenant isolation
- lifecycle reconciliation
- DevOps orchestration concepts

It mirrors real-world infrastructure platforms used by modern SaaS systems.

---

## 👨‍💻 Developed by

**Adnan Rizvi**
