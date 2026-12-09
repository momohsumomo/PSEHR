"""無字插畫。中文只放在 HTML，不寫進圖。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def panel_path(content_id: int, index: int) -> Path:
    folder = ROOT / "data" / "panels" / str(content_id)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{index}.svg"


def svg_scene(index: int, hint: str = "") -> str:
    from app.scenes import render
    return render(hint or "", index)


def media_file(content_id: int, index: int) -> Path:
    folder = ROOT / "data" / "panels" / str(content_id)
    png = folder / f"{index}.png"
    if png.is_file():
        return png
    return panel_path(content_id, index)


def write_panels(content_id: int, script: dict) -> None:
    from app.images import remote_png

    for index, panel in enumerate(script.get("panels") or []):
        hint = f"{panel.get('hint') or ''} {panel.get('scene') or ''}"
        png = remote_png(hint)
        if png:
            panel_path(content_id, index).with_suffix(".png").write_bytes(png)
        else:
            panel_path(content_id, index).write_text(svg_scene(index, hint), encoding="utf-8")


def redraw_panel(content_id: int, index: int, hint: str) -> None:
    from app.images import remote_png

    target = panel_path(content_id, index)
    png_path = target.with_suffix(".png")
    png = remote_png(hint)
    if png:
        png_path.write_bytes(png)
        return
    if png_path.is_file():
        png_path.unlink()
    target.write_text(svg_scene(index, hint), encoding="utf-8")
