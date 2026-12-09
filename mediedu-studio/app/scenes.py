"""Panel pictures chosen for the care step. No words are drawn."""

from __future__ import annotations

import re

_KEY = re.compile(r"scene:([a-z0-9-]+)")


def _wrap(inner: str, bg: str = "#F6F1E8") -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="800" viewBox="0 0 640 800">'
        f'<rect width="640" height="800" fill="{bg}"/>{inner}</svg>'
    )


def _face(cx: int, cy: int, mood: str = "calm") -> str:
    cheek = ""
    if mood in {"sting", "spots"}:
        cheek = (
            f'<ellipse cx="{cx - 46}" cy="{cy + 18}" rx="22" ry="12" fill="#E7A598"/>'
            f'<ellipse cx="{cx + 46}" cy="{cy + 18}" rx="22" ry="12" fill="#E7A598"/>'
        )
    spots = ""
    if mood == "spots":
        spots = "".join(
            f'<circle cx="{cx + dx}" cy="{cy + dy}" r="8" fill="#E07A6A"/>'
            for dx, dy in ((-24, -8), (18, 6), (6, 28), (-8, 22))
        )
    mouth = f'<path d="M{cx - 16} {cy + 28}c10 12 26 12 36 0" fill="none" stroke="#A56B5D" stroke-width="4" stroke-linecap="round"/>'
    if mood == "sting":
        mouth = f'<path d="M{cx - 14} {cy + 34}h28" fill="none" stroke="#A56B5D" stroke-width="4" stroke-linecap="round"/>'
    return (
        f'<circle cx="{cx}" cy="{cy}" r="78" fill="#F3D5C4"/>'
        f'<path d="M{cx - 70} {cy - 20}c12-78 130-82 146 4 4 18-16 22-22 12-16-40-96-42-112 2-8 16-22 10-12-18z" fill="#3A332F"/>'
        f'<circle cx="{cx - 24}" cy="{cy}" r="5" fill="#1C2826"/>'
        f'<circle cx="{cx + 24}" cy="{cy}" r="5" fill="#1C2826"/>'
        f"{mouth}{cheek}{spots}"
    )


def _doctor(x: int, y: int) -> str:
    return (
        f'<g transform="translate({x},{y})">'
        '<circle cx="0" cy="0" r="46" fill="#F3D5C4"/>'
        '<path d="M-42 -8c8-48 84-50 90 2" fill="#3A332F"/>'
        '<circle cx="-16" cy="2" r="14" fill="none" stroke="#3D5A73" stroke-width="4"/>'
        '<circle cx="16" cy="2" r="14" fill="none" stroke="#3D5A73" stroke-width="4"/>'
        '<path d="M-2 2h4" stroke="#3D5A73" stroke-width="4"/>'
        '<circle cx="-16" cy="3" r="3" fill="#1C2826"/>'
        '<circle cx="16" cy="3" r="3" fill="#1C2826"/>'
        '<path d="M-36 52c8-20 64-20 74 0v70h-74z" fill="#F7F4EF"/>'
        "</g>"
    )


def _arm(mark: str) -> str:
    base = '<rect x="50" y="340" width="500" height="160" rx="80" fill="#F3D5C4"/>'
    marks = {
        "scrape": '<ellipse cx="330" cy="416" rx="74" ry="30" fill="#E7A598"/><path d="M292 412h70" stroke="#C97B72" stroke-width="6" stroke-linecap="round"/>',
        "clean": '<ellipse cx="330" cy="416" rx="64" ry="24" fill="#F6D7CC"/>',
        "burn": '<ellipse cx="330" cy="412" rx="92" ry="40" fill="#E07A6A"/><ellipse cx="330" cy="412" rx="48" ry="20" fill="#F0B2A4"/>',
        "pigment": '<ellipse cx="330" cy="416" rx="88" ry="36" fill="#C9896A"/>',
        "faint": '<ellipse cx="330" cy="416" rx="70" ry="28" fill="#E3C4A4"/>',
        "graft": '<path d="M270 416h130" stroke="#C9A08A" stroke-width="8" stroke-linecap="round"/>',
        "plaque": '<rect x="250" y="378" width="160" height="76" rx="28" fill="#E0B09A"/>',
        "scratch": '<path d="M270 390l90 48M300 378l70 58M330 372l60 62" fill="none" stroke="#C97B72" stroke-width="5" stroke-linecap="round"/>',
        "red": '<ellipse cx="330" cy="416" rx="80" ry="34" fill="#E07A6A"/>',
    }
    return base + marks.get(mark, "")


def _cloth(cool: bool = False) -> str:
    color = "#C9D7E4" if cool else "#D5CCE8"
    light = "#E4EEF4" if cool else "#E6E0F4"
    return (
        f'<ellipse cx="330" cy="400" rx="108" ry="50" fill="{color}"/>'
        f'<ellipse cx="330" cy="390" rx="72" ry="28" fill="{light}"/>'
    )


def _pad(wet: bool = False) -> str:
    stain = '<ellipse cx="330" cy="408" rx="36" ry="22" fill="#E7C9B0"/>' if wet else ""
    return f'<rect x="236" y="352" width="188" height="112" rx="18" fill="#E7D3A8"/>{stain}'


def _sheet(held: bool = False) -> str:
    if held:
        return '<rect x="430" y="180" width="150" height="110" rx="16" fill="#E7F3F1" stroke="#7FA39A" stroke-width="4" opacity="0.95"/>'
    return '<rect x="248" y="360" width="170" height="100" rx="16" fill="#E7F3F1" stroke="#7FA39A" stroke-width="4" opacity="0.9"/>'


def _bottle(x: int, y: int, kind: str = "brown") -> str:
    body = "#8C5A2A" if kind == "brown" else "#7FA39A"
    cap = "#5C4632" if kind == "brown" else "#3E6B62"
    return (
        f'<rect x="{x}" y="{y}" width="54" height="120" rx="16" fill="{body}"/>'
        f'<rect x="{x + 12}" y="{y - 22}" width="30" height="28" rx="6" fill="{cap}"/>'
    )


def _tube(x: int, y: int) -> str:
    return (
        f'<g transform="translate({x},{y}) rotate(-18)">'
        '<rect x="0" y="10" width="86" height="28" rx="12" fill="#F7F4EF" stroke="#3E6B62" stroke-width="4"/>'
        '<rect x="78" y="14" width="18" height="20" rx="4" fill="#3E6B62"/>'
        "</g>"
    )


def _hand(x: int, y: int) -> str:
    return (
        f'<g transform="translate({x},{y})">'
        '<rect x="-30" y="-28" width="16" height="42" rx="8" fill="#F3D5C4"/>'
        '<rect x="-10" y="-40" width="16" height="52" rx="8" fill="#F3D5C4"/>'
        '<rect x="10" y="-36" width="16" height="48" rx="8" fill="#F3D5C4"/>'
        '<rect x="28" y="-22" width="14" height="36" rx="7" fill="#F3D5C4"/>'
        '<ellipse cx="0" cy="18" rx="40" ry="28" fill="#F3D5C4"/>'
        "</g>"
    )


def _days(x: int, y: int, count: int, filled: int) -> str:
    dots = []
    for index in range(count):
        color = "#3E6B62" if index < filled else "#E4DDD4"
        dots.append(f'<circle cx="{x + index * 28}" cy="{y}" r="8" fill="{color}"/>')
    return "".join(dots)


def _jar(x: int, y: int) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="70" height="78" rx="16" fill="#F7F4EF" stroke="#3E6B62" stroke-width="4"/>'
        f'<rect x="{x + 10}" y="{y - 16}" width="50" height="20" rx="6" fill="#3E6B62"/>'
    )


def arm_story(mark: str, cover: str, side: str, bg: str = "#F6F1E8") -> str:
    parts = [_arm(mark)]
    if cover == "cloth":
        parts.append(_cloth())
    elif cover == "cool":
        parts.append(_cloth(True))
    elif cover == "pad":
        parts.append(_pad())
    elif cover == "wetpad":
        parts.append(_pad(True))
    elif cover == "sheet":
        parts.append(_sheet())
    elif cover == "hold":
        parts.append(_sheet(True))
    elif cover == "dab":
        parts.append('<ellipse cx="330" cy="410" rx="28" ry="14" fill="#F7F4EF" stroke="#7FA39A" stroke-width="3"/>')
    elif cover == "iodine":
        parts.append('<ellipse cx="330" cy="416" rx="70" ry="30" fill="#8C5A2A" opacity="0.55"/>')
    if side == "look":
        parts.append(_face(180, 180, "calm"))
    elif side == "bottle-far":
        parts.append(_bottle(500, 140))
    elif side == "tube":
        parts.append(_tube(460, 150))
    elif side == "tube-hand":
        parts.append(_hand(470, 250))
        parts.append(_tube(430, 180))
    elif side == "hand-away":
        parts.append(_hand(120, 250))
    elif side == "hand-peel":
        parts.append(_hand(470, 300))
    elif side == "scratch":
        parts.append(_hand(300, 300))
    elif side == "pads":
        parts.append('<rect x="470" y="160" width="90" height="16" rx="4" fill="#E7D3A8"/>')
        parts.append('<rect x="482" y="180" width="90" height="16" rx="4" fill="#E4CFA0"/>')
        parts.append('<rect x="494" y="200" width="90" height="16" rx="4" fill="#E7D3A8"/>')
    elif side == "days":
        parts.append(_days(160, 250, 8, 3))
    elif side == "days-full":
        parts.append(_days(160, 250, 8, 8))
    elif side == "doctor":
        parts.append(_doctor(150, 180))
    elif side == "tubes":
        parts.append(_tube(80, 140))
        parts.append(_tube(180, 150))
        parts.append(_tube(40, 190))
        parts.append(_days(80, 260, 10, 10))
    return _wrap("".join(parts), bg)


def face_story(mood: str, extra: str) -> str:
    parts = [_face(320, 340, mood)]
    if extra == "wash":
        parts = [
            '<rect x="160" y="470" width="320" height="36" rx="18" fill="#D5E4EA"/>',
            '<path d="M230 300c-20 40-10 90 8 120" fill="none" stroke="#9EC4D4" stroke-width="8" stroke-linecap="round"/>',
            '<path d="M400 290c24 40 8 96-6 124" fill="none" stroke="#9EC4D4" stroke-width="8" stroke-linecap="round"/>',
            _face(320, 300, "calm"),
            '<circle cx="250" cy="250" r="6" fill="#E3C98A"/>',
            '<circle cx="390" cy="240" r="6" fill="#E3C98A"/>',
        ]
    elif extra == "aside":
        parts.append(_jar(80, 520))
        parts.append(_bottle(180, 500, "teal"))
        parts.append(_tube(40, 470))
    elif extra == "stop":
        parts.append(_jar(70, 600))
        parts.append(_bottle(160, 590, "teal"))
        parts.append(_tube(250, 600))
        parts.append(_jar(360, 610))
    elif extra == "one-jar":
        parts.append(_jar(270, 520))
        parts.append(_bottle(80, 620, "teal"))
    elif extra == "hat":
        parts.append('<ellipse cx="320" cy="268" rx="120" ry="16" fill="#3E6B62"/>')
        parts.append('<path d="M250 268c20-70 120-80 150-8" fill="#3E6B62"/>')
    elif extra == "shoe":
        parts = [
            _face(180, 300, "calm"),
            '<path d="M340 560c30-8 210-6 250 16 8 28-18 42-70 42h-150c-28 0-48-18-30-58z" fill="#8C5A2A"/>',
            '<path d="M360 548c24-46 90-78 150-28" fill="none" stroke="#5C4632" stroke-width="18" stroke-linecap="round"/>',
            '<ellipse cx="400" cy="500" rx="26" ry="16" fill="#E7D7C8"/>',
            '<path d="M390 575h160" stroke="#5C4632" stroke-width="8" stroke-linecap="round"/>',
        ]
    elif extra == "box":
        parts.append('<rect x="400" y="460" width="140" height="90" rx="12" fill="#E7E0D6"/>')
        parts.append('<path d="M400 490h140" stroke="#C4B2A2" stroke-width="8"/>')
    return _wrap("".join(parts), "#F7F1EA")


def lip_story(kind: str) -> str:
    lip = "#E7A598" if kind == "red" else "#E7B7A8"
    cream = '<ellipse cx="320" cy="430" rx="70" ry="16" fill="#F7F4EF" opacity="0.9"/>' if kind == "cream" else ""
    balm = _tube(460, 180) if kind == "dry" else ""
    doctor = _doctor(120, 180) if kind == "doctor" else ""
    redness = '<ellipse cx="430" cy="400" rx="28" ry="20" fill="#E07A6A"/>' if kind == "red" else ""
    inner = (
        f'<path d="M180 390c40-50 90-60 140-20 40 30 20 70-20 78-50 10-110-10-120-58z" fill="{lip}"/>'
        f'<path d="M200 430c40 40 120 46 200 4" fill="none" stroke="#C97B72" stroke-width="8" stroke-linecap="round"/>'
        f"{redness}{cream}{balm}{doctor}"
    )
    return _wrap(inner, "#F8F1EC")


def finger_story(kind: str) -> str:
    fold = {"quiet": "#F0B2A4", "picking": "#E07A6A", "early": "#F3C7B4", "check": "#E7C98A"}.get(kind, "#F0B2A4")
    extra = ""
    if kind == "picking":
        extra = _hand(470, 280)
    if kind == "check":
        extra = _doctor(130, 160)
    inner = (
        '<rect x="250" y="120" width="160" height="560" rx="80" fill="#F3D5C4"/>'
        '<path d="M278 150h104v70c0 28-22 46-52 46s-52-18-52-46z" fill="#F7E6DC"/>'
        f'<ellipse cx="430" cy="250" rx="34" ry="46" fill="{fold}"/>'
        f"{extra}"
    )
    return _wrap(inner, "#F6F1E8")


def foot_story(kind: str) -> str:
    toes = "".join(f'<ellipse cx="{200 + index * 62}" cy="210" rx="28" ry="36" fill="#F3D5C4"/>' for index in range(5))
    sole = '<ellipse cx="320" cy="460" rx="150" ry="220" fill="#F3D5C4"/>'
    extra = ""
    if kind == "thick":
        extra = '<ellipse cx="330" cy="560" rx="100" ry="54" fill="#E3C4A4"/>'
    elif kind == "blisters":
        extra = "".join(
            f'<circle cx="{cx}" cy="{cy}" r="16" fill="#E7F2F8" stroke="#B7D0DC" stroke-width="3"/>'
            for cx, cy in ((270, 400), (340, 460), (300, 530), (380, 390))
        )
    elif kind == "toes":
        extra = '<path d="M430 230l18 30M448 220l22 28" stroke="#C9B59A" stroke-width="6" stroke-linecap="round"/>'
    elif kind == "pair":
        left_toes = "".join(
            f'<ellipse cx="{80 + index * 28}" cy="240" rx="14" ry="18" fill="#F3D5C4"/>' for index in range(5)
        )
        right_toes = "".join(
            f'<ellipse cx="{360 + index * 28}" cy="240" rx="14" ry="18" fill="#F3D5C4"/>' for index in range(5)
        )
        flakes = '<path d="M180 260l10 16M192 252l12 16" stroke="#C9B59A" stroke-width="4" stroke-linecap="round"/>'
        blisters = "".join(
            f'<circle cx="{cx}" cy="{cy}" r="10" fill="#E7F2F8" stroke="#B7D0DC" stroke-width="2"/>'
            for cx, cy in ((400, 420), (450, 470), (410, 520))
        )
        return _wrap(
            left_toes
            + '<ellipse cx="140" cy="470" rx="78" ry="150" fill="#F3D5C4"/>'
            + flakes
            + right_toes
            + '<ellipse cx="430" cy="470" rx="78" ry="150" fill="#F3D5C4"/>'
            + blisters,
            "#F4F1EA",
        )
    elif kind == "inspect":
        extra = _doctor(120, 180)
    elif kind == "back":
        extra = '<ellipse cx="360" cy="500" rx="70" ry="30" fill="#E3C4A4"/>'
    elif kind == "keeping":
        extra = _days(150, 120, 7, 3) + _tube(450, 80)
    elif kind == "course":
        extra = _days(150, 120, 7, 7) + _jar(470, 80)
    return _wrap(toes + sole + extra, "#F3F1EC")


def scalp_story(kind: str) -> str:
    hair = []
    for index, x in enumerate(range(160, 500, 28)):
        hair.append(
            f'<path d="M{x} 180c10 80 8 160-6 240" fill="none" stroke="#3A332F" stroke-width="8" stroke-linecap="round"/>'
        )
    part = '<path d="M320 200v250" stroke="#F3D5C4" stroke-width="28" stroke-linecap="round"/>'
    cream_hair = '<ellipse cx="250" cy="280" rx="36" ry="20" fill="#7FA39A"/>'
    cream_skin = '<ellipse cx="320" cy="320" rx="30" ry="16" fill="#7FA39A"/>'
    ring = '<ellipse cx="320" cy="340" rx="90" ry="70" fill="none" stroke="#E0B09A" stroke-width="16"/>'
    broken = "".join(
        f'<path d="M{x} 300v28" stroke="#3A332F" stroke-width="6" stroke-linecap="round"/>' for x in range(250, 400, 18)
    )
    head = '<ellipse cx="320" cy="380" rx="180" ry="210" fill="#F3D5C4"/>'
    parts = [head]
    if kind == "haircream":
        parts.extend(hair)
        parts.append(cream_hair)
    elif kind == "part":
        parts.append(part)
        parts.extend(hair)
    elif kind == "touch":
        parts.append(part)
        parts.extend(hair)
        parts.append(cream_skin)
    elif kind == "ring":
        parts.extend(hair)
        parts.append(ring)
    elif kind == "surface":
        parts.append(part)
        parts.extend(hair)
        parts.append(ring)
    elif kind == "broken":
        parts.append('<ellipse cx="320" cy="360" rx="80" ry="60" fill="#E7C2B0"/>')
        parts.append(broken)
    elif kind == "check":
        parts.append(part)
        parts.extend(hair)
        parts.append(_hand(140, 300))
    return _wrap("".join(parts), "#EEF2F1")


def nail_story(kind: str) -> str:
    if kind == "side":
        inner = (
            '<rect x="120" y="360" width="400" height="80" rx="30" fill="#F3D5C4"/>'
            '<path d="M160 360h220v-70c0-30 40-50 70-20 20 20 10 90-20 90h-270z" fill="#F7E6DC"/>'
            '<rect x="150" y="300" width="250" height="18" rx="8" fill="#C9896A"/>'
            '<ellipse cx="470" cy="300" rx="30" ry="14" fill="#F7F4EF" stroke="#7FA39A" stroke-width="3"/>'
        )
    elif kind == "tablet":
        inner = (
            '<rect x="250" y="160" width="150" height="420" rx="70" fill="#F3D5C4"/>'
            '<path d="M275 190h100v80c0 24-22 40-50 40s-50-16-50-40z" fill="#E3C4A4"/>'
            '<ellipse cx="160" cy="560" rx="36" ry="22" fill="#F7F4EF" stroke="#3D5A73" stroke-width="4"/>'
        )
    else:
        cream = '<ellipse cx="320" cy="250" rx="40" ry="16" fill="#F7F4EF" stroke="#7FA39A" stroke-width="3"/>'
        hand = _hand(450, 240) if kind == "rub" else ""
        inner = (
            '<rect x="230" y="180" width="180" height="460" rx="90" fill="#F3D5C4"/>'
            '<path d="M260 200h120v90c0 30-26 48-60 48s-60-18-60-48z" fill="#F7E6DC"/>'
            f"{cream}{hand}"
        )
    return _wrap(inner, "#F7F3EE")


def hair_story(kind: str) -> str:
    if kind == "comb":
        inner = (
            _face(250, 280, "calm")
            + '<rect x="400" y="430" width="150" height="18" rx="6" fill="#C4B2A2"/>'
            + "".join(f'<path d="M{420 + index * 16} 448v70" stroke="#3A332F" stroke-width="4"/>' for index in range(8))
        )
    elif kind == "thin":
        inner = (
            '<ellipse cx="320" cy="420" rx="170" ry="190" fill="#F3D5C4"/>'
            + "".join(
                f'<path d="M{180 + index * 36} 260c20 80 10 160 0 220" fill="none" stroke="#3A332F" stroke-width="5"/>'
                for index in range(8)
            )
            + '<ellipse cx="320" cy="300" rx="50" ry="28" fill="#E7C2B0"/>'
        )
    elif kind == "pillow":
        inner = (
            '<rect x="120" y="280" width="400" height="220" rx="40" fill="#F7F4EF"/>'
            + "".join(f'<path d="M{180 + index * 30} 340c10 20 6 40-4 50" stroke="#3A332F" stroke-width="4" fill="none"/>' for index in range(10))
        )
    else:
        inner = _face(320, 360, "calm") + "".join(
            f'<path d="M{200 + index * 30} 250c8 40 4 80-2 100" stroke="#3A332F" stroke-width="6" fill="none"/>' for index in range(9)
        )
    return _wrap(inner, "#F6F3EE")


def mole_story(kind: str) -> str:
    mole = '<ellipse cx="360" cy="430" rx="54" ry="40" fill="#5C4632"/>'
    flat = '<ellipse cx="360" cy="430" rx="18" ry="12" fill="#C4B2A2"/>' if kind == "flat" else ""
    who = _doctor(140, 200) if kind == "look" else ""
    if kind == "lamp":
        who = '<circle cx="160" cy="150" r="34" fill="#F7F1DE" stroke="#E3C98A" stroke-width="8"/>'
    skin = _arm("clean")
    return _wrap(skin + (flat or mole) + who, "#F6F1E8")


def scar_story(kind: str) -> str:
    if kind == "high":
        bump = '<ellipse cx="330" cy="390" rx="70" ry="48" fill="#E7B7A8"/>'
    elif kind == "press":
        bump = '<ellipse cx="330" cy="430" rx="80" ry="16" fill="#E7B7A8"/>' + '<rect x="230" y="360" width="200" height="36" rx="12" fill="#E7F3F1" opacity="0.9"/>'
    else:
        bump = '<ellipse cx="330" cy="410" rx="76" ry="28" fill="#E7B7A8"/>'
    who = _doctor(140, 180) if kind == "show" else ""
    return _wrap(_arm("clean") + bump + who, "#F7F2EC")


def zoster_story(kind: str) -> str:
    torso = '<rect x="170" y="180" width="300" height="460" rx="80" fill="#F3D5C4"/>'
    bumps = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="12" fill="#E07A6A"/>'
        for cx, cy in ((250, 300), (270, 340), (250, 380), (275, 420), (255, 460))
    )
    extra = ""
    if kind == "wait":
        extra = '<circle cx="500" cy="180" r="48" fill="none" stroke="#C4B2A2" stroke-width="8"/><path d="M500 180v-24M500 180l16 18" stroke="#8C5A2A" stroke-width="6" stroke-linecap="round"/>'
    elif kind == "early":
        extra = _doctor(110, 200)
    return _wrap(torso + bumps + extra, "#F6F1EC")


def door_story() -> str:
    return _wrap(
        '<rect x="360" y="140" width="200" height="460" rx="12" fill="#C4B2A2"/>'
        '<rect x="380" y="160" width="160" height="420" rx="8" fill="#F7F1DE"/>'
        '<circle cx="500" cy="380" r="8" fill="#E3C98A"/>'
        + _face(180, 420, "calm"),
        "#E7EFEA",
    )


def _bind(fn, *args):
    return lambda: fn(*args)


SCENES = {
    "look-scrape": _bind(arm_story, "scrape", "none", "look"),
    "wet-cloth": _bind(arm_story, "scrape", "cloth", "none"),
    "leave-dressing": _bind(arm_story, "clean", "pad", "hand-away"),
    "iodine-aside": _bind(arm_story, "clean", "none", "bottle-far"),
    "burn-mark": _bind(arm_story, "pigment", "none", "none"),
    "wait-days": _bind(arm_story, "faint", "none", "days"),
    "mark-remains": _bind(arm_story, "pigment", "none", "none", "#F3EBE3"),
    "not-gone": _bind(arm_story, "faint", "none", "look"),
    "lip-balm-aside": _bind(lip_story, "dry"),
    "lip-red": _bind(lip_story, "red"),
    "lip-cream": _bind(lip_story, "cream"),
    "show-lip": _bind(lip_story, "doctor"),
    "zoster-band": _bind(zoster_story, "band"),
    "dont-wait": _bind(zoster_story, "wait"),
    "early-zoster": _bind(zoster_story, "early"),
    "clinic-door": door_story,
    "thick-sole": _bind(foot_story, "thick"),
    "sole-blisters": _bind(foot_story, "blisters"),
    "two-feet": _bind(foot_story, "pair"),
    "inspect-foot": _bind(foot_story, "inspect"),
    "cream-on-hair": _bind(scalp_story, "haircream"),
    "part-hair": _bind(scalp_story, "part"),
    "cream-on-scalp": _bind(scalp_story, "touch"),
    "scalp-touch": _bind(scalp_story, "check"),
    "nail-quiet": _bind(finger_story, "quiet"),
    "nail-picking": _bind(finger_story, "picking"),
    "nail-early": _bind(finger_story, "early"),
    "nail-check": _bind(finger_story, "check"),
    "hand-away": _bind(arm_story, "plaque", "none", "hand-away"),
    "scratch-marks": _bind(arm_story, "scratch", "none", "scratch"),
    "thick-patch": _bind(arm_story, "plaque", "none", "none"),
    "ointment-rest": _bind(arm_story, "plaque", "dab", "hand-away"),
    "spots-return": _bind(face_story, "spots", "none"),
    "stop-start": _bind(arm_story, "clean", "none", "days"),
    "keep-care": _bind(face_story, "calm", "one-jar"),
    "tube-away": _bind(face_story, "calm", "box"),
    "burn-cover": _bind(arm_story, "burn", "sheet", "bottle-far"),
    "rip-dressing": _bind(arm_story, "red", "pad", "hand-peel"),
    "cool-burn": _bind(arm_story, "red", "cool", "none"),
    "wet-change": _bind(arm_story, "burn", "wetpad", "none"),
    "toe-scale": _bind(foot_story, "toes"),
    "keep-cream": _bind(foot_story, "keeping"),
    "scale-returns": _bind(foot_story, "back"),
    "course-done": _bind(foot_story, "course"),
    "cream-on-nail": _bind(nail_story, "top"),
    "nail-barrier": _bind(nail_story, "side"),
    "tablet-nail": _bind(nail_story, "tablet"),
    "surface-only": _bind(nail_story, "rub"),
    "comb-full": _bind(hair_story, "comb"),
    "slow-thin": _bind(hair_story, "thin"),
    "pillow-shed": _bind(hair_story, "pillow"),
    "not-bald": _bind(hair_story, "full"),
    "mole-noknife": _bind(mole_story, "whole"),
    "mole-flat": _bind(mole_story, "flat"),
    "mole-look": _bind(mole_story, "look"),
    "mole-assess": _bind(mole_story, "lamp"),
    "hold-sheet": _bind(arm_story, "red", "hold", "none"),
    "cool-wet": _bind(arm_story, "red", "cool", "none"),
    "sheet-on-dry": _bind(arm_story, "clean", "sheet", "none"),
    "sheet-not-tube": _bind(arm_story, "clean", "sheet", "bottle-far"),
    "graft-aside": _bind(arm_story, "graft", "none", "bottle-far"),
    "iodine-red": _bind(arm_story, "red", "iodine", "none"),
    "small-dab": _bind(arm_story, "graft", "dab", "none"),
    "leave-closed": _bind(arm_story, "graft", "pad", "hand-away"),
    "scratch-eczema": _bind(arm_story, "plaque", "none", "scratch"),
    "sheet-blocks": _bind(arm_story, "plaque", "sheet", "hand-away"),
    "moist-stay": _bind(arm_story, "plaque", "wetpad", "none"),
    "dont-peel": _bind(arm_story, "plaque", "wetpad", "hand-away"),
    "ring-intact": _bind(scalp_story, "ring"),
    "broken-hairs": _bind(scalp_story, "broken"),
    "ring-surface": _bind(scalp_story, "surface"),
    "check-hairs": _bind(scalp_story, "check"),
    "scar-stays": _bind(scar_story, "stay"),
    "press-early": _bind(scar_story, "press"),
    "scar-high": _bind(scar_story, "high"),
    "show-scar": _bind(scar_story, "show"),
    "rinse-scrape": _bind(arm_story, "scrape", "cool", "none"),
    "clean-aside": _bind(arm_story, "clean", "none", "bottle-far"),
    "repeat-peel": _bind(arm_story, "scrape", "none", "pads"),
    "still-pad": _bind(arm_story, "clean", "pad", "hand-away"),
    "tube-calm": _bind(face_story, "calm", "one-jar"),
    "too-long": _bind(arm_story, "clean", "none", "tubes"),
    "thin-smear": _bind(arm_story, "clean", "dab", "tube"),
    "use-tube": _bind(arm_story, "clean", "dab", "tube-hand"),
    "face-not-shoe": _bind(face_story, "calm", "shoe"),
    "wash-face": _bind(face_story, "calm", "wash"),
    "stop-all": _bind(face_story, "sting", "stop"),
    "old-jar": _bind(face_story, "calm", "one-jar"),
    "hat-shade": _bind(face_story, "calm", "hat"),
}


def resolve(hint: str, index: int = 0) -> str:
    found = _KEY.search(hint or "")
    if found and found.group(1) in SCENES:
        return found.group(1)
    low = (hint or "").lower()
    rules = (
        (("wet cloth", "purple"), "wet-cloth"),
        (("antiseptic", "iodine"), "iodine-aside"),
        (("washing", "sink"), "wash-face"),
        (("bottles pushed", "pushed aside"), "stop-all"),
        (("hat", "shade", "sun", "sunscreen"), "hat-shade"),
        (("scalp", "hair part"), "part-hair"),
        (("nail",), "nail-quiet"),
        (("blister",), "sole-blisters"),
        (("tablet",), "tablet-nail"),
    )
    for words, key in rules:
        if any(word in low for word in words):
            return key
    fallback = ("look-scrape", "iodine-aside", "wet-cloth", "clinic-door")
    return fallback[index % 4]


def render(hint: str, index: int = 0) -> str:
    key = resolve(hint, index)
    svg = SCENES[key]()
    if "<text" in svg.lower() or "<script" in svg.lower():
        raise RuntimeError(key)
    return svg
