export type Lamp = "green" | "yellow" | "red";

export type Bubble = {
  speaker: string;
  text: string;
  place: "tl" | "tr" | "bl" | "br" | string;
};

export type Panel = {
  art: string;
  imagePrompt?: string;
  bubbles: Bubble[];
};

export type Option = {
  id: string;
  text: string;
  correct: boolean;
};

export type Explain = {
  lamp: Lamp | string;
  lampLabel?: string;
  headline: string;
  body: string;
  punchline: string;
};

export type Question = {
  id: string;
  prompt: string;
  options: Option[];
  explain: Explain;
};

export type PublicLesson = {
  id: string;
  title: string;
  subtitle: string;
  summary: string;
  disclaimer: string;
  questionCount: number;
  lamp: string;
  questions: Question[];
  comic: { panels: Panel[] };
};

export type AdminLesson = PublicLesson & {
  sourceFolder?: string;
  sourceTitle?: string;
  icd10: string[];
  isPublished: boolean;
  sortOrder?: number;
};

export type LessonCard = {
  id: string;
  title: string;
  subtitle: string;
  questionCount: number;
  lamp: string;
};

export const LAMP_LABEL: Record<string, string> = {
  green: "\u5be6\u8b49\u652f\u6301",
  yellow: "\u81e8\u5e8a\u7d93\u9a57",
  red: "\u7f3a\u4e4f\u5be6\u8b49\u8b66\u793a",
};

export function lampMark(lamp: string): string {
  if (lamp === "green") return "\u{1F7E2}";
  if (lamp === "yellow") return "\u{1F7E1}";
  if (lamp === "red") return "\u{1F534}";
  return "";
}
