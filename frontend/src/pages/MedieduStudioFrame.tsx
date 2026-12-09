import { useEffect, useState } from "react";

export function MedieduStudioFrame({ path, bare }: { path: string; bare?: boolean }) {
  const src = "/mediedu-svc" + path;
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stop = false;
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => ctrl.abort(), 2500);
    fetch("/mediedu-svc/health", { signal: ctrl.signal })
      .then((res) => {
        if (stop) return;
        if (res.ok) setReady(true);
        else setFailed(true);
      })
      .catch(() => {
        if (!stop) setFailed(true);
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      stop = true;
      ctrl.abort();
      window.clearTimeout(timer);
    };
  }, []);

  return (
    <div className="flex h-screen flex-col bg-[#f6f3ec]">
      {bare ? null : (
        <div className="flex items-center justify-between px-4 py-2 text-[14px]">
          <a href="/" className="text-[#3e6b62]">{"\u56de\u5927\u5ef3"}</a>
          <span className="text-[#1c2826]">{"\u5019\u8a3a\u885b\u6559"}</span>
        </div>
      )}
      {failed ? (
        <p className="p-6 text-[16px] text-[#1c2826]">{"\u885b\u6559\u670d\u52d9\u9084\u6c92\u958b\u3002\u8acb\u5728\u4e3b\u6a5f\u91cd\u65b0\u555f\u52d5\u9580\u8a3a\u3002"}</p>
      ) : ready ? (
        <iframe title="mediedu" src={src} className="min-h-0 w-full flex-1 border-0" />
      ) : (
        <p className="p-6 text-[16px] text-[#1c2826]">{"\u6b63\u5728\u6253\u958b\u5019\u8a3a\u885b\u6559\u3002"}</p>
      )}
    </div>
  );
}
