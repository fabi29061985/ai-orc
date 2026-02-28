const API_BASE = "/api/v1";

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface Organization {
  id: string;
  name: string;
  description: string | null;
  strategy: Record<string, unknown> | null;
  policies: Record<string, unknown> | null;
  status: string;
  config: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface Department {
  id: string;
  org_id: string;
  name: string;
  domain: string;
  description: string | null;
  config: Record<string, unknown> | null;
  agent_pool_size: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Task {
  id: string;
  org_id: string;
  dept_id: string | null;
  parent_task_id: string | null;
  title: string;
  description: string;
  priority: number;
  status: string;
  result: Record<string, unknown> | null;
  error: string | null;
  llm_model: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  dept_id: string | null;
  role: string;
  agent_type: string;
  status: string;
  llm_model: string | null;
  config: Record<string, unknown> | null;
  capabilities: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface CostSummary {
  total_cost_usd: number;
  total_tokens: number;
  request_count: number;
}

export const api = {
  organizations: {
    list: () => request<Organization[]>("/organizations"),
    get: (id: string) => request<Organization>(`/organizations/${id}`),
    create: (data: { name: string; description?: string }) =>
      request<Organization>("/organizations", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    update: (id: string, data: Partial<Organization>) =>
      request<Organization>(`/organizations/${id}`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      request<void>(`/organizations/${id}`, { method: "DELETE" }),
    report: (id: string) => request<Record<string, unknown>>(`/organizations/${id}/report`),
    strategize: (id: string, task: string, context?: Record<string, unknown>) =>
      request<Record<string, unknown>>(`/organizations/${id}/strategize`, {
        method: "POST",
        body: JSON.stringify({ task, context }),
      }),
  },

  departments: {
    list: (orgId: string) => request<Department[]>(`/departments?org_id=${orgId}`),
    get: (id: string) => request<Department>(`/departments/${id}`),
    create: (data: { org_id: string; name: string; domain: string; description?: string; agent_pool_size?: number }) =>
      request<Department>("/departments", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      request<void>(`/departments/${id}`, { method: "DELETE" }),
    report: (id: string) => request<Record<string, unknown>>(`/departments/${id}/report`),
  },

  tasks: {
    list: (orgId: string, params?: { status?: string; root_only?: boolean }) => {
      const qs = new URLSearchParams({ org_id: orgId });
      if (params?.status) qs.set("status", params.status);
      if (params?.root_only) qs.set("root_only", "true");
      return request<Task[]>(`/tasks?${qs}`);
    },
    get: (id: string) => request<Task>(`/tasks/${id}`),
    subtasks: (id: string) => request<Task[]>(`/tasks/${id}/subtasks`),
    execute: (data: { org_id: string; description: string; priority?: number }) =>
      request<Record<string, unknown>>("/tasks/execute", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      request<void>(`/tasks/${id}`, { method: "DELETE" }),
  },

  agents: {
    list: (params?: { dept_id?: string }) => {
      const qs = new URLSearchParams();
      if (params?.dept_id) qs.set("dept_id", params.dept_id);
      return request<Agent[]>(`/agents?${qs}`);
    },
    get: (id: string) => request<Agent>(`/agents/${id}`),
    terminate: (id: string) =>
      request<Agent>(`/agents/${id}/terminate`, { method: "POST" }),
  },

  costs: () => request<CostSummary>("/costs"),

  health: () => fetch("/health").then((r) => r.json()),
};
