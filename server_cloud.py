"""
Cloud server สำหรับ Railway
- Serve DashBoard1_6-Cenproject.html
- ดึง .xlsx จาก Nextcloud แล้วส่งให้ client
- ไม่มี playwright (browser อยู่บน PC)
"""
import http.server, json, os, sys
from pathlib import Path
import requests

BASE_DIR = Path(__file__).parent.resolve()
PORT     = int(os.environ.get("PORT", 8080))  # Railway inject PORT อัตโนมัติ

# Nextcloud config
NC_URL      = "https://drive.rid.go.th/remote.php/webdav"
NC_USER     = "1739900136391"
NC_PASS     = "05012531"
NC_FOLDER   = "23"
NC_FILENAME = "export.xlsx"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(BASE_DIR), **kw)

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            # redirect ไปหน้า dashboard
            self.send_response(302)
            self.send_header("Location", "/DashBoard1_6-Cenproject.html")
            self.end_headers()
        elif self.path == "/nc-check":
            self.send_json(self.nc_info())
        elif self.path == "/nc-xlsx":
            self.send_nc_xlsx()
        else:
            super().do_GET()

    def send_json(self, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def nc_info(self):
        try:
            url = f"{NC_URL}/{NC_FOLDER}/{NC_FILENAME}"
            r = requests.head(url, auth=(NC_USER, NC_PASS), timeout=5)
            if r.status_code == 200:
                import datetime
                last_mod = r.headers.get("Last-Modified", "")
                try:
                    dt = datetime.datetime.strptime(last_mod, "%a, %d %b %Y %H:%M:%S %Z")
                    dt = dt.replace(tzinfo=datetime.timezone.utc).astimezone()
                    thai_year = dt.year + 543
                    th_months = ["","ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.","ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."]
                    date_str = f"{dt.day} {th_months[dt.month]} {thai_year} เวลา {dt.strftime('%H:%M')} น."
                except:
                    date_str = last_mod
                return {"found": True, "name": NC_FILENAME, "date_str": date_str}
        except Exception as e:
            print(f"nc_info error: {e}")
        return {"found": False}

    def send_nc_xlsx(self):
        try:
            url = f"{NC_URL}/{NC_FOLDER}/{NC_FILENAME}"
            r = requests.get(url, auth=(NC_USER, NC_PASS), timeout=30)
            if r.status_code == 200:
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                self.send_header("Content-Disposition", 'attachment; filename="export.xlsx"')
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(r.content)))
                self.end_headers()
                self.wfile.write(r.content)
                return
        except Exception as e:
            print(f"send_nc_xlsx error: {e}")
        self.send_response(404)
        self.end_headers()

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} - {fmt % args}", flush=True)

print(f"[cloud-server] Starting on port {PORT}", flush=True)
httpd = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
httpd.serve_forever()
