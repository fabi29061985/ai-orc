"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api, type Organization, type Department } from "@/lib/api";
import { statusColor, formatDate } from "@/lib/utils";
import { Plus, Users } from "lucide-react";

export default function DepartmentsPage() {
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [selectedOrg, setSelectedOrg] = useState<string>("");
  const [depts, setDepts] = useState<Department[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", domain: "", description: "", pool_size: "5" });

  useEffect(() => {
    api.organizations.list().then((data) => {
      setOrgs(data);
      if (data.length > 0 && !selectedOrg) setSelectedOrg(data[0].id);
    });
  }, []);

  useEffect(() => {
    if (selectedOrg) api.departments.list(selectedOrg).then(setDepts).catch(() => setDepts([]));
  }, [selectedOrg]);

  const create = async () => {
    if (!form.name.trim() || !form.domain.trim() || !selectedOrg) return;
    await api.departments.create({
      org_id: selectedOrg,
      name: form.name,
      domain: form.domain,
      description: form.description || undefined,
      agent_pool_size: parseInt(form.pool_size) || 5,
    });
    setForm({ name: "", domain: "", description: "", pool_size: "5" });
    setShowCreate(false);
    api.departments.list(selectedOrg).then(setDepts);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Departments</h1>
          <p className="mt-1 text-gray-500">Manage department agents and pools</p>
        </div>
        <Button onClick={() => setShowCreate(!showCreate)} disabled={!selectedOrg}>
          <Plus className="mr-2 h-4 w-4" /> New Department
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

      {showCreate && (
        <Card>
          <CardContent className="space-y-3 py-4">
            <input
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              placeholder="Department name"
            />
            <input
              value={form.domain}
              onChange={(e) => setForm({ ...form, domain: e.target.value })}
              className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              placeholder="Domain (e.g., finance, engineering, marketing)"
            />
            <input
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              placeholder="Description (optional)"
            />
            <div className="flex items-center gap-2">
              <label className="text-sm text-gray-600">Pool size:</label>
              <input
                type="number"
                value={form.pool_size}
                onChange={(e) => setForm({ ...form, pool_size: e.target.value })}
                className="w-20 rounded-lg border border-gray-300 px-2 py-1 text-sm"
                min="1"
                max="100"
              />
            </div>
            <div className="flex gap-2">
              <Button onClick={create}>Create</Button>
              <Button variant="secondary" onClick={() => setShowCreate(false)}>Cancel</Button>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {depts.map((dept) => (
          <Card key={dept.id}>
            <CardContent className="py-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <h3 className="font-semibold text-gray-900">{dept.name}</h3>
                  <Badge className={statusColor(dept.status)}>{dept.status}</Badge>
                </div>
                <div className="flex items-center gap-1 text-sm text-gray-500">
                  <Users className="h-4 w-4" />
                  {dept.agent_pool_size}
                </div>
              </div>
              <p className="mt-1 text-sm text-brand-600 font-medium">{dept.domain}</p>
              <p className="mt-1 text-sm text-gray-500">{dept.description || "No description"}</p>
              <p className="mt-2 text-xs text-gray-400">Created {formatDate(dept.created_at)}</p>
            </CardContent>
          </Card>
        ))}
        {depts.length === 0 && selectedOrg && (
          <p className="text-gray-400 py-8 col-span-2 text-center">No departments in this organization.</p>
        )}
      </div>
    </div>
  );
}
