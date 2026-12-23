"""채널의 새 쇼츠를 찾아 제목 문장을 수업 카드로 만든다. 공개된 목록과 제목만 쓰고, 번역은 이 작업 안에서 도는 공개 모델이 한다."""
import json, os, re, subprocess, sys, time, urllib.request, difflib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(ROOT, "auto")
MIN = float(os.environ.get("MINUTES", "100")); PART = 400; T0 = time.time()
BAD = re.compile(r"trump|biden|kamala|obama|putin|israel|gaza|ukrain|abortion|epstein|link in|\bbio\b|giveaway|sex|orgasm|porn|suicid|abus|kill|murder|dead|death|\bdie[ds]?\b|testosterone|weight|sober|drug|cocaine|alcohol|adpar|sponsor|contracept|ozempic|penis|libido|cancer|rape|\bICE\b|election|republican|democrat|congress|palestin|\bwar\b|obes|calor|fasting|diet|coupon|ticket|\btour\b|episode|\bep\b|part \d|subscribe|podcast|f\*|sh\*t|shit|fuck|bitch|damn|\bass\b|pregnan|dating|naked|gun\b|shoot|terror|racis|nazi", re.I)
FUNC = set("a an the of to in on at for with and or but is are was were be been it its this that you your i my me we our they their he she his her as by from do does did not no so if than then there here what who how why when where which all just can will would could should don't can't isn't".split())
def clean(t):
    if re.search(r"\S\s+@\S+\s+\w", t): return ""
    t = re.sub(r"[#@]\S+", " ", t).replace("’", "'").replace("‘", "'"); t = re.sub(r"[“”\"*_~]", "", t)
    u = re.split(r"\s[|•–—-]\s|\s*\|", t)[0]; t = u if len(u.split()) >= 4 else t
    t = re.sub(r"[^\x20-\x7e]", " ", t); t = re.sub(r"\.{2,}", ".", t)
    return re.sub(r"\s+", " ", t).strip(" -|:;,")
def usable(t):
    w = t.split(); low = [x.lower().strip(".,?!'") for x in w]
    return 4 <= len(w) <= 13 and t[0].isupper() and len(t) <= 78 and not BAD.search(t) and not re.search(r"[$%&/()\[\]:+=]|\d", t) and sum(x in FUNC for x in low) >= 2 and sum(x.isupper() and len(x) > 1 for x in w) <= max(1, len(w) * .7) and len(re.findall(r"[.?!](?=\s)", t)) <= 1
def listing(row):
    cat, h, name = row.split(":", 2)
    r = subprocess.run(["yt-dlp", "--flat-playlist", "--playlist-end", "600", "--print", "%(id)s\t%(title)s", f"https://www.youtube.com/@{h}/shorts"], capture_output=True, text=True)
    o = [(l.split("\t")[0], cat, name, clean(l.split("\t", 1)[1])) for l in r.stdout.splitlines() if "\t" in l]
    print(h, len(o), flush=True); return o
def embeddable(i):
    try: return urllib.request.urlopen("https://www.youtube.com/oembed?format=json&url=https://youtu.be/" + i, timeout=15).status == 200
    except Exception: return False
sys.path.insert(0, HERE)
from card import ask
WORDS = [w for w in open(f"{HERE}/words.txt", encoding="utf-8").read().split() if w not in FUNC and not BAD.search(w)]
RANK = {w: i / len(WORDS) for i, w in enumerate(WORDS)}
stem = lambda w: re.sub(r"(ing|ed|es|s|er|ers|ly|ion|ions|ment|ness)$", "", w).rstrip("e")
def decoys(b, en):
    """빈칸 오답 두 개: 사전에 있는 흔한 낱말 중 철자와 길이가 가장 비슷한 것"""
    b = b.lower(); used = set(re.findall("[a-z']+", en.lower())); tail = re.search(r"(ing|ed|ly|s|er|ion)$", b)
    def score(w):
        return difflib.SequenceMatcher(None, b, w).ratio() + .12 * (w[0] == b[0]) + .12 * (w[-1] == b[-1]) + (.12 if tail and w.endswith(tail[1]) else 0) - .06 * abs(len(w) - len(b)) + .12 * (1 - RANK[w])
    o = []
    for w in sorted((w for w in WORDS if w not in used and stem(w) != stem(b) and not w.startswith(b) and not b.startswith(w) and abs(len(w) - len(b)) < 3), key=score, reverse=True):
        if all(stem(w) != stem(x) for x in o): o.append(w)
        if len(o) == 2: return o
plain = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
def check(t, r):
    if not r["ok"]: return None, "unclear"
    en = r["en"].strip()
    if plain(en) != plain(t): return None, "en"
    m = re.search(r"(?<![A-Za-z'])" + re.escape(r["blank"].strip()) + r"(?![A-Za-z'])", en, re.I)
    if not m or not re.fullmatch(r"[A-Za-z]{3,13}", m[0]) or m[0].lower() in FUNC: return None, "blank"
    b = m[0]; w = decoys(b, en)
    if not w or (b[0].isupper() and m.start()): return None, "blank"
    if b[0].isupper(): w = [x.capitalize() for x in w]
    ko = [r[k].strip() for k in ("ko", "mean", "exko")]
    if any(not re.search("[가-힣]", x) or re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", x) for x in ko) or len(ko[0]) > 48 or re.search("[A-Za-z]{4,}", ko[0]): return None, "ko"
    ex = r["ex"].strip(); x = r["expr"].strip()
    if not 3 <= len(ex.split()) <= 12 or not re.fullmatch(r"[\x20-\x7e…~]+", x) or len(x) > 34: return None, "expr"
    if not {stem(q) for q in re.findall("[a-z]+", x.lower())} & {stem(q) for q in re.findall("[a-z]+", en.lower()) if q not in ("a", "the", "to", "be", "is")}: return None, "expr"
    return [en, ko[0], b, w, x, ko[1], ex, ko[2]], ""
def load(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def dump(p, o): json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
def main():
    os.makedirs(OUT, exist_ok=True); ix = load(f"{OUT}/index.json", {"parts": [], "total": 0}); skip = set(load(f"{OUT}/skip.json", []))
    if ix.get("v") != 2: subprocess.run(f"rm -f {OUT}/*.json", shell=True); ix = {"v": 2, "parts": [], "total": 0}; skip = set()
    done = {l[0] for n in ix["parts"] for l in load(f"{OUT}/{n}.json", [])}; done |= {l.split("|")[0] for l in open(f"{ROOT}/lines.txt", encoding="utf-8")}
    rows = [l.strip() for l in open(f"{HERE}/channels.txt", encoding="utf-8") if l.count(":") >= 2]
    with ThreadPoolExecutor(4) as ex: L = [[v for v in o if v[0] not in done and v[0] not in skip and usable(v[3])] for o in ex.map(listing, rows)]
    q = [v for i in range(max(map(len, L), default=0)) for l in L if i < len(l) for v in [l[i]]]
    print("queue", len(q), "have", len(done), flush=True); n = 0; why = {}
    def git():
        if os.environ.get("CI"): subprocess.run("git add -A auto && (git diff --cached --quiet || (git commit -qm 'Add new lessons' && git pull -q --rebase && git push -q && gh api -X POST repos/$GITHUB_REPOSITORY/pages/builds --silent))", shell=True, cwd=ROOT)
    def one(v):
        if time.time() - T0 > MIN * 60: return v, None, "time"
        if not embeddable(v[0]): return v, None, "embed"
        for k in range(2):
            try: c, e = check(v[3], ask(v[3], k))
            except Exception as x: c, e = None, "model"
            if c or e == "unclear": return v, c, e
        return v, None, e
    last = time.time()
    with ThreadPoolExecutor(2) as ex:
        for v, c, e in ex.map(one, q):
            if e == "time": break
            if not c:
                why[e] = why.get(e, 0) + 1
                if e != "model": skip.add(v[0])
                continue
            if not ix["parts"] or len(cur := load(f"{OUT}/{ix['parts'][-1]}.json", [])) >= PART: ix["parts"].append((ix["parts"] or [0])[-1] + 1); cur = []
            cur.append([v[0], v[1], v[2], *c]); dump(f"{OUT}/{ix['parts'][-1]}.json", cur); ix["total"] = ix.get("total", 0) + 1; ix["updated"] = time.strftime("%Y-%m-%d"); dump(f"{OUT}/index.json", ix); n += 1
            if time.time() - last > 1200 or n == 12: dump(f"{OUT}/skip.json", sorted(skip)); git(); last = time.time()
        ex.shutdown(wait=False, cancel_futures=True)
    dump(f"{OUT}/skip.json", sorted(skip)); git(); print("added", n, "rejected", why, "total", ix.get("total"), round(time.time() - T0), "s")
if __name__ == "__main__": main()
