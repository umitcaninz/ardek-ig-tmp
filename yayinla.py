# Gunluk Etki Faktoru karuseli: plan.json'da bugunun (Europe/Istanbul) gunu varsa yayinlar.
# Gorseller: gunNNN/01.jpg..10.jpg, aciklama: gunNNN/altyazi.txt. Yayinlanan gun yayinlandi/gunNNN.txt ile isaretlenir.
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

TOK = os.environ["IG_TOKEN"]; UID = os.environ["IG_USER_ID"]
REPO = os.environ.get("GITHUB_REPOSITORY", "umitcaninz/ardek-ig-tmp")
B = "https://graph.facebook.com/v27.0"

def call_raise(method, path, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    r = urllib.request.Request(B + path, data=body, method=method, headers={"Authorization": "Bearer " + TOK})
    return json.load(urllib.request.urlopen(r, timeout=60))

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
# Erken baslayan is (cron 06:40 UTC) tam 10:00:00 Istanbul'u bekler; gec baslarsa hemen yayinlar.
if not zorla:
    hedef = datetime.datetime.utcnow().replace(hour=7, minute=0, second=0, microsecond=0)
    kalan = (hedef - datetime.datetime.utcnow()).total_seconds()
    if 0 < kalan < 3 * 3600:
        print("10:00'a", int(kalan), "sn bekleniyor", flush=True); time.sleep(kalan)
isaret = f"yayinlandi/gun{gun}.txt"
hik_isaret = f"yayinlandi/gun{gun}_hikaye.txt"
klasor = f"gun{gun}"
sha = os.environ.get("GITHUB_SHA", "main")

def hikaye():
    yol = f"{klasor}/hikaye.mp4"
    alan = "video_url"
    if not os.path.exists(yol):
        yol, alan = f"{klasor}/hikaye.jpg", "image_url"
    if os.path.exists(hik_isaret) or not os.path.exists(yol):
        print("hikaye atlandi (yok ya da zaten atilmis)"); return
    url = f"https://raw.githubusercontent.com/{REPO}/{sha}/{yol}"
    veri = {"media_type": "STORIES", alan: url}
    ej = f"{klasor}/hikaye_etiketler.json"
    if os.path.exists(ej):
        veri["user_tags"] = json.dumps([{"username": u} for u in json.load(open(ej))])
    h = None
    for _ in range(3):
        try:
            h = call_raise("POST", f"/{UID}/media", veri)["id"]; break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()
            print("UYARI hikaye etiket reddi:", msg[:300])
            if "user_tags" not in veri: print("HATA hikaye"); sys.exit(1)
            try: kotu = json.loads(msg)["error"]["error_user_msg"].split(":", 1)[1]
            except Exception: kotu = ""
            kotu = {k.strip() for k in kotu.split(",") if k.strip()}
            kalan = [t for t in json.loads(veri["user_tags"]) if t["username"] not in kotu]
            if kotu and kalan and len(kalan) < len(json.loads(veri["user_tags"])):
                veri["user_tags"] = json.dumps(kalan); print("cikarilan:", sorted(kotu))
            else:
                veri.pop("user_tags")
    if not h:
        veri.pop("user_tags", None); h = call("POST", f"/{UID}/media", veri)["id"]
    for _ in range(100):
        s = call("GET", f"/{h}?fields=status_code")["status_code"]
        if s == "FINISHED": break
        if s in ("ERROR", "EXPIRED"): print("HATA hikaye", s); sys.exit(1)
        time.sleep(6)
    else:
        print("HATA hikaye bitmedi"); sys.exit(1)
    p = call("POST", f"/{UID}/media_publish", {"creation_id": h})
    print("HIKAYE YAYINLANDI gun", gun, p["id"])
    open(hik_isaret, "w").write(p["id"] + "\n")

if os.path.exists(isaret):
    print("gun", gun, "zaten yayinlanmis:", open(isaret).read().strip())
    hikaye(); sys.exit(0)
gorseller = sorted(f for f in os.listdir(klasor) if re.fullmatch(r"\d\d\.jpg", f))
if not 2 <= len(gorseller) <= 10:
    print("HATA gorsel sayisi", len(gorseller)); sys.exit(1)
cap = open(f"{klasor}/altyazi.txt", encoding="utf-8").read().strip()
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
hikaye()
