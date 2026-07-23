import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const api = axios.create({
  baseURL: API_BASE_URL,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// --- Types ---
export interface UserOut {
  id: string;
  email: string;
  username: string;
  role: string;
  avatar_url: string | null;
  xp: number;
  coins: number;
  level: number;
  current_streak: number;
  longest_streak: number;
  created_at: string;
}

export interface AIEmployeeOut {
  id: string;
  name: string;
  age: number;
  department: string;
  job_title: string;
  personality: string;
  mood: string;
  technical_skill: number;
  patience_level: number;
  typing_speed: number;
  knowledge_level: number;
  frustration_level: number;
  avatar_seed: string;
}

export interface TicketOut {
  id: string;
  ticket_number: string;
  priority: string;
  status: string;
  difficulty: string;
  game_mode: string;
  company_name: string;
  department: string;
  requester_name: string;
  asset_tag: string;
  operating_system: string;
  subject: string;
  issue_description: string;
  resolution: string | null;
  started_at: string;
  resolved_at: string | null;
  hints_used: number;
  ai_employee: AIEmployeeOut | null;
}

export interface ChatMessageOut {
  id: string;
  sender: string;
  content: string;
  created_at: string;
}

export interface TicketEvaluationOut {
  overall_score: number;
  problem_solving_score: number;
  communication_score: number;
  technical_score: number;
  customer_satisfaction_score: number;
  time_taken_seconds: number;
  missed_steps: string[];
  better_solutions: string[];
  feedback_summary: string;
  xp_awarded: number;
  coins_awarded: number;
}

export interface TicketHintOut {
  id: string;
  hint_number: number;
  hint_text: string;
  points_cost: number;
  created_at: string;
}

// --- Auth ---
export const authApi = {
  register: (data: { email: string; username: string; password: string }) =>
    api.post<UserOut>("/auth/register", data),
  login: (data: { email: string; password: string }) =>
    api.post<{ access_token: string; refresh_token: string }>("/auth/login", data),
};

// --- Users ---
export const userApi = {
  me: () => api.get<UserOut>("/users/me"),
  leaderboard: () => api.get<UserOut[]>("/users/leaderboard"),
};

// --- Scenarios / Tickets ---
export const scenarioApi = {
  topics: () => api.get<{ topics: string[] }>("/scenarios/topics"),
  generate: (data: { topic?: string; operating_system?: string; difficulty: string; game_mode: string; ai_provider?: string }) =>
    api.post<TicketOut>("/scenarios/generate", data),
};

export const ticketApi = {
  list: () => api.get<TicketOut[]>("/tickets/"),
  get: (id: string) => api.get<TicketOut>(`/tickets/${id}`),
  addNote: (id: string, content: string) => api.post(`/tickets/${id}/notes`, { content }),
  listNotes: (id: string) => api.get(`/tickets/${id}/notes`),
  resolve: (id: string, resolution: string) =>
    api.post<TicketEvaluationOut>(`/tickets/${id}/resolve`, { resolution }),
  listHints: (id: string) => api.get<TicketHintOut[]>(`/tickets/${id}/hints`),
  requestHint: (id: string) => api.post<TicketHintOut>(`/tickets/${id}/hint`, {}),
};

export const chatApi = {
  history: (ticketId: string) => api.get<ChatMessageOut[]>(`/tickets/${ticketId}/chat/`),
  send: (ticketId: string, content: string) => api.post<ChatMessageOut>(`/tickets/${ticketId}/chat/`, { content }),
};

export const terminalApi = {
  execute: (ticketId: string, command: string) =>
    api.post<{ command: string; output: string; executed_at: string }>(
      `/tickets/${ticketId}/terminal/execute`,
      { command }
    ),
};