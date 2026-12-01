import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchAdminLessons, saveAdminLesson } from "@/api/medieduApi";
import { MedieduPlayer } from "@/components/mediedu/MedieduPlayer";
import { LAMP_LABEL, lampMark, type AdminLesson, type PublicLesson } from "@/components/mediedu/types";
import { useEscLayer } from "@/hooks/useEscLayer";

type Focus = { phase: "quiz" | "explain" | "done"; index: number };

const field =
  "w-full rounded-lg border border-[#D5D0C6] bg-white px-3 py-2 text-base text-[#1C2826] outline-none focus:border-[#0F6E6B]";

export function MedieduAdminPage() {
  const navigate = useNavigate();
  const [rows, setRows] = useState<AdminLesson[]>([]);
  const [current, setCurrent] = useState<AdminLesson | null>(null);
  const [icdText, setIcdText] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [focus, setFocus] = useState<Focus | null>(null);

  useEscLayer([{ open: true, close: () => navigate("/") }]);

  const load = () => {
    fetchAdminLessons()
      .then((list) => {
        setRows(list);
        setCurrent((prev) => {
          const next = list.find((item) => item.id === prev?.id) || list[0] || null;
          setIcdText((next?.icd10 || []).join(", "));
          return next;
        });
        setNotice(list.length ? `\u5df2\u8f09\u5165 ${list.length} \u95dc` : "\u9084\u6c92\u6709\u95dc\u5361");
      })
      .catch(() => setNotice("\u9023\u4e0d\u5230\u4e3b\u6a5f\u3002\u8acb\u78ba\u8a8d\u9580\u8a3a\u7cfb\u7d71\u5df2\u958b\u555f\u3002"));
  };

  useEffect(() => {
    load();
  }, []);

  const pick = (lesson: AdminLesson) => {
    setCurrent(lesson);
    setIcdText((lesson.icd10 || []).join(", "));
    setFocus({ phase: "quiz", index: 0 });
  };

  const patch = (partial: Partial<AdminLesson>) => {
    setCurrent((prev) => (prev ? { ...prev, ...partial } : prev));
  };

  const patchQuestion = (index: number, partial: Partial<AdminLesson["questions"][number]>) => {
    if (!current) return;
    const questions = current.questions.map((question, qi) => (qi === index ? { ...question, ...partial } : question));
    patch({ questions });
  };

  const patchOption = (qi: number, oi: number, text: string) => {
    if (!current) return;
    const questions = current.questions.map((question, index) => {
      if (index !== qi) return question;
      return {
        ...question,
        options: question.options.map((option, optionIndex) => (optionIndex === oi ? { ...option, text } : option)),
      };
    });
    patch({ questions });
  };

  const setCorrect = (qi: number, optionId: string) => {
    if (!current) return;
    const questions = current.questions.map((question, index) => {
      if (index !== qi) return question;
      return {
        ...question,
        options: question.options.map((option) => ({ ...option, correct: option.id === optionId })),
      };
    });
    patch({ questions });
  };

  const patchBubble = (pi: number, bi: number, text: string) => {
    if (!current) return;
    const panels = current.comic.panels.map((panel, index) => {
      if (index !== pi) return panel;
      return {
        ...panel,
        bubbles: panel.bubbles.map((bubble, bubbleIndex) => (bubbleIndex === bi ? { ...bubble, text } : bubble)),
      };
    });
    patch({ comic: { panels } });
  };

  const save = async () => {
    if (!current) return;
    setBusy(true);
    setNotice("");
    const icd10 = icdText
      .split(/[,\uFF0C\s]+/)
      .map((item) => item.trim().toUpperCase())
      .filter(Boolean);
    try {
      const saved = await saveAdminLesson(current.id, { ...current, icd10 });
      setRows((prev) => prev.map((item) => (item.id === saved.id ? saved : item)));
      setCurrent(saved);
      setIcdText((saved.icd10 || []).join(", "));
      setNotice(saved.isPublished ? "\u5df2\u5132\u5b58\uff0c\u5019\u8a3a\u5e73\u677f\u770b\u5f97\u5230\u3002" : "\u5df2\u5132\u5b58\u3002\u5c1a\u672a\u767c\u4f48\u3002");
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "\u5132\u5b58\u5931\u6557");
    } finally {
      setBusy(false);
    }
  };

  const preview = current ? toPreview(current) : null;

  return (
    <div
      className="flex min-h-0 flex-1 bg-[#F6F3EC] text-[#1C2826]"
      style={{ fontFamily: '"Microsoft JhengHei", "PingFang TC", sans-serif' }}
    >
      <aside className="flex w-72 shrink-0 flex-col border-r border-[#E4DED2] bg-white">
        <div className="border-b border-[#E4DED2] px-4 py-3">
          <p className="text-xs font-semibold tracking-[0.16em] text-[#0F6E6B]">MEDIEDU</p>
          <h1 className="text-lg font-bold">{"\u885b\u6559\u7ba1\u7406"}</h1>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto">
          {rows.map((row) => (
            <button
              key={row.id}
              type="button"
              className={`block w-full border-b border-[#F0EBE3] px-4 py-3 text-left ${current?.id === row.id ? "bg-[#E7F3F1]" : "hover:bg-[#F6F3EC]"}`}
              onClick={() => pick(row)}
            >
              <span className="text-xs font-bold text-[#0F6E6B]">
                {lampMark(row.lamp)} {row.isPublished ? "\u5df2\u767c\u4f48" : "\u8349\u7a3f"}
              </span>
              <span className="mt-1 block font-bold">{row.title}</span>
            </button>
          ))}
        </div>
        <button type="button" className="border-t border-[#E4DED2] px-4 py-3 text-left text-sm" onClick={() => navigate("/")}>
          {"Esc \u56de\u5927\u5ef3"}
        </button>
      </aside>

      <section className="min-w-0 flex-1 overflow-y-auto px-5 py-4">
        <p className="mb-3 text-sm text-[#5C6B68]">{notice}</p>
        {current ? (
          <div className="mx-auto flex max-w-xl flex-col gap-4">
            <p className="text-sm text-[#5C6B68]">
              {"\u4f86\u6e90\uff1a"}
              {current.sourceTitle || current.id}
              {"\u3002\u500b\u6848\u5e74\u9f61\u8207\u8077\u696d\u4e0d\u9032\u5019\u8a3a\u9801\u3002"}
            </p>
            <label className="block text-sm font-bold">
              {"\u6a19\u984c"}
              <input className={field} value={current.title} onChange={(ev) => patch({ title: ev.target.value })} onFocus={() => setFocus({ phase: "quiz", index: 0 })} />
            </label>
            <label className="block text-sm font-bold">
              {"\u526f\u6a19"}
              <input className={field} value={current.subtitle} onChange={(ev) => patch({ subtitle: ev.target.value })} />
            </label>
            {current.questions.map((question, qi) => (
              <fieldset key={question.id} className="rounded-2xl border border-[#E4DED2] bg-white p-3">
                <legend className="px-1 text-sm font-bold">
                  {"\u7b2c"} {qi + 1} {"\u984c"}
                </legend>
                <textarea className={`${field} mt-2`} rows={2} value={question.prompt} onChange={(ev) => patchQuestion(qi, { prompt: ev.target.value })} onFocus={() => setFocus({ phase: "quiz", index: qi })} />
                {question.options.map((option, oi) => (
                  <div key={option.id} className="mt-2 flex items-center gap-2">
                    <input type="radio" name={`correct-${question.id}`} checked={option.correct} onChange={() => setCorrect(qi, option.id)} />
                    <input className={field} value={option.text} onChange={(ev) => patchOption(qi, oi, ev.target.value)} onFocus={() => setFocus({ phase: "quiz", index: qi })} />
                  </div>
                ))}
                <p className="mt-2 text-xs text-[#5C6B68]">{"\u9ede\u9078\u5713\u9ede\uff0c\u6a19\u51fa\u6b63\u78ba\u9078\u9805\u3002"}</p>
                <label className="mt-2 block text-sm font-bold">
                  {"\u71c8\u865f"}
                  <select
                    className={field}
                    value={question.explain.lamp}
                    onChange={(ev) => patchQuestion(qi, { explain: { ...question.explain, lamp: ev.target.value } })}
                    onFocus={() => setFocus({ phase: "explain", index: qi })}
                  >
                    <option value="green">{LAMP_LABEL.green}</option>
                    <option value="yellow">{LAMP_LABEL.yellow}</option>
                    <option value="red">{LAMP_LABEL.red}</option>
                  </select>
                </label>
                <label className="mt-2 block text-sm font-bold">
                  {"\u89e3\u6790\u6a19\u984c"}
                  <input className={field} value={question.explain.headline} onChange={(ev) => patchQuestion(qi, { explain: { ...question.explain, headline: ev.target.value } })} onFocus={() => setFocus({ phase: "explain", index: qi })} />
                </label>
                <label className="mt-2 block text-sm font-bold">
                  {"\u89e3\u6790"}
                  <textarea className={field} rows={4} value={question.explain.body} onChange={(ev) => patchQuestion(qi, { explain: { ...question.explain, body: ev.target.value } })} onFocus={() => setFocus({ phase: "explain", index: qi })} />
                </label>
                <label className="mt-2 block text-sm font-bold">
                  {"\u91d1\u53e5"}
                  <input className={field} value={question.explain.punchline} onChange={(ev) => patchQuestion(qi, { explain: { ...question.explain, punchline: ev.target.value } })} onFocus={() => setFocus({ phase: "explain", index: qi })} />
                </label>
              </fieldset>
            ))}
            <fieldset className="rounded-2xl border border-[#E4DED2] bg-white p-3">
              <legend className="px-1 text-sm font-bold">{"\u56db\u683c\u6f2b\u756b\u5c0d\u767d"}</legend>
              <p className="text-xs text-[#5C6B68]">{"\u4e2d\u6587\u53ea\u653e\u5c0d\u8a71\u6846\u3002\u5716\u672c\u8eab\u4e0d\u653e\u5b57\u3002"}</p>
              {current.comic.panels.map((panel, pi) => (
                <div key={pi} className="mt-3">
                  <p className="text-sm font-bold">
                    {"\u7b2c"} {pi + 1} {"\u683c"}
                  </p>
                  {panel.bubbles.map((bubble, bi) => (
                    <label key={bi} className="mt-1 block text-xs">
                      {bubble.speaker}
                      <input className={field} value={bubble.text} onChange={(ev) => patchBubble(pi, bi, ev.target.value)} onFocus={() => setFocus({ phase: "done", index: 0 })} />
                    </label>
                  ))}
                </div>
              ))}
            </fieldset>
            <label className="block text-sm font-bold">
              {"\u9662\u9577\u7e3d\u7d50"}
              <textarea className={field} rows={2} value={current.summary} onChange={(ev) => patch({ summary: ev.target.value })} onFocus={() => setFocus({ phase: "done", index: 0 })} />
            </label>
            <label className="block text-sm font-bold">
              {"\u8a3a\u65b7\u78bc ICD-10\uff08\u9810\u7559\uff0c\u7528\u9017\u865f\u5206\u958b\uff09"}
              <input className={field} value={icdText} onChange={(ev) => setIcdText(ev.target.value)} placeholder="L24.9, L30.9" />
            </label>
            <label className="flex items-center gap-2 text-base font-bold">
              <input type="checkbox" checked={current.isPublished} onChange={(ev) => patch({ isPublished: ev.target.checked })} />
              {"\u767c\u4f48\uff08\u5019\u8a3a\u5e73\u677f\u7acb\u523b\u770b\u5f97\u5230\uff09"}
            </label>
            <p className="text-xs leading-relaxed text-[#5C6B68]">{current.disclaimer}</p>
            <button type="button" disabled={busy} className="rounded-xl bg-[#0F6E6B] px-4 py-3 font-bold text-white disabled:opacity-60" onClick={() => void save()}>
              {busy ? "\u5132\u5b58\u4e2d" : "\u5132\u5b58"}
            </button>
          </div>
        ) : null}
      </section>

      <aside className="hidden w-[420px] shrink-0 border-l border-[#E4DED2] lg:block">
        {preview ? <MedieduPlayer lesson={preview} mode="preview" compact focus={focus} /> : null}
      </aside>
    </div>
  );
}

function toPreview(lesson: AdminLesson): PublicLesson {
  return {
    ...lesson,
    questionCount: lesson.questions.length,
    questions: lesson.questions.map((question) => ({
      ...question,
      explain: {
        ...question.explain,
        lampLabel: LAMP_LABEL[question.explain.lamp] || question.explain.lampLabel || "",
      },
    })),
  };
}
