import re, requests
from bs4 import BeautifulSoup
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (compatible; haze-scraper)"
h = s.get("https://asmc.asean.org/home/", timeout=60).text
i = h.find("Latest Weather and Haze")
print("=== HTML around heading ===\n", h[max(0,i-1500):i+4000])
print("=== inline script lines ===")
for sc in BeautifulSoup(h,"html.parser").find_all("script"):
    if sc.get("src"):
        u = sc["src"]; print("SRC", u)
        if "asmc" in u.lower() and "jquery" not in u.lower():
            body = s.get(u, timeout=60).text
        else: continue
    else: body = sc.string or ""
    L = body.splitlines()
    for n,l in enumerate(L):
        if re.search(r"\.php|datepicker|ajax|regional.?haze|hazemap|haze.?map", l, re.I):
            print("\n".join(x.strip()[:250] for x in L[max(0,n-2):n+6]))
            print("--")
