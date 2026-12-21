# Gunluk Etki Faktoru karuseli: plan.json'da bugunun (Europe/Istanbul) gunu varsa yayinlar.
# Gorseller: gunNNN/01.jpg..10.jpg, aciklama: gunNNN/altyazi.txt. Yayinlanan gun yayinlandi/gunNNN.txt ile isaretlenir.
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

TOK = os.environ["IG_TOKEN"]; UID = os.environ["IG_USER_ID"]
REPO = os.environ.get("GITHUB_REPOSITORY", "umitcaninz/ardek-ig-tmp")
B = "https://graph.facebook.com/v27.0"

def call(method, path, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    r = urllib.request.Request(B + path, data=body, method=method, headers={"Authorization": "Bearer " + TOK})
    try:
        return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        print("HATA", path, e.read().decode()[:500]); sys.exit(1)

bugun = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date().isoformat()
zorla = os.environ.get("GUN", "").strip()
plan = json.load(open("plan.json"))
gun = zorla or next((p["gun"] for p in plan if p["tarih"] == bugun), None)
if not gun:
    print("bugun", bugun, "planda yok, cikiliyor"); sys.exit(0)
isaret = f"yayinlandi/gun{gun}.txt"
if os.path.exists(isaret):
    print("gun", gun, "zaten yayinlanmis:", open(isaret).read().strip()); sys.exit(0)
klasor = f"gun{gun}"
gorseller = sorted(f for f in os.listdir(klasor) if f.lower().endswith(".jpg"))
if not 2 <= len(gorseller) <= 10:
    print("HATA gorsel sayisi", len(gorseller)); sys.exit(1)
cap = open(f"{klasor}/altyazi.txt", encoding="utf-8").read().strip()
sha = os.environ.get("GITHUB_SHA", "main")
kids = []
for g in gorseller:
    url = f"https://raw.githubusercontent.com/{REPO}/{sha}/{klasor}/{g}"
    kids.append(call("POST", f"/{UID}/media", {"image_url": url, "is_carousel_item": "true"})["id"])
    print("cocuk", g, kids[-1])
for k in kids:
    for _ in range(40):
        s = call("GET", f"/{k}?fields=status_code")["status_code"]
        if s == "FINISHED": break
        if s in ("ERROR", "EXPIRED"): print("HATA cocuk", k, s); sys.exit(1)
        time.sleep(3)
    else:
        print("HATA cocuk bitmedi", k); sys.exit(1)
c = call("POST", f"/{UID}/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": cap})["id"]
for _ in range(60):
    s = call("GET", f"/{c}?fields=status_code")["status_code"]
    if s == "FINISHED": break
    if s in ("ERROR", "EXPIRED"): print("HATA karusel", s); sys.exit(1)
    time.sleep(5)
else:
    print("HATA karusel bitmedi"); sys.exit(1)
p = call("POST", f"/{UID}/media_publish", {"creation_id": c})
m = call("GET", f"/{p['id']}?fields=permalink,timestamp")
print("YAYINLANDI gun", gun, p["id"], m["permalink"], m["timestamp"])
os.makedirs("yayinlandi", exist_ok=True)
open(isaret, "w").write(f"{p['id']} {m['permalink']} {m['timestamp']}\n")
