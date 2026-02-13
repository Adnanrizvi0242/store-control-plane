
from fastapi import FastAPI, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
import subprocess
import os
import yaml
from db import SessionLocal, Store
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import threading
from controller import controller_loop

app = FastAPI()

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


threading.Thread(target=controller_loop, daemon=True).start()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Paths setup ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMP_DIR = os.path.join(BASE_DIR, "tmp")
CHART_PATH = os.path.join(BASE_DIR, "store-chart")

# Ensure tmp folder exists
os.makedirs(TMP_DIR, exist_ok=True)

KUBECTL = r"C:\Program Files\Docker\Docker\resources\bin\kubectl.exe"
HELM = r"C:\Users\Adnan\AppData\Local\Microsoft\WinGet\Packages\Helm.Helm_Microsoft.Winget.Source_8wekyb3d8bbwe\windows-amd64\helm.exe"
import re

def sanitize(name: str) -> str:
    name = name.lower()
    name = re.sub(r"[^a-z0-9-]", "-", name)

    # must start with a letter
    if not name[0].isalpha():
        name = f"store-{name}"

    return name

class StoreRequest(BaseModel):
    store_name: str


@app.get("/")
def root():
    return {"status": "Provisioning API running"}


 
@app.get("/stores/{name}/status")
def check_status(name: str):

    cmd = [KUBECTL, "get", "pods", "-n", name, "--no-headers"]
    result = subprocess.run(cmd, capture_output=True, text=True)

    db = SessionLocal()
    store = db.query(Store).filter(Store.name == name).first()

    if not store:
        return {"status": "unknown"}

    # only auto-update if provisioning
    if store.status in ["queued", "provisioning"]:
        if "Running" in result.stdout:
            store.status = "running"
            db.commit()

    status = store.status
    db.close()

    return {"status": status}

# ---------------- CREATE STORE ----------------

@app.post("/create-store")
@limiter.limit("5/minute")
def create_store(request: Request,req: StoreRequest):

    db = SessionLocal()
    # ---- MAX STORE GUARD ----
    MAX_STORES = 5
    existing = db.query(Store).count()

    if existing >= MAX_STORES:
        db.close()
        return {"error": "store limit reached"}
    # -------------------------

    safe_name = sanitize(req.store_name)
    namespace = safe_name

    #namespace = safe_name
    TRAEFIK_IP = "127.0.0.1"
    TRAEFIK_PORT = "80"

    host = f"{safe_name}.127.0.0.1.sslip.io"
    values_file = os.path.join(TMP_DIR, f"{safe_name}-values.yaml")

    values = {
        "store": {
            "name": safe_name,
            "host": host
        }
    }

    with open(values_file, "w") as f:
        yaml.dump(values, f)

    # create namespace (ignore if exists)
    subprocess.run([KUBECTL, "create", "namespace", namespace], check=False)
    subprocess.run(
    [KUBECTL, "apply", "-n", namespace, "-f", os.path.join(BASE_DIR, "quota.yaml")],
    check=True
)

    # helm install (Windows-safe shell call)
    helm_cmd = f'"{HELM}" install {safe_name} "{CHART_PATH}" -n {namespace} -f "{values_file}"'
    subprocess.run(helm_cmd, shell=True, check=True)
    
    # save metadata
    store = Store(
        name=safe_name,
        namespace=namespace,
        status="running",
        url=host
    )

    db.add(store)
    db.commit()

    return {"status": "created", "url": store.url}


# ---------------- LIST STORES ----------------

@app.get("/stores")
def list_stores():
    db = SessionLocal()
    stores = db.query(Store).all()

    return [
        {
            "id": s.id,
            "name": s.name,
            "namespace": s.namespace,
            "status": s.status,
            "url": s.url,
            "created_at": str(s.created_at)
        }
        for s in stores
    ]


# ---------------- DELETE STORE ----------------

@app.delete("/stores/{name}")
def delete_store(name: str):
    db = SessionLocal()

    store = db.query(Store).filter(Store.name == name).first()

    if store:
        store.status = "deleting"
        db.commit()
        db.refresh(store)
    db.close()

    return {"status": "scheduled for deletion"}

