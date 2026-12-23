"""llama.cpp 서버(127.0.0.1:8080)에 제목 하나를 주고 수업 카드를 받는다."""
import json, urllib.request
SYS = """너는 한국 성인을 위한 영어 회화 교재 편집자다. 유튜브 쇼츠의 영어 제목 하나를 받아 짧은 학습 카드를 JSON으로 만든다. 정확함이 가장 중요하다.
en: 제목을 그대로 옮기되 대문자만 보통 문장처럼 고친다. 고유명사와 I는 대문자로 둔다. 단어는 바꾸지 않는다.
ko: 제목 전체의 자연스러운 한국어. 뜻을 빠뜨리거나 바꾸지 않는다. 직역투를 피하고 한국 사람이 실제로 쓰는 말로 쓴다. 비유와 숙어는 뜻을 살린다. 35자 이내.
blank: 제목에 그대로 나온 핵심 영어 단어 하나. 고유명사, 숫자, 관사, 전치사는 안 된다.
expr: 제목에 실제로 나온 표현 중 일상에서 가장 쓸모 있는 것 하나를 사전에 나오는 기본형으로 쓴다. 목적어 자리는 ~로 쓴다. (예: get stuck, be about to ~, turn out to be ~)
mean: expr의 정확한 사전적 뜻을 한국어로 짧게. 제목의 비유나 교훈을 뜻으로 쓰지 않는다.
ex: expr을 문법에 맞게 쓴 쉬운 일상 영어 문장 하나. 제목과 다른 상황으로, 10단어 이하. 원어민이 실제로 할 말이어야 한다.
exko: ex의 자연스러운 한국어. 해요체.
제목이 문장으로 어색하거나, 무슨 뜻인지 확실하지 않거나, 배울 표현이 없거나, 낯선 고유명사를 알아야 이해되면 ok를 false로 한다."""
SHOT = [("Your brain is lying to you about being busy", {"ok": True, "en": "Your brain is lying to you about being busy", "ko": "바쁘다는 생각, 뇌가 속이는 거예요", "blank": "lying", "expr": "lie to ~ about …", "mean": "…에 대해 ~에게 거짓말하다", "ex": "Don't lie to me about the money.", "exko": "돈 문제로 저한테 거짓말하지 마세요."}),
        ("Stop saying yes to everything", {"ok": True, "en": "Stop saying yes to everything", "ko": "뭐든 다 알겠다고 하지 마세요", "blank": "saying", "expr": "say yes to ~", "mean": "~을 받아들이다, 승낙하다", "ex": "She said yes to the job offer.", "exko": "그녀는 그 일자리 제안을 받아들였어요."}),
        ("Why Playing It Safe Will Cost You", {"ok": True, "en": "Why playing it safe will cost you", "ko": "몸을 사리면 오히려 손해 보는 이유", "blank": "cost", "expr": "play it safe", "mean": "안전하게 가다, 몸을 사리다", "ex": "Let's play it safe and leave early.", "exko": "안전하게 일찍 출발해요."}),
        ("Punch Me To The Gods", {"ok": False, "en": "Punch me to the gods", "ko": "", "blank": "", "expr": "", "mean": "", "ex": "", "exko": ""})]
KEYS = ["ok", "en", "ko", "blank", "expr", "mean", "ex", "exko"]
SCHEMA = {"type": "object", "properties": {k: {"type": "boolean" if k == "ok" else "string"} for k in KEYS}, "required": KEYS}
def ask(title, turn=0):
    m = [{"role": "system", "content": SYS}]
    for t, a in SHOT: m += [{"role": "user", "content": t}, {"role": "assistant", "content": json.dumps(a, ensure_ascii=False)}]
    m.append({"role": "user", "content": title})
    b = {"messages": m, "temperature": 0.2 + 0.5 * turn, "max_tokens": 400, "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "card", "schema": SCHEMA}}}
    r = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    return json.loads(json.loads(urllib.request.urlopen(r, timeout=400).read())["choices"][0]["message"]["content"])
