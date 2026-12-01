"""三則已審過的關卡。句子固定，避免每次重跑改出不同的醫療說法。"""

from __future__ import annotations

from src.mediedu.schema import DISCLAIMER

_SUFFIX = (
    " Flat clinical illustration, soft daylight, muted teal and sand colors, "
    "no text, no letters, no numbers, no logo, no watermark, no speech bubbles, no captions."
)

# 來源只作對照。候診頁不出現年齡、職業、個案照片。
SOURCES = (
    {
        "id": "flare-stop-skincare",
        "folder": "posts/0212-2023-12-13-保養產品",
        "keyword": "保養",
    },
    {
        "id": "abrasion-not-daily-iodine",
        "folder": "posts/0126-2024-11-16-擦傷的傷口必定要每天優碘消毒上藥膏嗎？",
        "keyword": "優碘",
    },
    {
        "id": "short-steroid-course",
        "folder": "posts/0318-2023-03-25--自以為義的類固醇拒絕往來戶",
        "keyword": "類固醇",
    },
)


def _bubble(speaker: str, text: str, place: str) -> dict:
    return {"speaker": speaker, "text": text, "place": place}


def _panel(art: str, prompt: str, bubbles: list[dict]) -> dict:
    return {"art": art, "imagePrompt": prompt.rstrip() + _SUFFIX, "bubbles": bubbles}


def _question(
    qid: str,
    prompt: str,
    left: str,
    right: str,
    correct: str,
    lamp: str,
    headline: str,
    body: str,
    punchline: str,
) -> dict:
    return {
        "id": qid,
        "prompt": prompt,
        "options": [
            {"id": "a", "text": left, "correct": correct == "a"},
            {"id": "b", "text": right, "correct": correct == "b"},
        ],
        "explain": {
            "lamp": lamp,
            "headline": headline,
            "body": body,
            "punchline": punchline,
        },
    }


def build_lessons() -> list[dict]:
    return [
        _flare(),
        _abrasion(),
        _steroid(),
    ]


def _flare() -> dict:
    return {
        "id": "flare-stop-skincare",
        "title": "臉在發炎，保養品先停",
        "subtitle": "刺、紅、脫皮時先停掉",
        "sourceFolder": SOURCES[0]["folder"],
        "sourceTitle": "保養產品",
        "icd10": ["L24.9"],
        "isPublished": True,
        "sortOrder": 1,
        "summary": "臉紅、刺、脫皮：保養品先停，溫和洗臉。藥由醫師決定。",
        "disclaimer": DISCLAIMER,
        "questions": [
            _question(
                "q1",
                "臉又紅又刺，還在脫皮。今天第一件事？",
                "再敷一片修復面膜",
                "先停掉所有保養品",
                "b",
                "green",
                "表皮受傷，保養品先停",
                "臉又紅又刺、還在脫皮，多半是表皮受損。這時再擦乳液、精華或面膜，常常更刺。"
                "先停掉臉上所有保養品，溫和把臉洗乾淨，讓皮膚修復。"
                "紅和刺退了，再用回原本不會刺的產品。",
                "臉在發炎，罐子先下課。",
            ),
            _question(
                "q2",
                "停掉之後，再買一罐修復精華會更快？",
                "會，越貴越有效",
                "不會，這幾天別加新的",
                "b",
                "yellow",
                "這幾天不要再買新的",
                "門診常看到紅刺是在換了新保養品、做臉或去角質之後才開始。發炎這幾天，新罐子幫不上忙。"
                "要不要用很弱的外用藥，由醫師看過再決定。防曬若會刺，這幾天改戴帽子、少曬。",
                "修復靠停手，不靠再買一罐。",
            ),
        ],
        "comic": {
            "panels": [
                _panel(
                    "bottles-aside",
                    "A calm adult face with even mild cheek redness, skincare bottles pushed to the side of a bathroom counter, lids closed, labels blank.",
                    [_bubble("病人", "再敷一片面膜？", "tl"), _bubble("醫師", "現在敷，是在刺上加刺。", "br")],
                ),
                _panel(
                    "wash-face",
                    "An adult washing their face with a small amount of mild lather at a sink, bottles out of frame, bathroom simple and clean.",
                    [_bubble("醫師", "臉上的產品，先全部停。", "tr")],
                ),
                _panel(
                    "no-new-jar",
                    "A closed plain jar sitting unopened on a shelf, a person turning away from it, face calmer, no brand marks.",
                    [_bubble("病人", "我買罐修復的。", "tl"), _bubble("醫師", "這幾天別再加新的。", "br")],
                ),
                _panel(
                    "hat-shade",
                    "An adult outdoors wearing a simple wide hat, face calm, shade on the cheeks, no product bottles.",
                    [_bubble("醫師", "紅退了，再談要不要恢復。", "bl")],
                ),
            ]
        },
    }


def _abrasion() -> dict:
    return {
        "id": "abrasion-not-daily-iodine",
        "title": "淺擦傷，不必天天優碘",
        "subtitle": "乾淨了就不要天天消毒",
        "sourceFolder": SOURCES[1]["folder"],
        "sourceTitle": "擦傷的傷口必定要每天優碘消毒上藥膏嗎？",
        "icd10": ["T14.0"],
        "isPublished": True,
        "sortOrder": 2,
        "summary": "乾淨的淺擦傷不必天天優碘。藥水濃度交給醫護。發燒或流膿要回診。",
        "disclaimer": DISCLAIMER,
        "questions": [
            _question(
                "q1",
                "淺擦傷已經清乾淨，還要每天擦優碘嗎？",
                "要，天天擦才不留疤",
                "不必，天天擦更刺激",
                "b",
                "green",
                "消毒不是每天的功課",
                "髒的擦傷，第一天清乾淨即可。已經乾淨的淺傷還天天擦優碘，邊緣容易紅、癢，看起來像感染，其實常常是刺激。"
                "沒有證據說天天優碘比較不留疤。紅腫熱痛變重、流膿或發燒，才要盡快回診。",
                "優碘不是每天的安心符。",
            ),
            _question(
                "q2",
                "醫師說的 PP 水，是另一種優碘嗎？",
                "是，只是顏色比較深",
                "不是，是稀釋的過錳酸鉀",
                "b",
                "yellow",
                "PP 水不是優碘",
                "PP 水是稀釋的過錳酸鉀，用來濕敷退紅，不是優碘，也不是拿來天天殺菌。"
                "濃度要醫護配，自己抓藥粉容易太濃、灼傷皮膚。"
                "紅退之後，有些傷口才適合貼人工皮；還在滲水時硬貼，敷料會浮起來。",
                "藥水濃度交給醫護。",
            ),
        ],
        "comic": {
            "panels": [
                _panel(
                    "iodine-aside",
                    "A small clean superficial scrape on a forearm, a brown antiseptic bottle set aside with the cap on, gauze nearby, no blood pool.",
                    [_bubble("病人", "優碘每天擦才安心。", "tl"), _bubble("醫師", "乾淨淺傷，不必天天擦。", "br")],
                ),
                _panel(
                    "pp-cloth",
                    "A clinician's gloved hands holding pale lavender wet gauze near a calm forearm, a small bowl of light purple liquid, bottle unlabeled.",
                    [_bubble("病人", "紫紫的是優碘？", "tl"), _bubble("醫師", "不是，是稀釋的 PP 水。", "br")],
                ),
                _panel(
                    "calm-dressing",
                    "A beige thin dressing on a calm forearm, skin around it quiet, no redness, clinic table simple.",
                    [_bubble("醫師", "紅退了，才考慮人工皮。", "tr")],
                ),
                _panel(
                    "closed-skin",
                    "A forearm with smooth healed skin, a powder packet left unopened and pushed away, hands empty.",
                    [_bubble("病人", "我自己泡可以嗎？", "tl"), _bubble("醫師", "不行，濃度要醫護配。", "br")],
                ),
            ]
        },
    }


def _steroid() -> dict:
    return {
        "id": "short-steroid-course",
        "title": "短天數類固醇不是水牛肩",
        "subtitle": "短期醫囑和長期大量不同",
        "sourceFolder": SOURCES[2]["folder"],
        "sourceTitle": "類固醇迷思",
        "icd10": ["L30.9"],
        "isPublished": True,
        "sortOrder": 3,
        "summary": "醫師開的短天數不是水牛肩。自行長期厚擦、加大面積，才是過量。",
        "disclaimer": DISCLAIMER,
        "questions": [
            _question(
                "q1",
                "「類固醇碰一次就會皮膚萎縮」對嗎？",
                "對，碰一次就傷身",
                "不對，太強太久才會",
                "b",
                "red",
                "這句話把副作用說早了",
                "圓月臉、水牛肩來自長期高劑量的全身性類固醇，不是薄擦幾天，也不是醫師開的短天數口服。"
                "皮膚變薄見於強效藥膏擦太久、擦太大片。「碰一次就完了」缺乏實證。"
                "用不用、用多強，仍由醫師看病灶決定。",
                "怕的是長期猛擦，不是短天數。",
            ),
            _question(
                "q2",
                "濕疹藥膏可以當乳液，天天厚擦全身嗎？",
                "可以，擦越多越保險",
                "不行，薄擦、好了就停",
                "b",
                "green",
                "薄擦，好了就停",
                "外用類固醇是濕疹消炎常用的藥。用法是薄薄一層、擦在病灶，退了就停。"
                "不要當成乳液擦全身，也不要自己換成更強或自行加長。"
                "口服若只開三天，就吃三天，不要自己加，也不要剩一半不吃。",
                "照天數用。不要自創療程。",
            ),
        ],
        "comic": {
            "panels": [
                _panel(
                    "worried-tube",
                    "An adult looking worried at a plain unlabeled ointment tube, holding it away from the body, clinic room quiet.",
                    [_bubble("病人", "類固醇我一口不碰。", "tl"), _bubble("醫師", "你怕的是長期大量。", "br")],
                ),
                _panel(
                    "three-tablets",
                    "A table with three plain white tablets on one side and a large pile of tablets on the other, no labels, no calendar digits.",
                    [_bubble("醫師", "圓月臉不是三天吃出來的。", "tr")],
                ),
                _panel(
                    "thin-layer",
                    "A fingertip spreading a very thin clear layer on a small patch of forearm, the rest of the arm bare, tube almost unused.",
                    [_bubble("病人", "整身厚擦比較快？", "tl"), _bubble("醫師", "薄擦，好了就停。", "br")],
                ),
                _panel(
                    "long-vs-short",
                    "A clinician showing a short row of days as three dots beside a very long row of many dots, no numerals, no letters.",
                    [_bubble("醫師", "照開的天數，不要自己加。", "bl")],
                ),
            ]
        },
    }
