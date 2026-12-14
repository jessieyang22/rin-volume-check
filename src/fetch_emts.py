"""Pull the public EPA EMTS (RFS) tables behind epa.gov's RIN dashboards.

The EPA pages under /fuels-registration-reporting-and-compliance-help/ embed a
public Qlik Sense app (edap.epa.gov/public). Opening that page gives an
anonymous session, the same one any browser gets. This script opens the app's
engine over a websocket with that anonymous session and reads each table with
GetTableData. No login, no key.
"""
import csv
import json
import pathlib
import sys

import certifi
import requests
import websocket

APP = "73b2b6a5-70c6-4820-b3fa-186ac094f10d"
SHEET = "724a8750-42eb-4cdf-8018-c3f1c3c53779"  # "RINs Generated" sheet
RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"

# Column names for each table, in the order GetTableData returns values.
TABLES = {
    "Generation_Summary": ["producer_type", "rin_year", "production_month", "d_code", "fuel_category",
                           "rins", "volume_gal", "d_code_txt", "key"],
    "Feedstock_Summary": ["d_code", "fuel_category", "rin_year", "production_month", "feedstock",
                          "rins", "d_code_txt", "key"],
    "Total Available": ["rin_year", "fuel", "assignment", "total_generated", "total_retired",
                        "total_locked", "total_unlocked", "d_code_txt", "key"],
    "Retire": ["rin_year", "d_code", "fuel", "reason_code", "reason", "compliance_level", "rins",
               "d_code_txt", "key"],
    "Separate": ["rin_year", "d_code", "fuel", "reason_code", "reason", "rins", "d_code_txt", "key"],
}


class Engine:
    def __init__(self):
        s = requests.Session()
        s.headers["User-Agent"] = "Mozilla/5.0 (rin-volume-check)"
        s.get(f"https://edap.epa.gov/public/single/?appid={APP}&sheet={SHEET}", timeout=60)
        cookie = "; ".join(f"{k}={v}" for k, v in s.cookies.get_dict().items())
        self.ws = websocket.create_connection(
            f"wss://edap.epa.gov/public/app/{APP}",
            header=["Origin: https://edap.epa.gov", "User-Agent: Mozilla/5.0", "Cookie: " + cookie],
            timeout=300, sslopt={"ca_certs": certifi.where()})
        self.ws.recv()  # OnAuthenticationInformation (anonymous)
        self.i = 0
        self.doc = self.call("OpenDoc", -1, [APP])["result"]["qReturn"]["qHandle"]

    def call(self, method, handle, params):
        self.i += 1
        self.ws.send(json.dumps({"jsonrpc": "2.0", "id": self.i, "method": method,
                                 "handle": handle, "params": params}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.i:
                if "error" in r:
                    raise RuntimeError(r["error"])
                return r

    def table(self, name, page=5000):
        rows, off = [], 0
        while True:
            data = self.call("GetTableData", self.doc, [off, page, False, name])["result"]["qData"]
            for row in data:
                rows.append(["" if v.get("qIsNull") else v.get("qText", "") for v in row["qValue"]])
            off += len(data)
            if len(data) < page:
                return rows


def main(names=None):
    RAW.mkdir(parents=True, exist_ok=True)
    eng = Engine()
    for name in names or TABLES:
        rows = eng.table(name)
        cols = TABLES[name]
        assert all(len(r) == len(cols) for r in rows), f"{name}: column count changed"
        out = RAW / (name.replace(" ", "_") + ".csv")
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"{name}: {len(rows)} rows -> {out.name}")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
