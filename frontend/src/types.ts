export interface Subject {
  id: number
  name: string
  code: string
  syllabus: string
  paper_count: number
  question_count: number
}

export interface Paper {
  id: number
  subject_id: number
  year: number
  label: string
  filename: string
  page_count: number
  ocr_used: boolean
  question_count: number
  warnings?: string[]
}

export interface Question {
  id: number
  paper_id: number
  position: number
  number: string
  text: string
  context: string
  marks: number | null
  section: string
  figures?: number[]
}

export type Trend = 'rising' | 'fading' | 'steady'

export interface TopicStat {
  name: string
  unit: string
  count: number
  marks: number
  marks_share: number
  papers_appeared: number
  appearance_rate: number
  last_seen: number | null
  last_seen_label: string | null
  trend: Trend
  due: boolean
  priority: number
  per_paper: number[]
  marks_per_paper: number[]
  types: Record<string, number>
  question_ids: number[]
}

export interface AnalysisQuestion {
  id: number
  paper_id: number
  number: string
  text: string
  marks: number | null
  topic: string
  type: string
  section: string
  figures?: number[]
}

export interface RepeatGroup {
  times: number
  topic: string
  question_ids: number[]
}

export interface Analysis {
  mode: 'syllabus' | 'auto'
  subject: Subject
  papers: { id: number; year: number; label: string }[]
  paper_count: number
  question_count: number
  marks_known: number
  topics: TopicStat[]
  units: { name: string; count: number; marks: number; marks_share: number }[]
  repeats: RepeatGroup[]
  questions: AnalysisQuestion[]
  types: Record<string, number>
}

export interface Health {
  ok: boolean
  ocr: boolean
  auth_url: string
  ocr_url?: string
  ocr_only?: boolean
  hosted_notice?: boolean
  photos?: boolean // false on the shared website: PDFs only
}

export interface PageRead {
  text: string
  pages: number
  ocr_used: boolean
  warnings: string[]
  figures?: { id: string; src: string }[]
  helper?: boolean // read by the OCR helper rather than the main server
}

export interface PageInfo {
  index: number
  is_header: boolean
  exam: string
  semester: number | null
  academic_year: string
  year: number | null
  label: string
  first_q: number | null
  last_q: number | null
  duplicate_of: number | null
  guessed: boolean
}

export interface BatchGrouping {
  pages: PageInfo[]
  groups: { label: string; year: number | null; pages: number[] }[]
}
