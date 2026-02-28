"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api, type Organization } from "@/lib/api";
import { statusColor, formatDate } from "@/lib/utils";
import { Plus, Trash2 } from "lucide-react";

export default function OrganizationsPage() {
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [loading, setLoading] = useState(false);

  const load = () => api.organizations.list().then(setOrgs).catch(() => {});

  useEffect(() => { load(); }, []);

  const create = async () => {
    if (!name.trim()) return;
    setLoading(true);
    try {
      await api.organizations.create({ name, description: desc || undefined });
      setName("");
      setDesc("");
      setShowCreate(false);
      await load();
    } finally {
      setLoading(false);
    }
  };

  const remove = async (id: string) => {
    if (!confirm("Delete this organization?")) return;
    await api.organizations.delete(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Organizations</h1>
          <p className="mt-1 text-gray-500">Manage your AI organizations</p>
        </div>
        <Button onClick={() => setShowCreate(!showCreate)}>
          <Plus className="mr-2 h-4 w-4" /> New Organization
        </Button>
      </div>

      {showCreate && (
        <Card>
          <CardContent className="space-y-4 py-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">Name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:ring-brand-500"
                placeholder="Organization name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Description</label>
              <textarea
                value={desc}
                onChange={(e) => setDesc(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:ring-brand-500"
                rows={2}
                placeholder="Optional description"
              />
            </div>
            <div className="flex gap-2">
              <Button onClick={create} disabled={loading}>
                {loading ? "Creating..." : "Create"}
              </Button>
              <Button variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4">
        {orgs.map((org) => (
          <Card key={org.id}>
            <CardContent className="flex items-center justify-between py-4">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="font-semibold text-gray-900">{org.name}</h3>
                  <Badge className={statusColor(org.status)}>{org.status}</Badge>
                </div>
                <p className="mt-1 text-sm text-gray-500">
                  {org.description || "No description"}
                </p>
                <p className="mt-1 text-xs text-gray-400">
                  Created {formatDate(org.created_at)} | ID: {org.id.slice(0, 8)}...
                </p>
              </div>
              <Button variant="ghost" size="sm" onClick={() => remove(org.id)}>
                <Trash2 className="h-4 w-4 text-red-500" />
              </Button>
            </CardContent>
          </Card>
        ))}
        {orgs.length === 0 && (
          <p className="text-center text-gray-400 py-12">No organizations yet.</p>
        )}
      </div>
    </div>
  );
}
