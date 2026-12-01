import { useEffect, useState } from "react";
import { fetchPublishedLesson, fetchPublishedLessons } from "@/api/medieduApi";
import { MedieduPlayer } from "@/components/mediedu/MedieduPlayer";
import { lampMark, type LessonCard, type PublicLesson } from "@/components/mediedu/types";

export function MedieduKioskPage() {
  const [cards, setCards] = useState<LessonCard[]>([]);
  const [lesson, setLesson] = useState<PublicLesson | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadHome = () => {
    setLesson(null);
    setLoading(true);
    setError("");
    fetchPublishedLessons()
      .then((rows) => {
        setCards(rows);
        setLoading(false);
      })
      .catch(() => {
        setError("\u9023\u4e0d\u5230\u4e3b\u6a5f\u3002\u8acb\u78ba\u8a8d\u9580\u8a3a\u7cfb\u7d71\u5df2\u958b\u555f\u3002");
        setLoading(false);
      });
  };

  useEffect(() => {
    loadHome();
  }, []);

  const open = (id: string) => {
    setLoading(true);
    setError("");
    fetchPublishedLesson(id)
      .then((row) => {
        setLesson(row);
        setLoading(false);
      })
      .catch(() => {
        setError("\u9019\u5247\u885b\u6559\u9084\u6c92\u6709\u4e0a\u7dda\u3002");
        setLoading(false);
      });
  };

  if (lesson) {
    return (
      <div className="flex min-h-0 flex-1 flex-col">
        <MedieduPlayer lesson={lesson} mode="kiosk" onHome={loadHome} />
      </div>
    );
  }

  return (
    <div
      className="flex min-h-0 flex-1 flex-col bg-[#F6F3EC] text-[#1C2826]"
      style={{ fontFamily: '"Microsoft JhengHei", "PingFang TC", sans-serif' }}
    >
      <header className="px-8 pb-2 pt-8">
        <p className="text-sm font-semibold tracking-[0.22em] text-[#0F6E6B]">MEDIEDU</p>
        <h1 className="mt-2 text-4xl font-bold">{"\u5019\u8a3a\u885b\u6559"}</h1>
        <p className="mt-2 text-lg text-[#5C6B68]">{"\u9078\u4e00\u500b\u4e3b\u984c\uff0c\u5927\u7d04\u534a\u5206\u9418\u3002\u5169\u500b\u9078\u9805\uff0c\u9078\u5b8c\u5c31\u770b\u89e3\u6790\u3002"}</p>
      </header>
      <main className="grid min-h-0 flex-1 content-start gap-4 overflow-y-auto px-8 py-6">
        {loading ? <p className="text-xl">{"\u8f09\u5165\u4e2d"}</p> : null}
        {error ? <p className="text-xl text-[#8E342C]">{error}</p> : null}
        {!loading && !error && cards.length === 0 ? (
          <p className="text-xl">{"\u9084\u6c92\u6709\u5df2\u767c\u4f48\u7684\u885b\u6559\u3002"}</p>
        ) : null}
        {cards.map((card) => (
          <button
            key={card.id}
            type="button"
            className="rounded-3xl border-2 border-[#0F6E6B] bg-white px-6 py-6 text-left shadow-sm transition hover:bg-[#E7F3F1] active:translate-y-px"
            onClick={() => open(card.id)}
          >
            <span className="text-sm font-bold text-[#0F6E6B]">
              {lampMark(card.lamp)} {card.questionCount} {"\u984c"}
            </span>
            <span className="mt-1 block text-3xl font-bold">{card.title}</span>
            <span className="mt-1 block text-lg text-[#5C6B68]">{card.subtitle}</span>
          </button>
        ))}
      </main>
    </div>
  );
}
