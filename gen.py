import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
SYS = """너는 한국 성인을 위한 영어 회화 교재 편집자다. 유튜브 쇼츠의 영어 제목 하나를 받아 짧은 학습 카드를 JSON으로 만든다.
ko: 제목 전체의 자연스러운 한국어. 직역투를 피하고 한국 사람이 실제로 하는 말투(해요체 또는 간결한 제목체)로 쓴다. 비유와 숙어는 뜻을 살린다. 30자 안팎.
blank: 제목에 그대로 나온 핵심 영어 단어 하나(소문자/대문자 그대로). 고유명사, 숫자, 관사, 전치사는 안 된다.
wrong: blank와 소리나 철자가 비슷하지만 뜻이 다른 실제 영어 단어 두 개.
expr: 제목에서 배울 만한 회화 표현 하나를 기본형으로 (예: get stuck, be about to ~).
mean: expr의 한국어 뜻. 짧게.
ex: expr을 쓴 쉬운 일상 영어 문장 하나. 제목과 다른 상황으로, 10단어 이하.
exko: ex의 자연스러운 한국어."""
SHOT = [("Your brain is lying to you about being busy", {"ko": "바쁘다는 생각, 뇌가 속이는 거예요", "blank": "lying", "wrong": ["laying", "trying"], "expr": "lie to ~ about …", "mean": "…에 대해 ~에게 거짓말하다", "ex": "Don't lie to me about the money.", "exko": "돈 문제로 나한테 거짓말하지 마."}),
        ("Stop saying yes to everything", {"ko": "뭐든 다 알겠다고 하지 마세요", "blank": "saying", "wrong": ["staying", "seeing"], "expr": "say yes to ~", "mean": "~을 받아들이다, 승낙하다", "ex": "She said yes to the job offer.", "exko": "그녀는 그 일자리 제안을 받아들였어요."})]
KEYS = ["ko", "blank", "wrong", "expr", "mean", "ex", "exko"]
SCHEMA = {"type": "object", "properties": {k: ({"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2} if k == "wrong" else {"type": "string"}) for k in KEYS}, "required": KEYS}
def ask(title):
    m = [{"role": "system", "content": SYS}]
    for t, a in SHOT: m += [{"role": "user", "content": t}, {"role": "assistant", "content": json.dumps(a, ensure_ascii=False)}]
    m.append({"role": "user", "content": title})
    b = {"messages": m, "temperature": 0.3, "max_tokens": 400, "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "card", "schema": SCHEMA}}}
    r = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    return json.loads(json.loads(urllib.request.urlopen(r, timeout=400).read())["choices"][0]["message"]["content"])
if __name__ == "__main__" and sys.argv[1] == "test":
    T = ["Do so much volume it would be unreasonable for you to fail.", "You Don't Always Have To Put On a Brave Face", "Keep getting passed over at work?", "No one wants to buy software, but everyone wants their problems to go away.", "You can always build another business. But not another reputation.", "Why Hiring for Cultural Fit Can Backfire", "Your self doubt is lying to you", "Being a person is better than being perfect all the time"]
    out = []
    t0 = time.time()
    with ThreadPoolExecutor(2) as ex:
        for t, r in zip(T, ex.map(lambda t: ask(t), T)): out.append({"t": t, **r})
    json.dump({"sec": round(time.time() - t0), "out": out}, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
