"""用詞與療效邊界。不是醫學會資料庫，也不是律師意見。"""

from __future__ import annotations

DISCLAIMER = (
    "本內容是衛教通則，不是對個人的診斷或處方。"
    "藥物種類、濃度與天數由醫師當次看診決定。"
    "若紅腫快速擴大、發燒、流膿或疼痛明顯變重，請盡快就醫。"
)

# 較長的詞要排前面，避免被短詞先換掉。
RED = (
    ("完全無副作用", "不能寫成完全沒有副作用", "副作用跟用法有關"),
    ("無副作用", "不能寫成沒有副作用", "副作用跟用法有關"),
    ("包治百病", "不能寫成什麼都治得好", "依病情處理"),
    ("藥到病除", "不能保證用了就好", "依病情處理"),
    ("百分之百", "不能寫成百分之百", "不一定"),
    ("100%", "不能寫成百分之百", "不一定"),
    ("全國第一", "不能寫成排名第一", "一種做法"),
    ("獨家療效", "不能寫成只有這裡有效", "一種做法"),
    ("自己調濃度", "濃度不能請民眾自己抓", "濃度由醫師決定"),
    ("自己抓藥", "不能請民眾自己配藥", "由醫師決定"),
    ("不必看醫師", "圖卡不能代替就醫", "必要時仍要就醫"),
    ("不必就醫", "圖卡不能代替就醫", "必要時仍要就醫"),
    ("永久根治", "不能寫成永久根治", "有機會改善"),
    ("保證根治", "不能保證根治", "有機會改善"),
    ("偏方", "偏方不能寫成有效療法", "未證實的做法"),
    ("秘方", "秘方不能寫成有效療法", "未證實的做法"),
    ("根治", "不能寫成根治", "改善"),
    ("保證", "廣告不能保證療效", "常見情況是"),
    ("最有效", "不能寫成最有效", "常被考慮的做法"),
    ("永久", "不能寫成永久有效", "較長時間"),
    ("無痛", "不能保證沒有不適", "不適感因人而異"),
)

YELLOW = (
    ("一定會好", "不要把結果寫成一定", "有機會改善"),
    ("絕對有效", "不要寫成絕對有效", "效果因人而異"),
    ("我的經驗", "個人經驗不要寫成共識", "臨床上常見的做法"),
    ("網友都說", "網友說法不能當依據", "不能只靠轉傳"),
)


def review(text: str) -> dict:
    raw = (text or "").strip()
    hits: list[dict[str, str]] = []
    revised = raw
    for phrase, note, swap in RED:
        if phrase in revised:
            hits.append({"level": "red", "phrase": phrase, "note": note})
            revised = revised.replace(phrase, swap)
    for phrase, note, swap in YELLOW:
        if phrase in revised:
            hits.append({"level": "yellow", "phrase": phrase, "note": note})
            revised = revised.replace(phrase, swap)
    if any(hit["level"] == "red" for hit in hits):
        lamp = "red"
    elif hits:
        lamp = "yellow"
    else:
        lamp = "green"
    return {
        "lamp": lamp,
        "hits": hits,
        "revised": revised or raw,
        "disclaimer": DISCLAIMER,
    }
