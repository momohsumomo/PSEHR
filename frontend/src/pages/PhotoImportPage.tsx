import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { API_BASE } from "@/config/sandbox";

type Settings = { outputParent: string; lookRoot: string };
type RunResult = {
  photos: number;
  groups: number;
  copiedLook: number;
  copiedBackup: number;
  unmatched: string[];
  unfiled: number;
  folder: string;
};

function rocFolder(iso: string): string {
  const [year, month, day] = iso.split("-");
  if (!year || !month || !day) return "";
  return `${Number(year) - 1911}${month}${day}photo`;
}

function todayIso(): string {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${month}-${day}`;
}

async function readError(res: Response): Promise<string> {
  const text = await res.text();
  try {
    const body = JSON.parse(text) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
  } catch {
    /* plain text */
  }
  return text || `沒有完成（${res.status}）`;
}

/** Edge page for sorting camera photos. The host does the reading and the copy. */
export function PhotoImportPage() {
  const navigate = useNavigate();
  const [day, setDay] = useState(todayIso);
  const [parent, setParent] = useState("");
  const [lookRoot, setLookRoot] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const folderName = useMemo(() => rocFolder(day), [day]);

  useEffect(() => {
    void fetch(`${API_BASE}/photo-import/settings`)
      .then(async (res) => {
        if (!res.ok) throw new Error(await readError(res));
        return res.json() as Promise<Settings>;
      })
      .then((body) => {
        setParent(body.outputParent || "");
        setLookRoot(body.lookRoot || "");
      })
      .catch((err: unknown) => setNote(err instanceof Error ? err.message : "讀不到設定"));
  }, []);

  const saveParent = () => {
    setNote("");
    void fetch(`${API_BASE}/photo-import/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: parent.trim() }),
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(await readError(res));
        setNote("輸出位置已記住。");
      })
      .catch((err: unknown) => setNote(err instanceof Error ? err.message : "沒有記住"));
  };

  const onFiles = (list: FileList | null) => {
    const picked = Array.from(list || []).filter((file) => /^DSC\d{5}\.jpe?g$/i.test(file.name));
    setFiles(picked);
    setNote(picked.length ? `選了 ${picked.length} 張 DSC 照片。` : "這個資料夾裡沒有 DSC00000.JPG 這種照片。");
  };

  const run = () => {
    if (!day || !parent.trim() || !files.length) {
      setNote("要先選日期、輸出位置，再選照片資料夾。");
      return;
    }
    setBusy(true);
    setNote("正在辨識，照片多會久一點。");
    const body = new FormData();
    body.set("day", day);
    files.forEach((file) => body.append("files", file, file.name));
    void fetch(`${API_BASE}/photo-import/run`, { method: "POST", body })
      .then(async (res) => {
        if (!res.ok) throw new Error(await readError(res));
        return res.json() as Promise<RunResult>;
      })
      .then((result) => {
        const missed = result.unmatched.length ? `名單沒有：${result.unmatched.join("、")}。` : "";
        const left = result.unfiled > 0 ? `還有 ${result.unfiled} 張沒有歸進姓名資料夾。` : "";
        const head = result.groups > 0 ? "已歸檔。" : "沒有做出姓名資料夾。";
        setNote(
          `${head}${result.photos} 張，分成 ${result.groups} 位，相片庫 ${result.copiedLook} 張，輸出 ${result.copiedBackup} 張。資料夾 ${result.folder}。${left}${missed}`,
        );
      })
      .catch((err: unknown) => setNote(err instanceof Error ? err.message : "沒有完成"))
      .finally(() => setBusy(false));
  };

  return (
    <div className="mx-auto flex min-h-0 w-full max-w-xl flex-1 flex-col gap-4 bg-white p-8 text-black">
      <h1 className="text-2xl font-semibold text-black">匯入照片</h1>
      <label className="flex flex-col gap-1 text-sm">
        看診日
        <input
          type="date"
          value={day}
          className="rounded border border-black/40 bg-white px-2 py-1 text-black"
          onChange={(event) => setDay(event.target.value)}
        />
      </label>
      <p className="text-sm text-black">依照片順序，用全部病患名單對人。日期只用來命名資料夾 {folderName || "—"}。</p>
      <label className="flex flex-col gap-1 text-sm">
        照片來源
        <input
          type="file"
          multiple
          className="text-sm"
          {...{ webkitdirectory: "", directory: "" }}
          onChange={(event) => onFiles(event.target.files)}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        輸出位置（主機上的資料夾，記一次）
        <input
          value={parent}
          className="rounded border border-black/40 bg-white px-2 py-1 text-black"
          onChange={(event) => setParent(event.target.value)}
        />
      </label>
      <p className="text-sm text-black">相片庫已接好，寫進 {lookRoot || "目前的 LOOK 資料夾"}。</p>
      <div className="flex gap-2">
        <button type="button" className="rounded border border-black/40 px-3 py-2 text-sm text-black" onClick={saveParent}>
          記住位置
        </button>
        <button
          type="button"
          disabled={busy}
          className="rounded bg-[#E7D7A8] px-4 py-2 text-sm font-semibold text-[#1a1408] disabled:opacity-60"
          onClick={run}
        >
          開始匯入
        </button>
        <button type="button" className="rounded border border-black/40 px-3 py-2 text-sm text-black" onClick={() => navigate("/")}>
          回大廳
        </button>
      </div>
      {note ? <p className="text-sm leading-6 text-black">{note}</p> : null}
    </div>
  );
}
