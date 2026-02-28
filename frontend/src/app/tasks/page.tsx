"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api, type Organization, type Task } from "@/lib/api";
import { statusColor, formatDate, priorityLabel } from "@/lib/utils";
import { Play, Loader2, ChevronDown, ChevronRight } from "lucide-react";

export default function TasksPage() {
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [selectedOrg, setSelectedOrg] = useState("");
  const [tasks, setTasks] = useState<Task[]>([]);
  const [showExecute, setShowExecute] = useState(false);
  const [taskDesc, setTaskDesc] = useState("");
  const [priority, setPriority] = useState(5);
  const [executing, setExecuting] = useState(false);
  const [executeResult, setExecuteResult] = useState<Record<string, unknown> | null>(null);
  const [expandedTask, setExpandedTask] = useState<string | null>(null);
  const [subtasks, setSubtasks] = useState<Record<string, Task[]>>({});

  useEffect(() => {
    api.organizations.list().then((data) => {
      setOrgs(data);
      if (data.length > 0 && !selectedOrg) setSelectedOrg(data[0].id);
    });
  }, []);

  useEffect(() => {
    if (selectedOrg) {
      api.tasks.list(selectedOrg, { root_only: true }).then(setTasks).catch(() => setTasks([]));
    }
  }, [selectedOrg]);

  const executeTask = async () => {
    if (!taskDesc.trim() || !selectedOrg) return;
    setExecuting(true);
    setExecuteResult(null);
    try {
      const result = await api.tasks.execute({
        org_id: selectedOrg,
        description: taskDesc,
        priority,
      });
      setExecuteResult(result);
      api.tasks.list(selectedOrg, { root_only: true }).then(setTasks);
    } catch (e: any) {
      setExecuteResult({ error: e.message });
    } finally {
      setExecuting(false);
    }
  };

  const toggleSubtasks = async (taskId: string) => {
    if (expandedTask === taskId) {
      setExpandedTask(null);
      return;
    }
    setExpandedTask(taskId);
    if (!subtasks[taskId]) {
      const subs = await api.tasks.subtasks(taskId).catch(() => []);
      setSubtasks((prev) => ({ ...prev, [taskId]: subs }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Tasks</h1>
          <p className="mt-1 text-gray-500">Execute and monitor AI-powered tasks</p>
        </div>
        <Button onClick={() => setShowExecute(!showExecute)} disabled={!selectedOrg}>
          <Play className="mr-2 h-4 w-4" /> Execute Task
        </Button>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Organization</label>
        <select
          value={selectedOrg}
          onChange={(e) => setSelectedOrg(e.target.value)}
          className="rounded-lg border border-gray-300 px-3 py-2 text-sm"
        >
          {orgs.map((o) => (
            <option key={o.id} value={o.id}>{o.name}</option>
          ))}
        </select>
      </div>

      {showExecute && (
        <Card>
          <CardHeader>
            <CardTitle>Execute New Task</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Describe your task (natural language)
              </label>
              <textarea
                value={taskDesc}
                onChange={(e) => setTaskDesc(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:ring-brand-500"
                rows={4}
                placeholder="e.g., Analyze our Q4 sales data, identify top-performing products, and create a strategy report..."
              />
            </div>
            <div className="flex items-center gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(Number(e.target.value))}
                  className="mt-1 rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  <option value={1}>Critical (1)</option>
                  <option value={3}>High (3)</option>
                  <option value={5}>Medium (5)</option>
                  <option value={7}>Low (7)</option>
                  <option value={10}>Background (10)</option>
                </select>
              </div>
              <div className="pt-5">
                <Button onClick={executeTask} disabled={executing || !taskDesc.trim()}>
                  {executing && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                  {executing ? "Executing..." : "Run Full Pipeline"}
                </Button>
              </div>
            </div>

            {executeResult && (
              <div className="mt-4 rounded-lg bg-gray-50 p-4">
                <h4 className="font-medium text-gray-900 mb-2">Execution Result</h4>
                <pre className="text-xs text-gray-700 overflow-auto max-h-96">
                  {JSON.stringify(executeResult, null, 2)}
                </pre>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <div className="space-y-3">
        {tasks.map((task) => (
          <Card key={task.id}>
            <CardContent className="py-4">
              <div
                className="flex items-center justify-between cursor-pointer"
                onClick={() => toggleSubtasks(task.id)}
              >
                <div className="flex items-center gap-3">
                  {expandedTask === task.id ? (
                    <ChevronDown className="h-4 w-4 text-gray-400" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-gray-400" />
                  )}
                  <div>
                    <h3 className="font-medium text-gray-900">{task.title}</h3>
                    <p className="text-sm text-gray-500 line-clamp-1">{task.description}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Badge className={statusColor(task.status)}>{task.status}</Badge>
                  <span className="text-xs text-gray-500">{priorityLabel(task.priority)}</span>
                  <span className="text-xs text-gray-400">{formatDate(task.created_at)}</span>
                </div>
              </div>

              {expandedTask === task.id && subtasks[task.id] && (
                <div className="mt-4 ml-7 space-y-2 border-l-2 border-gray-100 pl-4">
                  {subtasks[task.id].length === 0 && (
                    <p className="text-sm text-gray-400">No sub-tasks</p>
                  )}
                  {subtasks[task.id].map((sub) => (
                    <div key={sub.id} className="flex items-center justify-between py-2">
                      <div>
                        <p className="text-sm font-medium text-gray-800">{sub.title}</p>
                        <p className="text-xs text-gray-500">{sub.description.slice(0, 100)}</p>
                      </div>
                      <Badge className={statusColor(sub.status)}>{sub.status}</Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
        {tasks.length === 0 && selectedOrg && (
          <p className="text-center text-gray-400 py-12">No tasks yet. Execute one above.</p>
        )}
      </div>
    </div>
  );
}
