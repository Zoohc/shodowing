"""오답 보기에 쓸 흔한 영어 낱말 목록(words.txt)을 만든다."""
import json, os, re, subprocess, tempfile
from wordfreq import top_n_list
d = tempfile.mkdtemp(); subprocess.run("npm pack wordlist-english@1.2.1 --silent && tar xzf *.tgz", shell=True, cwd=d, check=True)
D = {w for n in (10, 20, 35) for w in json.load(open(f"{d}/package/english-words-{n}.json"))}
NO = set("mike john james mark frank jack bill rob bob dick harry peter jean chris grant dean gay ass nude".split())
W = [w for w in top_n_list("en", 12000) if re.fullmatch("[a-z]{3,12}", w) and w in D and w not in NO][:6500]
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "words.txt"), "w").write(" ".join(W)); print(len(W))
