import { request } from "@/api/clinicApi";
import type { AdminLesson, LessonCard, PublicLesson } from "@/components/mediedu/types";

export function fetchPublishedLessons(): Promise<LessonCard[]> {
  return request<LessonCard[]>("/mediedu/public/lessons");
}

export function fetchPublishedLesson(id: string): Promise<PublicLesson> {
  return request<PublicLesson>(`/mediedu/public/lessons/${encodeURIComponent(id)}`);
}

export function fetchAdminLessons(): Promise<AdminLesson[]> {
  return request<AdminLesson[]>("/mediedu/lessons");
}

export function saveAdminLesson(id: string, body: AdminLesson): Promise<AdminLesson> {
  const payload = {
    title: body.title,
    subtitle: body.subtitle,
    summary: body.summary,
    icd10: body.icd10,
    isPublished: body.isPublished,
    questions: body.questions,
    comic: body.comic,
  };
  return request<AdminLesson>(`/mediedu/lessons/${encodeURIComponent(id)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}
