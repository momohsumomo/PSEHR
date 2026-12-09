import { useEffect, useState } from "react";

export function MedieduStudioFrame({ path, bare }: { path: string; bare?: boolean }) {
  const origin = `http://${window.location.hostname}:5088`;
  const src = origin + path;
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stop = false;
    fetch(origin + "/health", { mode: "no-cors" })
      .then(() => {
        if (!stop) setFailed(false);
      })
      .catch(() => {
        if (!stop) setFailed(true);
      });
    return () => {
      stop = true;
    };
  }, [origin]);

  return (
    <div className="flex h-screen flex-col bg-[#f6f3ec]">
      {bare ? null : (
        <div className="flex items-center justify-between px-4 py-2 text-[14px]">
          <a href="/" className="text-[#3e6b62]">{"\u56de\u5927\u5ef3"}</a>
          <span className="text-[#1c2826]">{"\u885b\u6559\u7ba1\u7406"}</span>
        </div>
      )}
      {failed ? (
        <p className="p-6 text-[16px] text-[#1c2826]">{"\u885b\u6559\u670d\u52d9\u9084\u6c92\u958b\u3002\u8acb\u5728\u4e3b\u6a5f\u91cd\u65b0\u555f\u52d5\u9580\u8a3a\u3002"}</p>
      ) : (
        <iframe title="mediedu" src={src} className="min-h-0 w-full flex-1 border-0" />
      )}
    </div>
  );
}
