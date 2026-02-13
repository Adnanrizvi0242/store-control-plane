import time
import subprocess
from db import SessionLocal, Store

KUBECTL = r"C:\Program Files\Docker\Docker\resources\bin\kubectl.exe"
HELM = r"C:\Users\Adnan\AppData\Local\Microsoft\WinGet\Packages\Helm.Helm_Microsoft.Winget.Source_8wekyb3d8bbwe\windows-amd64\helm.exe"
CHART_PATH = "store-chart"

MAX_RETRIES = 3

def controller_loop():
    while True:
        print("Controller running...")
        db = SessionLocal()

        stores = db.query(Store).all()

        for s in stores:
            print("Store:", s.name, "Status:", s.status)

            # --------------------
            # Provisioning
            # --------------------
            if s.status in ["queued", "provisioning"]:

                if s.retries >= MAX_RETRIES:
                    s.status = "failed"
                    db.commit()
                    continue

                try:
                    s.status = "provisioning"
                    db.commit()

                    subprocess.run(
                        [HELM, "install", s.name, CHART_PATH, "-n", s.namespace],
                        check=True
                    )

                    s.status = "running"
                    db.commit()

                except Exception as e:
                    print("Provision failed:", e)
                    s.retries += 1
                    db.commit()

            # --------------------
            # Safe delete
            # --------------------
            if s.status == "deleting":
                print("Deleting store:", s.name)

                subprocess.run(
                    [HELM, "uninstall", s.name, "-n", s.namespace],
                    check=False
                )

                subprocess.run(
                    [KUBECTL, "delete", "namespace", s.namespace],
                    check=False
                )

                print("Removing DB row:", s.name)

                db.delete(s)
                db.commit()

        db.close()
        time.sleep(5)
