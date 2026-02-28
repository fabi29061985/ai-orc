"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api, type Agent, type CostSummary } from "@/lib/api";
import { statusColor } from "@/lib/utils";
import { useWebSocket } from "@/hooks/useWebSocket";
import { Activity, CircleDot, Cpu, DollarSign, Hash } from "lucide-react";

export default function MonitoringPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [costs, setCosts] = useState<CostSummary | null>(null);
  const [providerHealth, setProviderHealth] = useState<Record<string, boolean>>({});
  const { connected, lastMessage } = useWebSocket();
  const [wsLog, setWsLog] = useState<string[]>([]);

  useEffect(() => {
    api.agents.list().then(setAgents).catch(() => {});
    api.costs().then(setCosts).catch(() => {});

    fetch("/api/v1/router/health")
      .then((r) => r.json())
      .then(setProviderHealth)
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (lastMessage) {
      setWsLog((prev) => [JSON.stringify(lastMessage), ...prev].slice(0, 50));
    }
  }, [lastMessage]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Monitoring</h1>
        <p className="mt-1 text-gray-500">Real-time system health and agent status</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="flex items-center gap-4 py-5">
            <div className="rounded-lg bg-blue-50 p-3">
              <Activity className="h-5 w-5 text-blue-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">WebSocket</p>
              <div className="flex items-center gap-2">
                <CircleDot className={`h-3 w-3 ${connected ? "text-green-500" : "text-red-500"}`} />
                <span className="text-sm font-medium">{connected ? "Live" : "Offline"}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-5">
            <div className="rounded-lg bg-green-50 p-3">
              <DollarSign className="h-5 w-5 text-green-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Cost</p>
              <p className="text-lg font-bold">${costs?.total_cost_usd?.toFixed(4) ?? "0"}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-5">
            <div className="rounded-lg bg-purple-50 p-3">
              <Hash className="h-5 w-5 text-purple-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Requests</p>
              <p className="text-lg font-bold">{costs?.request_count ?? 0}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-5">
            <div className="rounded-lg bg-orange-50 p-3">
              <Cpu className="h-5 w-5 text-orange-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Active Agents</p>
              <p className="text-lg font-bold">{agents.filter((a) => a.status !== "terminated").length}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>LLM Provider Health</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(providerHealth).length === 0 ? (
                <p className="text-sm text-gray-400">No provider data available</p>
              ) : (
                Object.entries(providerHealth).map(([name, healthy]) => (
                  <div key={name} className="flex items-center justify-between py-2">
                    <span className="font-medium capitalize text-gray-900">{name}</span>
                    <Badge className={healthy ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}>
                      {healthy ? "Healthy" : "Unavailable"}
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Agents</CardTitle>
          </CardHeader>
          <CardContent>
            {agents.length === 0 ? (
              <p className="text-sm text-gray-400">No agents registered</p>
            ) : (
              <div className="space-y-2">
                {agents.map((agent) => (
                  <div key={agent.id} className="flex items-center justify-between py-2 border-b border-gray-50">
                    <div>
                      <p className="text-sm font-medium text-gray-900">{agent.role}</p>
                      <p className="text-xs text-gray-500">{agent.agent_type} | {agent.llm_model || "default"}</p>
                    </div>
                    <Badge className={statusColor(agent.status)}>{agent.status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>WebSocket Event Log</CardTitle>
        </CardHeader>
        <CardContent>
          {wsLog.length === 0 ? (
            <p className="text-sm text-gray-400">No events received yet</p>
          ) : (
            <div className="max-h-64 overflow-y-auto space-y-1">
              {wsLog.map((msg, i) => (
                <pre key={i} className="text-xs text-gray-600 bg-gray-50 rounded px-2 py-1">
                  {msg}
                </pre>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
