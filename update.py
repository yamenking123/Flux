import io, json, os, plistlib, re, urllib.request, zipfile

REPO = "zerx-lab/FluxDown"
SUFFIX = "ios-sideload-unsigned.ipa"

def get(url):
    headers = {"User-Agent": "fluxdown-source"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
        return r.read()

def latest():
    for page in range(1, 6):
        for rel in json.loads(get(f"https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}")):
            if rel["draft"] or rel["prerelease"]:
                continue
            for a in rel["assets"]:
                if a["name"].endswith(SUFFIX):
                    return rel, a
    raise SystemExit("No iOS IPA found")

rel, asset = latest()
url = asset["browser_download_url"]
try:
    with open("source.json") as f:
        if json.load(f)["apps"][0]["versions"][0]["downloadURL"] == url:
            raise SystemExit(0)  # nothing new
except FileNotFoundError:
    pass

# Read the real version numbers from the IPA so update detection matches
z = zipfile.ZipFile(io.BytesIO(get(url)))
name = next(n for n in z.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n))
info = plistlib.loads(z.read(name))

app = {
    "name": "FluxDown",
    "bundleIdentifier": info["CFBundleIdentifier"],
    "developerName": "zerx-lab",
    "localizedDescription": "Multi-protocol download manager.",
    "iconURL": f"https://raw.githubusercontent.com/{REPO}/main/assets/logo/fluxdown_logo.png",
    "versions": [{
        "version": info["CFBundleShortVersionString"],
        "buildVersion": info["CFBundleVersion"],
        "date": rel["published_at"],
        "downloadURL": url,
        "size": asset["size"],
        "minOSVersion": info.get("MinimumOSVersion", "17.0"),
    }],
    "appPermissions": {
        "entitlements": [],
        "privacy": {k: v for k, v in info.items() if k.endswith("UsageDescription")},
    },
}
with open("source.json", "w") as f:
    json.dump({"name": "FluxDown (unofficial)", "identifier": "local.fluxdown.source",
               "apps": [app], "news": []}, f, indent=2, ensure_ascii=False)
