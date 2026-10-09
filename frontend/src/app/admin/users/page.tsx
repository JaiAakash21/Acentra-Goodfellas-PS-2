"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  ErrorNotice,
  Field,
  Modal,
  Spinner,
  inputClass,
} from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { ApiError, api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { AdminUser } from "@/types/api";

export default function AdminUsersPage() {
  return (
    <AppShell allow={["ADMIN"]}>
      <AdminUsers />
    </AppShell>
  );
}

function AdminUsers() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [hospitals, setHospitals] = useState<
    Array<{ id: number; name: string; code: string }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [page, hospitalList] = await Promise.all([
        api.adminUsers({ limit: 200 }),
        api.hospitals(),
      ]);
      setUsers(page.items);
      setHospitals(hospitalList);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleActive = async (target: AdminUser) => {
    setBusyId(target.id);
    setActionError(null);
    try {
      await api.updateUser(target.id, { is_active: !target.is_active });
      await load();
    } catch (err) {
      setActionError(
        err instanceof ApiError ? err.message : "Could not update the user.",
      );
    } finally {
      setBusyId(null);
    }
  };

  const changeRole = async (target: AdminUser, role: string) => {
    setBusyId(target.id);
    setActionError(null);
    try {
      await api.updateUser(target.id, { role });
      await load();
    } catch (err) {
      setActionError(
        err instanceof ApiError ? err.message : "Could not change the role.",
      );
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title="Users & roles"
          subtitle="Role changes and deactivations are written to the audit log."
          action={<Button onClick={() => setShowCreate(true)}>New user</Button>}
        />

        <div className="px-5 py-4">
          {loading ? <Spinner label="Loading users…" /> : null}
          {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}
          {actionError ? <ErrorNotice message={actionError} /> : null}

          {users.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-ink-200 text-xs uppercase tracking-wide text-ink-500">
                    <th scope="col" className="py-2 pr-4 font-medium">User</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Role</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Hospitals</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Last login</th>
                    <th scope="col" className="py-2 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {users.map((entry) => {
                    const isSelf = entry.id === currentUser?.id;
                    return (
                      <tr key={entry.id}>
                        <td className="py-2.5 pr-4">
                          <p className="text-ink-900">{entry.full_name}</p>
                          <p className="font-mono text-xs text-ink-500">
                            {entry.email}
                          </p>
                          {entry.is_demo_account ? (
                            <Badge tone="violet" className="mt-1">
                              demo account
                            </Badge>
                          ) : null}
                        </td>
                        <td className="py-2.5 pr-4">
                          <select
                            value={entry.role}
                            disabled={isSelf || busyId === entry.id}
                            onChange={(event) =>
                              void changeRole(entry, event.target.value)
                            }
                            className={inputClass}
                            aria-label={`Role for ${entry.email}`}
                          >
                            <option value="PATIENT">Patient</option>
                            <option value="HOSPITAL_AUTHORITY">
                              Hospital authority
                            </option>
                            <option value="ADMIN">Admin</option>
                          </select>
                          {isSelf ? (
                            <p className="mt-1 text-xs text-ink-500">
                              You cannot change your own role.
                            </p>
                          ) : null}
                        </td>
                        <td className="py-2.5 pr-4 text-xs text-ink-600">
                          {entry.hospital_ids.length === 0
                            ? "—"
                            : entry.hospital_ids
                                .map(
                                  (id) =>
                                    hospitals.find((h) => h.id === id)?.code ??
                                    `#${id}`,
                                )
                                .join(", ")}
                        </td>
                        <td className="py-2.5 pr-4 text-xs text-ink-600">
                          {entry.last_login_at
                            ? formatDateTime(entry.last_login_at)
                            : "never"}
                        </td>
                        <td className="py-2.5">
                          <div className="flex items-center gap-2">
                            <Badge tone={entry.is_active ? "green" : "red"}>
                              {entry.is_active ? "active" : "disabled"}
                            </Badge>
                            {!isSelf ? (
                              <Button
                                variant="secondary"
                                disabled={busyId === entry.id}
                                onClick={() => void toggleActive(entry)}
                              >
                                {entry.is_active ? "Disable" : "Enable"}
                              </Button>
                            ) : null}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : null}
        </div>
      </Card>

      <CreateUserModal
        open={showCreate}
        hospitals={hospitals}
        onClose={() => setShowCreate(false)}
        onCreated={() => {
          setShowCreate(false);
          void load();
        }}
      />
    </div>
  );
}

function CreateUserModal({
  open,
  hospitals,
  onClose,
  onCreated,
}: {
  open: boolean;
  hospitals: Array<{ id: number; name: string; code: string }>;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("HOSPITAL_AUTHORITY");
  const [hospitalIds, setHospitalIds] = useState<number[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.createUser({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role,
        hospital_ids: role === "HOSPITAL_AUTHORITY" ? hospitalIds : [],
      });
      setEmail("");
      setFullName("");
      setPassword("");
      setHospitalIds([]);
      onCreated();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not create the user.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create a user">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Full name" htmlFor="full-name">
          <input
            id="full-name"
            required
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            className={inputClass}
          />
        </Field>

        <Field label="Email" htmlFor="new-email">
          <input
            id="new-email"
            type="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className={inputClass}
          />
        </Field>

        <Field
          label="Password"
          htmlFor="new-password"
          hint="At least 10 characters, with a letter and a digit."
        >
          <input
            id="new-password"
            type="password"
            required
            minLength={10}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={inputClass}
          />
        </Field>

        <Field label="Role" htmlFor="new-role">
          <select
            id="new-role"
            value={role}
            onChange={(event) => setRole(event.target.value)}
            className={inputClass}
          >
            <option value="HOSPITAL_AUTHORITY">Hospital authority</option>
            <option value="ADMIN">Admin</option>
            <option value="PATIENT">Patient</option>
          </select>
        </Field>

        {role === "HOSPITAL_AUTHORITY" ? (
          <Field
            label="Hospital scope"
            htmlFor="hospital-scope"
            hint="This user can only act on cases inside the hospitals you select."
          >
            <div
              id="hospital-scope"
              className="space-y-1.5 rounded-lg border border-ink-300 px-3 py-2"
            >
              {hospitals.map((hospital) => (
                <label
                  key={hospital.id}
                  className="flex items-center gap-2 text-sm text-ink-800"
                >
                  <input
                    type="checkbox"
                    checked={hospitalIds.includes(hospital.id)}
                    onChange={(event) =>
                      setHospitalIds((prev) =>
                        event.target.checked
                          ? [...prev, hospital.id]
                          : prev.filter((id) => id !== hospital.id),
                      )
                    }
                    className="h-4 w-4 rounded border-ink-300 text-teal-700 focus:ring-teal-500"
                  />
                  {hospital.name}
                </label>
              ))}
            </div>
          </Field>
        ) : null}

        {error ? <ErrorNotice message={error} /> : null}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Creating…" : "Create user"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
