import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { fetchPublishedLesson } from "@/api/medieduApi";
import { MedieduPlayer } from "@/components/mediedu/MedieduPlayer";
import type { PublicLesson } from "@/components/mediedu/types";

export function MedieduCardPage() {
  const { id = "" } = useParams();
  const [lesson, setLesson] = useState<PublicLesson | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false;
    fetchPublishedLesson(id)
      .then((row) => {
        if (!stop) setLesson(row);
      })
      .catch(() => {
        if (!stop) setError("\u627e\u4e0d\u5230\u9019\u5247\u5df2\u767c\u4f48\u7684\u885b\u6559\u3002");
      });
    return () => {
      stop = true;
    };
  }, [id]);

  if (error) {
    return <p className="p-8 text-xl">{error}</p>;
  }
  if (!lesson) {
    return <p className="p-8 text-xl">{"\u8f09\u5165\u4e2d"}</p>;
  }
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <MedieduPlayer lesson={lesson} mode="card" />
    </div>
  );
}
