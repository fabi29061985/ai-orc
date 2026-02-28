"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api, type Organization, type CostSummary } from "@/lib/api";
import { statusColor, formatDate } from "@/lib/utils";
import { useWebSocket } from "@/hooks/useWebSocket";
import {
  Building2,
  DollarSign,
  Zap,
  Activity,
  CircleDot,
} from "lucide-react";

export default function Dashboard() {
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [costs, setCosts] = useState<CostSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const { connected } = useWebSocket();

  useEffect(() => {
    api.organizations.list().then(setOrgs).catch((e) => setError(e.message));
    api.costs().then(setCosts).catch(() => {});
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-gray-500">AI Orc process automation overview</p>
      </div>

      {error && (
        <div className="rounded-lg bg-red-50 p-4 text-red-800 text-sm">
          Backend connection error: {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="rounded-lg bg-brand-50 p-3">
              <Building2 className="h-6 w-6 text-brand-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Organizations</p>
              <p className="text-2xl font-bold">{orgs.length}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="rounded-lg bg-green-50 p-3">
              <DollarSign className="h-6 w-6 text-green-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Total Cost</p>
              <p className="text-2xl font-bold">
                ${costs?.total_cost_usd?.toFixed(4) ?? "0.00"}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="rounded-lg bg-purple-50 p-3">
              <Zap className="h-6 w-6 text-purple-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">Total Tokens</p>
              <p className="text-2xl font-bold">
                {costs?.total_tokens?.toLocaleString() ?? "0"}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-4 py-6">
            <div className="rounded-lg bg-blue-50 p-3">
              <Activity className="h-6 w-6 text-blue-600" />
            </div>
            <div>
              <p className="text-sm text-gray-500">WebSocket</p>
              <div className="flex items-center gap-2">
                <CircleDot
                  className={`h-4 w-4 ${connected ? "text-green-500" : "text-red-500"}`}
                />
                <span className="text-sm font-medium">
                  {connected ? "Connected" : "Disconnected"}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Organizations</CardTitle>
        </CardHeader>
        <CardContent>
          {orgs.length === 0 ? (
            <p className="text-gray-500 text-sm py-4">
              No organizations yet. Create one to get started.
            </p>
          ) : (
            <div className="divide-y divide-gray-100">
              {orgs.map((org) => (
                <div key={org.id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="font-medium text-gray-900">{org.name}</p>
                    <p className="text-sm text-gray-500">
                      {org.description || "No description"}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge className={statusColor(org.status)}>{org.status}</Badge>
                    <span className="text-xs text-gray-400">
                      {formatDate(org.created_at)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
