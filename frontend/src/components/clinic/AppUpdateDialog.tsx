import { useEffect, useState } from "react";
import { request } from "@/api/clinicApi";

type RollbackChoice = {
  version?: string;
  label?: string;
  stepsBack?: number;
  installed?: boolean;
  canApply?: boolean;
};

type SoftwareStatus = {
  localCommit?: string;
  localVersion?: string;
  remoteCommit?: string;
  remoteVersion?: string;
  updateAvailable?: boolean;
  devTree?: boolean;
  canApply?: boolean;
  rollback?: RollbackChoice[];
  detail?: string;
};

type DrugStatus = {
  running?: boolean;
  status?: string;
  version?: string | null;
  lastSuccessOn?: string;
  notice?: string;
  detail?: string;
  versions?: { version: string; installedAt?: string; active?: boolean }[];
};

/** One short line so staff can tell "nothing new" from "bad file" or "installed". */
function drugOutcome(drug: DrugStatus | null): string {
  if (!drug || drug.running) return "";
  const status = String(drug.status || "");
  if (status === "skipped_no_change") {
    return "\u7d50\u679c\uff1a\u5b98\u65b9\u85e5\u50f9\u8ddf\u73fe\u5728\u4e00\u6a23\uff0c\u6c92\u6709\u65b0\u7248\u8981\u88dd\u3002";
  }
  if (status === "success") {
    return "\u7d50\u679c\uff1a\u5df2\u88dd\u9032\u67e5\u50f9\u3002";
  }
  if (status === "blocked_event") {
    return `\u7d50\u679c\uff1a\u6a94\u6848\u4e0d\u5c0d\uff0c\u6c92\u6709\u5b89\u88dd\u3002${drug.detail ? drug.detail : ""}`;
  }
  if (status === "failed" || status === "interrupted") {
    return `\u7d50\u679c\uff1a${drug.detail || "\u9019\u6b21\u6c92\u6709\u6293\u6210\u3002"}`;
  }
  return "";
}

export function AppUpdateDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [software, setSoftware] = useState<SoftwareStatus | null>(null);
  const [drug, setDrug] = useState<DrugStatus | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState("");

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    let timer = 0;
    setNote("");
    const pullDrug = () => {
      void request<DrugStatus>("/maintenance/drug-pack")
        .then((body) => {
          if (cancelled) return;
          setDrug(body);
          if (body.running) timer = window.setTimeout(pullDrug, 3000);
          else setBusy("");
        })
        .catch((err: unknown) => {
          if (!cancelled) setNote(err instanceof Error ? err.message : "\u8b80\u53d6\u5931\u6557");
        });
    };
    void request<SoftwareStatus>("/maintenance/app-update")
      .then((app) => {
        if (!cancelled) setSoftware(app);
      })
      .catch((err: unknown) => {
        if (!cancelled) setNote(err instanceof Error ? err.message : "\u8b80\u53d6\u5931\u6557");
      });
    pullDrug();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [open]);

  if (!open) return null;

  const drugResult = drugOutcome(drug);

  const applySoftware = (version?: string) => {
    setBusy(version || "software");
    setNote("");
    void request<{ detail?: string; already?: boolean }>("/maintenance/app-update", {
      method: "POST",
      body: JSON.stringify({ version: version || "" }),
    })
      .then((body) => {
        setNote(
          body.already
            ? "\u8edf\u9ad4\u5df2\u662f\u9019\u4e00\u7248\u3002"
            : body.detail || "\u670d\u52d9\u6703\u505c\u4e00\u4e0b\u518d\u8d77\u4f86\u3002\u9019\u500b\u756b\u9762\u6703\u65b7\u7dda\uff0c\u7b49\u7d04\u4e00\u5206\u9418\u518d\u91cd\u65b0\u6574\u7406\u3002",
        );
      })
      .catch((err: unknown) => {
        setNote(err instanceof Error ? err.message : "\u8edf\u9ad4\u66f4\u65b0\u5931\u6557");
      })
      .finally(() => setBusy(""));
  };

  const applyDrug = () => {
    setBusy("drug");
    setNote("");
    const watch = () => {
      window.setTimeout(() => {
        void request<DrugStatus>("/maintenance/drug-pack")
          .then((body) => {
            setDrug(body);
            if (body.running) watch();
            else setBusy("");
          })
          .catch((err: unknown) => {
            setNote(err instanceof Error ? err.message : "\u85e5\u50f9\u66f4\u65b0\u5931\u6557");
            setBusy("");
          });
      }, 3000);
    };
    void request<DrugStatus>("/maintenance/drug-pack", { method: "POST" })
      .then((body) => {
        setDrug(body);
        if (body.running) watch();
        else setBusy("");
      })
      .catch((err: unknown) => {
        setNote(err instanceof Error ? err.message : "\u85e5\u50f9\u66f4\u65b0\u5931\u6557");
        setBusy("");
      });
  };

  const toggleDrug = (version: string, active: boolean) => {
    const ask = active
      ? `\u6062\u5fa9\u4f7f\u7528\u85e5\u50f9 ${version}\uff1f`
      : `\u505c\u7528\u85e5\u50f9 ${version}\uff1f\u67e5\u50f9\u6703\u6539\u7528\u4e0a\u4e00\u7248\uff0c\u4e4b\u5f8c\u53ef\u4ee5\u518d\u6062\u5fa9\u3002`;
    if (!window.confirm(ask)) return;
    setBusy(`drug:${version}`);
    setNote("");
    void request<DrugStatus>("/maintenance/drug-pack/active", {
      method: "POST",
      body: JSON.stringify({ version, active }),
    })
      .then((body) => {
        setDrug(body);
        setNote(body.detail || "");
      })
      .catch((err: unknown) => {
        setNote(err instanceof Error ? err.message : "\u85e5\u50f9\u5207\u63db\u5931\u6557");
      })
      .finally(() => setBusy(""));
  };

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/50" onClick={onClose}>
      <div
        className="w-[min(32rem,92vw)] rounded-lg border border-white/15 bg-[#151c2c] p-4 text-[#E7EEF8] shadow-lg"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-[16px] font-semibold">{"\u66f4\u65b0"}</h3>
          <button type="button" className="px-2 text-[13px] text-[#8EA0BA]" onClick={onClose}>
            {"\u95dc\u9589"}
          </button>
        </div>
        <section className="mb-3 rounded border border-white/10 p-3">
          <div className="text-[15px] font-medium">{"\u7a0b\u5f0f"}</div>
          <p className="mt-2 text-[15px] leading-relaxed text-[#E7EEF8]">
            {software == null
              ? "\u6b63\u5728\u770b\u6709\u6c92\u6709\u65b0\u7248\u672c\u2026"
              : software.devTree
                ? "\u9019\u662f\u958b\u767c\u7528\u7684\u8cc7\u6599\u593e\uff0c\u4e0d\u80fd\u5f9e\u9019\u88e1\u84cb\u904e\u7a0b\u5f0f\u3002"
                : software.updateAvailable
                  ? `\u6709\u65b0\u7248\u672c ${software.remoteVersion || ""}\u3002\u5b89\u88dd\u53ea\u63db\u7a0b\u5f0f\uff0c\u75c5\u6b77\u7559\u5728\u539f\u4f86\u7684\u4f4d\u7f6e\u3002\u756b\u9762\u6703\u65b7\u7d04\u4e00\u5206\u9418\uff0c\u7136\u5f8c\u91cd\u65b0\u6574\u7406\u3002`
                  : `\u76ee\u524d\u662f ${software.localVersion || "\u9019\u4e00\u7248"}\u3002\u6c92\u6709\u8f03\u65b0\u7684\u7a0b\u5f0f\u3002`}
          </p>
          {software?.detail && !software.updateAvailable ? (
            <p className="mt-1 text-[12px] leading-relaxed text-[#A9B8CE]">{software.detail}</p>
          ) : null}
          <button
            type="button"
            disabled={!software?.canApply || !software?.updateAvailable || busy !== ""}
            className="mt-3 w-full rounded bg-[#3e6b62] px-3 py-2 text-[15px] text-white disabled:opacity-40"
            onClick={() => applySoftware()}
          >
            {busy === "software" ? "\u6b63\u5728\u5b89\u88dd\u2026" : "\u5b89\u88dd\u65b0\u7248\u672c"}
          </button>
          {(software?.rollback || []).length > 0 ? (
            <details className="mt-3 border-t border-white/10 pt-2">
              <summary className="cursor-pointer text-[13px] text-[#A9B8CE]">{"\u63db\u56de\u8f03\u65e9\u7684\u7248\u672c"}</summary>
              <p className="mt-2 text-[12px] leading-relaxed text-[#A9B8CE]">
                {"\u75c5\u6b77\u7559\u5728\u539f\u4f86\u7684\u4f4d\u7f6e\u3002"}
              </p>
              {(software?.rollback || []).map((row) => (
                <div key={row.version} className="mt-2 flex items-center justify-between gap-2">
                  <span className="text-[12px] text-[#E7EEF8]">
                    {row.label || ""}
                    {" "}
                    {row.version || ""}
                  </span>
                  {row.installed ? (
                    <span className="text-[12px] text-[#8EA0BA]">{"\u76ee\u524d\u9019\u7248"}</span>
                  ) : (
                    <button
                      type="button"
                      disabled={!row.canApply || busy !== ""}
                      className="rounded border border-[#E7D7A8]/60 px-3 py-1 text-[13px] disabled:opacity-40"
                      onClick={() => applySoftware(row.version)}
                    >
                      {busy === row.version ? "\u4e0b\u8f09\u4e2d\u2026" : "\u56de\u6efe\u5230\u9019\u500b"}
                    </button>
                  )}
                </div>
              ))}
            </details>
          ) : null}
        </section>
        <section className="rounded border border-white/10 p-3">
          <div className="text-[13px] font-medium">{"\u85e5\u50f9"}</div>
          <p className="mt-1 text-[12px] leading-relaxed text-[#A9B8CE]">
            {"\u76ee\u524d "}
            {drug?.version || "\u9084\u6c92\u6709"}
            {drug?.lastSuccessOn ? `\u00b7 \u4e0a\u6b21 ${drug.lastSuccessOn}` : ""}
            {"\u3002\u9019\u53f0\u4e3b\u6a5f\u81ea\u5df1\u5411\u5065\u4fdd\u7f72\u3001\u98df\u85e5\u7f72\u6293\u6574\u4efd\u3002\u6a94\u6848\u4e0d\u5c0d\u5c31\u4e0d\u88dd\uff0c\u820a\u75c5\u6b77\u4ecd\u7528\u5c31\u91ab\u7576\u5929\u7684\u50f9\u683c\u3002"}
          </p>
          {drug?.notice && !drug.running && !drugResult ? <p className="mt-1 text-[12px] leading-relaxed text-[#E7D7A8]">{drug.notice}</p> : null}
          <button
            type="button"
            disabled={busy !== "" || Boolean(drug?.running)}
            className="mt-2 rounded border border-[#E7D7A8]/60 px-3 py-1 text-[13px] disabled:opacity-40"
            onClick={applyDrug}
          >
            {busy === "drug" || drug?.running ? "\u6293\u53d6\u4e2d\u2026" : "\u66f4\u65b0\u85e5\u50f9"}
          </button>
          {busy === "drug" || drug?.running ? (
            <p className="mt-2 text-[13px] leading-relaxed text-[#E7D7A8]">
              {"\u6b63\u5728\u6293\u53d6\u3002\u5b8c\u6210\u5f8c\u6703\u5beb\u660e\u662f\u6c92\u65b0\u7248\u3001\u5df2\u5b89\u88dd\u3001\u9084\u662f\u6a94\u6848\u4e0d\u5c0d\u3002"}
            </p>
          ) : drugResult ? (
            <p className="mt-2 rounded border border-[#E7D7A8]/35 bg-black/20 px-2 py-1.5 text-[13px] leading-relaxed text-[#E7D7A8]">
              {drugResult}
            </p>
          ) : null}
          {(drug?.versions || []).length > 1 ? (
            <div className="mt-3 border-t border-white/10 pt-2">
              <p className="text-[12px] leading-relaxed text-[#A9B8CE]">
                {"\u65b0\u7248\u50f9\u683c\u6709\u932f\u6642\uff0c\u505c\u7528\u9019\u7248\u5c31\u6539\u7528\u4e0a\u4e00\u7248\u3002\u65b0\u958b\u7684\u85e5\u3001\u7533\u5831\u90fd\u7167\u5207\u63db\u5f8c\u7684\u50f9\u3002"}
              </p>
              {(drug?.versions || []).map((row) => (
                <div key={row.version} className="mt-2 flex items-center justify-between gap-2">
                  <span className={`text-[12px] ${row.active ? "text-[#E7EEF8]" : "text-[#8EA0BA] line-through"}`}>
                    {row.version}
                    {row.version === drug?.version ? " \u00b7 \u67e5\u50f9\u7528\u9019\u7248" : ""}
                    {row.active ? "" : " \u00b7 \u5df2\u505c\u7528"}
                  </span>
                  <button
                    type="button"
                    disabled={busy !== "" || Boolean(drug?.running)}
                    className="rounded border border-[#E7D7A8]/60 px-3 py-1 text-[13px] disabled:opacity-40"
                    onClick={() => toggleDrug(row.version, !row.active)}
                  >
                    {busy === `drug:${row.version}`
                      ? "\u5207\u63db\u4e2d\u2026"
                      : row.active
                        ? "\u505c\u7528\u9019\u7248"
                        : "\u6062\u5fa9\u4f7f\u7528"}
                  </button>
                </div>
              ))}
            </div>
          ) : null}
        </section>
        {note ? <p className="mt-3 text-[12px] leading-relaxed text-[#E7D7A8]">{note}</p> : null}
      </div>
    </div>
  );
}
