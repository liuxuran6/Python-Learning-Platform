const API_BASE = 'http://localhost:8000/api';

async function fetchApi<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API Error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export interface StudentData {
  id: number;
  username: string;
  nickname: string;
  name: string;
  level: number;
  xp: number;
  exp: number;
  xp_to_next: number;
  gems: number;
  streak_days: number;
  streak: number;
  total_days: number;
  hearts: number;
  max_hearts: number;
}

export interface MapLevelData {
  id: number;
  order: number;
  name: string;
  emoji: string;
  kp: string;
  subtitle: string;
  status: string;
  is_boss_level: boolean;
  is_hidden?: boolean;
}

export interface LevelDetailData {
  level: {
    id: number;
    name: string;
    subtitle: string;
    emoji: string;
    kp: string;
    description: string;
    is_boss_level: boolean;
    order: number;
  };
  lesson: {
    id: number;
    title: string;
    content: string;
    code_example: string;
    sections: unknown;
  };
  videos: Array<{
    id: number;
    title: string;
    url: string;
    duration: string;
    author: string;
  }>;
}

export interface CodeMeta {
  initial_code?: string;
  judge_mode?: string;
  test_code?: string;
  expected_output?: string;
  reference_solution?: string;
  match?: string;
}

export interface QuestionData {
  id: number;
  kp: string;
  difficulty: string;
  question_type: string;
  question: string;
  question_text: string;
  options: string[];
  answer: string;
  explanation: string;
  hints: string[];
  code_meta?: CodeMeta | null;
}

export interface AnswerResult {
  is_correct: boolean;
  correct_answer: string;
  explanation: string;
  xp_earned: number;
}

export interface CodeRunResult {
  success: boolean;
  output: string;
  error: string | null;
}

export interface ProfileData {
  student_id: number;
  has_profile: boolean;
  skill_level: string;
  learning_style: string;
  total_questions: number;
  correct_questions: number;
  accuracy_rate: number;
  total_bosses: number;
  total_xp: number;
  mastered_kps: string[];
  weak_kps: string[];
  kp_mastery: Record<string, number>;
}

export interface ReportData {
  success: boolean;
  stats: {
    student_level: number;
    gems: number;
    total_xp: number;
    completed_levels: number;
    total_problems: number;
    accuracy: number;
    total_bosses: number;
    current_streak: number;
  };
  badges: {
    earned: Array<{ emoji: string; name: string; description: string }>;
    locked: Array<{ emoji: string; name: string; description: string }>;
  };
  kp_mastery: Array<{ kp: string; mastery: number }>;
  recommendations: string[];
  weekly_comparison?: {
    this_week_accuracy: number;
    last_week_accuracy: number;
    accuracy_change: number;
    this_week_total: number;
    last_week_total: number;
    activity_change: number;
    this_week_bosses: number;
    this_week_levels: number;
    new_mastered_kps: string[];
    lost_mastered_kps: string[];
  };
  learning_style?: string;
  skill_level?: string;
}

export interface ChatResponse {
  success: boolean;
  response: string;
}

export interface LLMSettings {
  base_url: string;
  model: string;
  api_key_masked: string;
  is_dev_mode: boolean;
}

export interface LLMUpdatePayload {
  base_url?: string;
  api_key?: string;
  model?: string;
}

export interface EmbeddingSettings {
  base_url: string;
  model: string;
  api_key_masked: string;
  dim: number;
  is_configured: boolean;
}

export interface EmbeddingUpdatePayload {
  base_url?: string;
  api_key?: string;
  model?: string;
}

export interface EnterLevelResult {
  success: boolean;
  current_phase: string;
  level: Record<string, unknown>;
  lesson_content: Record<string, unknown>;
  recommended_videos: unknown[];
  error?: string;
}

export interface PhaseResult {
  success: boolean;
  xp_earned?: number;
  gems_earned?: number;
  leveled_up?: boolean;
  current_phase?: string;
  questions?: QuestionData[];
  error?: string;
}

export interface GraphNode {
  name: string;
  difficulty: string;
  kp_type: string;
  exam_frequency: string;
  description: string;
  mastery?: number;
  is_leaf?: boolean;
  parent?: string | null;
}

export interface GraphEdge {
  source: string;
  target: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  related_edges?: GraphEdge[];
  contains_edges?: GraphEdge[];
}

export interface WeeklyStatus {
  due: boolean;
  has_profile: boolean;
  last_review: string | null;
  message: string;
}

export interface WeeklyQuiz {
  success: boolean;
  questions: QuestionData[];
  based_on_kps: string[];
  title: string;
}

export interface HiddenLevelSuggestion {
  weak_kp: string;
  suggestions: Array<{
    type: string;
    level_id: number;
    name: string;
    kp: string;
    message: string;
  }>;
  note: string;
}

export interface WeeklyResult {
  correct_count: number;
  total: number;
  accuracy: number;
  path_adjustments: Array<Record<string, unknown>>;
  weak_kps: string[];
  hidden_level_suggestions: HiddenLevelSuggestion[];
  message: string;
}

export interface WrongQuestion {
  record_id: number;
  question_id: number;
  kp: string;
  phase: string;
  wrong_at: string | null;
  question: string;
  options: string[];
  answer: string;
  explanation: string;
  difficulty: string;
  question_type: string;
}

export interface WrongQuestionsData {
  total: number;
  questions: WrongQuestion[];
  kp_stats: Array<{ kp: string; wrong_count: number }>;
}

export interface ProfileInsight {
  insight: string;
  skill_level: string;
  learning_style: string;
  mastered_count: number;
  weak_count: number;
  top_mastered: Array<{ kp: string; mastery: number }>;
  top_weak: Array<{ kp: string; mastery: number }>;
}

export const api = {
  getStudent(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: StudentData }>(`/student/${studentId}`).then(r => r.data);
  },

  getMap(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: MapLevelData[] }>(`/map/${studentId}`).then(r => r.data);
  },

  getGraph(studentId?: number) {
    const q = studentId !== undefined ? `?student_id=${studentId}` : '';
    return fetchApi<{ success: boolean; data: GraphData }>(`/graph${q}`).then(r => r.data);
  },

  getWrongQuestions(studentId: number = 1, kp?: string) {
    const q = kp ? `?kp=${encodeURIComponent(kp)}` : '';
    return fetchApi<{ success: boolean; data: WrongQuestionsData }>(`/wrong-questions/${studentId}${q}`).then(r => r.data);
  },

  getProfileInsight(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: ProfileInsight }>(`/profile/insight/${studentId}`).then(r => r.data);
  },

  getWeeklyStatus(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: WeeklyStatus }>(`/weekly/status?student_id=${studentId}`).then(r => r.data);
  },

  getWeeklyQuiz(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: WeeklyQuiz }>(`/weekly/quiz?student_id=${studentId}`).then(r => r.data);
  },

  submitWeekly(studentId: number, answers: Array<{ question_id: number; answer: number; kp?: string }>) {
    return fetchApi<{ success: boolean; data: WeeklyResult }>(
      '/weekly/submit',
      {
        method: 'POST',
        body: JSON.stringify({ student_id: studentId, answers }),
      }
    ).then(r => r.data);
  },

  getLevelDetail(levelId: number) {
    return fetchApi<{ success: boolean; data: LevelDetailData }>(`/level/${levelId}`).then(r => r.data);
  },

  getPracticeQuestions(kp: string, count: number = 3) {
    return fetchApi<{ success: boolean; data: QuestionData[] }>(
      `/practice/questions?kp=${encodeURIComponent(kp)}&count=${count}`
    ).then(r => r.data);
  },

  getBossQuestions(kp: string, count: number = 3) {
    return fetchApi<{ success: boolean; data: QuestionData[] }>(
      `/boss/questions?kp=${encodeURIComponent(kp)}&count=${count}`
    ).then(r => r.data);
  },

  submitAnswer(questionId: number, answer: number, studentId: number = 1) {
    return fetchApi<{ success: boolean; data: AnswerResult }>(
      `/practice/answer?student_id=${studentId}`,
      {
        method: 'POST',
        body: JSON.stringify({ question_id: questionId, answer }),
      }
    ).then(r => r.data);
  },

  runCode(code: string) {
    return fetchApi<CodeRunResult>('/code/run', {
      method: 'POST',
      body: JSON.stringify({ code }),
    });
  },

  chat(studentId: number, message: string) {
    return fetchApi<ChatResponse>('/chat', {
      method: 'POST',
      body: JSON.stringify({ student_id: studentId, message }),
    });
  },

  getProfile(studentId: number = 1) {
    return fetchApi<{ success: boolean; data: ProfileData }>(`/profile/${studentId}`).then(r => r.data);
  },

  getDiagnostic() {
    return fetchApi<{ success: boolean; data: { title: string; description: string; questions: QuestionData[] } }>('/diagnostic').then(r => r.data);
  },

  submitDiagnostic(studentId: number, answers: Array<{ question_id: number; answer: number; kp?: string }>) {
    return fetchApi<{ success: boolean; data: { profile: Record<string, unknown>; learning_path: Record<string, unknown>; message: string } }>(
      '/diagnostic/submit',
      {
        method: 'POST',
        body: JSON.stringify({ student_id: studentId, answers }),
      }
    ).then(r => r.data);
  },

  getLLMSettings() {
    return fetchApi<{ success: boolean; data: LLMSettings }>('/settings/llm').then(r => r.data);
  },

  updateLLMSettings(updates: LLMUpdatePayload) {
    return fetchApi<{ success: boolean; data: LLMSettings & { updated_keys: string[] } }>(
      '/settings/llm',
      {
        method: 'PUT',
        body: JSON.stringify(updates),
      }
    ).then(r => r.data);
  },

  testLLMSettings(payload: { base_url?: string; api_key?: string; model?: string }) {
    return fetchApi<{ success: boolean; response: string | null; latency_ms: number; error: string | null }>(
      '/settings/llm/test',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      }
    );
  },

  getEmbeddingSettings() {
    return fetchApi<{ success: boolean; data: EmbeddingSettings }>('/settings/embedding').then(r => r.data);
  },

  updateEmbeddingSettings(updates: EmbeddingUpdatePayload) {
    return fetchApi<{ success: boolean; data: EmbeddingSettings & { updated_keys: string[] } }>(
      '/settings/embedding',
      {
        method: 'PUT',
        body: JSON.stringify(updates),
      }
    ).then(r => r.data);
  },

  testEmbeddingSettings(payload: { base_url?: string; api_key?: string; model?: string }) {
    return fetchApi<{ success: boolean; dim: number; latency_ms: number; error: string | null }>(
      '/settings/embedding/test',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      }
    );
  },

  getReport(studentId: number = 1) {
    return fetchApi<ReportData>(`/report/${studentId}`);
  },

  enterLevel(levelId: number, studentId: number = 1) {
    return fetchApi<EnterLevelResult>(
      `/level/${levelId}/enter?student_id=${studentId}`,
      { method: 'POST' }
    );
  },

  startPhase(levelId: number, phase: string, studentId: number = 1) {
    return fetchApi<PhaseResult>(
      `/level/${levelId}/phase/${phase}/start?student_id=${studentId}`,
      { method: 'POST' }
    );
  },

  completePhase(levelId: number, phase: string, studentId: number = 1) {
    return fetchApi<PhaseResult>(
      `/level/${levelId}/phase/${phase}/complete?student_id=${studentId}`,
      { method: 'POST' }
    );
  },
};