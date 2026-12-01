import { useEffect, useRef, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { PanelArt } from "@/components/mediedu/PanelArt";
import { LAMP_LABEL, lampMark, type PublicLesson } from "@/components/mediedu/types";

const PLACE: Record<string, string> = {
  tl: "left-2 top-2 items-start",
  tr: "right-2 top-2 items-end",
  bl: "left-2 bottom-2 items-start",
  br: "right-2 bottom-2 items-end",
};

const LAMP_BG: Record<string, string> = {
  green: "#1F7A4D",
  yellow: "#8A6410",
  red: "#8E342C",
};

type Phase = "quiz" | "explain" | "done";

export function MedieduPlayer({
  lesson,
  mode,
  compact = false,
  focus,
  onHome,
}: {
  lesson: PublicLesson;
  mode: "kiosk" | "preview" | "card";
  compact?: boolean;
  focus?: { phase: Phase; index: number } | null;
  onHome?: () => void;
}) {
  const [phase, setPhase] = useState<Phase>(mode === "card" ? "done" : "quiz");
  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState("");
  const [left, setLeft] = useState(45);
  const homeRef = useRef(onHome);
  homeRef.current = onHome;

  useEffect(() => {
    setPhase(mode === "card" ? "done" : "quiz");
    setIndex(0);
    setPicked("");
  }, [lesson.id, mode]);

  useEffect(() => {
    if (mode !== "preview" || !focus) return;
    setPhase(focus.phase);
    setIndex(focus.index);
  }, [focus, mode]);

  useEffect(() => {
    if (mode !== "kiosk") return;
    let remain = 45;
    setLeft(45);
    const timer = window.setInterval(() => {
      remain -= 1;
      if (remain <= 0) {
        window.clearInterval(timer);
        homeRef.current?.();
        return;
      }
      setLeft(remain);
    }, 1000);
    const bump = () => {
      remain = 45;
      setLeft(45);
    };
    window.addEventListener("pointerdown", bump, true);
    window.addEventListener("keydown", bump, true);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("pointerdown", bump, true);
      window.removeEventListener("keydown", bump, true);
    };
  }, [mode, lesson.id]);

  const question = lesson.questions[index];
  const titleSize = compact ? "text-xl" : "text-3xl";
  const buttonSize = compact ? "min-h-14 text-lg" : "min-h-24 text-2xl";
  const homeUrl = `${window.location.origin}/mediedu/card/${lesson.id}`;

  const choose = (text: string) => {
    setPicked(text);
    setPhase("explain");
  };

  const next = () => {
    if (index + 1 >= lesson.questions.length) {
      setPhase("done");
      return;
    }
    setIndex(index + 1);
    setPicked("");
    setPhase("quiz");
  };

  return (
    <div
      className="flex h-full min-h-0 flex-col bg-[#F6F3EC] text-[#1C2826]"
      style={{ fontFamily: '"Microsoft JhengHei", "PingFang TC", sans-serif' }}
    >
      <header className="flex shrink-0 items-center gap-3 px-5 py-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold tracking-[0.18em] text-[#0F6E6B]">MEDIEDU</p>
          <h1 className={`truncate font-bold ${compact ? "text-lg" : "text-2xl"}`}>{lesson.title}</h1>
        </div>
        {mode === "preview" ? (
          <div className="ml-auto flex gap-1 text-xs">
            <Jump label={"\u984c\u76ee"} onClick={() => setPhase("quiz")} />
            <Jump label={"\u89e3\u6790"} onClick={() => setPhase("explain")} />
            <Jump label={"\u6f2b\u756b"} onClick={() => setPhase("done")} />
          </div>
        ) : (
          <p className="ml-auto text-sm text-[#5C6B68]">
            {phase === "done" ? "\u901a\u95dc" : `${index + 1} / ${lesson.questions.length}`}
          </p>
        )}
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto px-5 pb-4">
        {phase === "quiz" && question ? (
          <div className="mx-auto flex h-full max-w-3xl flex-col justify-center gap-4 motion-safe:animate-[mediedu-in_280ms_ease-out]">
            <p className={`font-bold leading-snug ${titleSize}`}>{question.prompt}</p>
            <div className="grid gap-3">
              {question.options.map((option) => (
                <button
                  key={option.id}
                  type="button"
                  className={`rounded-2xl border-2 border-[#0F6E6B] bg-white px-5 font-bold shadow-sm transition hover:bg-[#E7F3F1] active:translate-y-px ${buttonSize}`}
                  onClick={() => choose(option.text)}
                >
                  {option.text}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {phase === "explain" && question ? (
          <article className="mx-auto max-w-3xl rounded-3xl bg-[#14202B] p-6 text-[#F4F0E6] shadow-lg motion-safe:animate-[mediedu-in_280ms_ease-out] md:p-8">
            <p
              className="inline-flex rounded-full px-3 py-1 text-sm font-bold text-white"
              style={{ background: LAMP_BG[question.explain.lamp] || "#445" }}
            >
              {lampMark(question.explain.lamp)} {question.explain.lampLabel || LAMP_LABEL[question.explain.lamp]}
            </p>
            <h2 className={`mt-4 font-bold ${compact ? "text-xl" : "text-3xl"}`}>{question.explain.headline}</h2>
            {picked ? (
              <p className="mt-2 text-sm text-white/70">
                {"\u4f60\u525b\u9078\u4e86\u300c"}
                {picked}
                {"\u300d"}
              </p>
            ) : null}
            <p className={`mt-4 leading-relaxed ${compact ? "text-base" : "text-xl"}`}>{question.explain.body}</p>
            <p className={`mt-5 border-t border-white/15 pt-4 font-bold ${compact ? "text-lg" : "text-2xl"}`}>
              {question.explain.punchline}
            </p>
            {mode !== "card" ? (
              <button
                type="button"
                className="mt-6 rounded-2xl bg-[#F4F0E6] px-6 py-3 text-lg font-bold text-[#14202B]"
                onClick={next}
              >
                {index + 1 >= lesson.questions.length ? "\u770b\u56db\u683c\u6f2b\u756b" : "\u4e0b\u4e00\u984c"}
              </button>
            ) : null}
          </article>
        ) : null}

        {phase === "done" ? (
          <div className="mx-auto flex max-w-4xl flex-col gap-4 motion-safe:animate-[mediedu-in_280ms_ease-out]">
            <blockquote className={`font-bold leading-snug ${compact ? "text-lg" : "text-2xl"}`}>
              {lesson.summary}
            </blockquote>
            <div className="grid grid-cols-2 gap-2">
              {lesson.comic.panels.map((panel, panelIndex) => (
                <div key={panelIndex} className="relative aspect-square overflow-hidden rounded-2xl bg-[#F6F1E8]">
                  <PanelArt id={panel.art} />
                  {panel.bubbles.map((bubble, bubbleIndex) => (
                    <div
                      key={bubbleIndex}
                      className={`absolute flex max-w-[78%] flex-col rounded-2xl bg-white/95 px-2.5 py-1.5 shadow ${PLACE[bubble.place] || PLACE.tl}`}
                    >
                      <span className="text-[10px] font-bold text-[#0F6E6B]">{bubble.speaker}</span>
                      <span className={`font-bold leading-snug text-[#1C2826] ${compact ? "text-xs" : "text-sm"}`}>
                        {bubble.text}
                      </span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
            {mode === "kiosk" ? (
              <div className="flex flex-wrap items-center gap-4 rounded-2xl bg-white p-4">
                <QRCodeSVG value={homeUrl} size={compact ? 96 : 148} bgColor="#FFFFFF" fgColor="#14202B" level="M" />
                <div>
                  <p className="text-lg font-bold">{"\u624b\u6a5f\u6383\u9019\u500b\uff0c\u5e36\u56de\u5bb6\u770b"}</p>
                  <p className="mt-1 break-all text-sm text-[#5C6B68]">{homeUrl}</p>
                </div>
              </div>
            ) : null}
            <p className="text-sm leading-relaxed text-[#5C6B68]">{lesson.disclaimer}</p>
          </div>
        ) : null}
      </div>

      <footer className="flex shrink-0 items-center gap-3 px-5 py-3 text-sm text-[#5C6B68]">
        {mode === "kiosk" ? (
          <span>{left <= 15 ? `${left} \u79d2\u5f8c\u56de\u5230\u9996\u9801` : "45 \u79d2\u6c92\u6709\u64cd\u4f5c\u6703\u56de\u5230\u9996\u9801"}</span>
        ) : (
          <span />
        )}
        {onHome ? (
          <button type="button" className="ml-auto rounded-xl border border-[#0F6E6B] px-4 py-2 font-bold text-[#0F6E6B]" onClick={onHome}>
            {"\u56de\u9996\u9801"}
          </button>
        ) : null}
      </footer>
      <style>{`@keyframes mediedu-in { from { opacity: 0; transform: translateY(12px);} to { opacity: 1; transform: none;} }`}</style>
    </div>
  );
}

function Jump({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <button type="button" className="rounded-full border border-[#0F6E6B] px-2 py-1 font-bold text-[#0F6E6B]" onClick={onClick}>
      {label}
    </button>
  );
}
