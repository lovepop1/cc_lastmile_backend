# 🚇 LastMile Backend — Cloud-Native Metro Feeder System

LastMile is a **distributed microservices backend** designed to solve the *last-mile connectivity problem* for metro commuters.
It connects riders arriving at metro stations with drivers operating fixed-route feeder vehicles using **real-time geospatial matching**.

The system runs on **Kubernetes**, uses **gRPC** internally, and implements a **Polyglot Persistence** strategy with Redis + PostgreSQL/PostGIS.

---

## 🏗️ Architecture Overview

The backend consists of **7 independent, decoupled microservices**:

### **1. Gateway Service (FastAPI)**

* Acts as the *single external entry point*.
* Converts REST/JSON (from mobile app) → internal gRPC calls.

### **2. Matching Service**

* The **brain** of the system.
* Uses geospatial algorithms (e.g., Redis `GEORADIUS`) to match riders with drivers within 2 km and compatible routes.

### **3. Driver Service**

* Handles **high-velocity GPS ingestion**.
* Stores driver states + live locations in Redis.

### **4. Trip Service**

* Manages the entire trip lifecycle:
  `REQUESTED → MATCHED → IN_PROGRESS → COMPLETED`.

### **5. User Service**

* Authentication (SHA256 + JWT).
* User, Driver, and Rider profiles.

### **6. Station Service**

* Maintains Metro Station metadata using **PostGIS** geofences.

### **7. Notification Service**

* Sends real-time updates using **Server-Sent Events (SSE)**.

---

## 🧱 Technology Stack

| Layer                | Technology                       |
| -------------------- | -------------------------------- |
| **Orchestration**    | Kubernetes (K8s)                 |
| **Containerization** | Docker                           |
| **Communication**    | gRPC (internal), REST (external) |
| **Databases**        | PostgreSQL + PostGIS, Redis      |
| **Scaling**          | Horizontal Pod Autoscaler (HPA)  |
| **Languages Used**   | Python (main), SQL, Shell        |

**Redis Usage:** Live locations, matching state, pub/sub events
**PostGIS Usage:** Spatial queries for stations, routes, polygons

---

## 🛠️ Prerequisites

Ensure you have the following installed:

* Docker Desktop (with Kubernetes enabled)
* `kubectl`
* `helm`
* Python **3.9+**

---

## 🚀 Deployment Guide

### **1. Build the Docker Image**

```bash
docker build -t lastmile-backend:v1 .
```

---

### **2. Create Kubernetes Namespace**

```bash
kubectl create namespace lastmile
kubectl config set-context --current --namespace=lastmile
```

---

### **3. Deploy Databases**

#### 📌 Install Redis

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install lastmile-redis bitnami/redis \
  --set auth.enabled=false \
  --set architecture=standalone
```

#### 📌 Install PostgreSQL (PostGIS)

```bash
helm install lastmile-db bitnami/postgresql \
  --set global.security.allowInsecureImages=true \
  --set image.registry=docker.io \
  --set image.repository=postgis/postgis \
  --set image.tag=16-3.4 \
  --set auth.postgresPassword=dbpassword123 \
  --set primary.containerSecurityContext.enabled=false \
  --set primary.podSecurityContext.enabled=false
```

---

### **4. Deploy Microservices**

#### Apply Configs

```bash
kubectl apply -f k8s/config-env.yaml
```

#### Deploy Backend Services

```bash
kubectl apply -f k8s/deployments.yaml
```

#### Deploy API Gateway (Port 8000)

```bash
kubectl apply -f k8s/gateway-deployment.yaml
```

#### Enable Auto-Scaling

```bash
kubectl apply -f k8s/hpa.yaml
```

---

### **5. Seed the Database**

Wait for pods to be ready:

```bash
kubectl get pods
```

#### Open port-forward tunnel:

```bash
kubectl port-forward svc/lastmile-db-postgresql 5433:5432 -n lastmile
```

#### Run SQL schema + seed data:

```bash
export PGPASSWORD='dbpassword123'

psql -h 127.0.0.1 -p 5433 -U postgres -d postgres -f db/sql/init.sql
psql -h 127.0.0.1 -p 5433 -U postgres -d postgres -f db/sql/seed.sql
```

---

## 🧪 Testing & Verification

The `demo/` folder includes testing utilities.

---

### **1. Full System Audit**

```bash
python3 demo/audit_backend.py
```

**Expected Output:**
✨ **AUDIT COMPLETE. BACKEND IS 100% READY.**

---

### **2. Live Matching Simulation**

```bash
python3 demo/simulate_driver_arrival.py
```

---

### **3. Resilience Test — Chaos Monkey Style**

```bash
chmod +x demo/demo_resilience.sh
./demo/demo_resilience.sh
```

---

### **4. Auto-Scaling Test**

```bash
chmod +x demo/demo_scale.sh
./demo/demo_scale.sh
```

---

## 🤖 Use of AI Tools

| Tool          | Usage                           | Human Intervention                                        |
| ------------- | ------------------------------- | --------------------------------------------------------- |
| **Gemini**    | gRPC proto files, K8s templates | Fixed distributed-state issues & race conditions manually |
| **Replit AI** | React Native UI scaffolding     | Implemented custom Hybrid Sync model (SSE + Polling)      |

---

## 🔒 Security Notes

* Passwords hashed with **SHA256**.
* JWTs used for session management.
* Only the **Gateway Service** is externally exposed.
* All internal communication uses the private K8s network.
* Secrets managed via **Kubernetes Secrets** (`k8s/config-env.yaml`).
* Databases run inside the cluster with isolated access rules.

---