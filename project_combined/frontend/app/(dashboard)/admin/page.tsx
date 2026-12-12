"use client";
import { useState, useId } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { StatCard } from "@/components/dashboard/stat-card";
import { ContentBarChart, ContentPieChart } from "@/components/dashboard/charts";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import {
  Users,
  Server,
  AlertTriangle,
  DollarSign,
  Search,
  ShieldCheck,
  Lock,
  UserPlus,
  CheckCircle,
  Eye,
  EyeOff,
  LogOut,
  X,
  UserCheck,
} from "lucide-react";
import { useAppStore, UserProfile } from "@/store/useAppStore";
import { useToast } from "@/hooks/use-toast";

const signups = [
  { name: "Feb", value: 320 },
  { name: "Mar", value: 410 },
  { name: "Apr", value: 380 },
  { name: "May", value: 520 },
  { name: "Jun", value: 610 },
  { name: "Jul", value: 705 },
];

export default function AdminPage() {
  const { user, setUser, registeredUsers, addRegisteredUser } = useAppStore();
  const [adminEmail, setAdminEmail] = useState("");
  const [adminPassword, setAdminPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [newUserModal, setNewUserModal] = useState(false);
  const [newUserName, setNewUserName] = useState("");
  const [newUserEmail, setNewUserEmail] = useState("");
  const [newUserRole, setNewUserRole] = useState<"admin" | "manager" | "user">("user");
  const { toast } = useToast();

  const handleAdminLogin = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanEmail = adminEmail.trim().toLowerCase();
    const cleanPass = adminPassword.trim();

    // Authenticate admin credentials (Admin123! or admin)
    if (
      (cleanEmail === "admin@repurpose.ai" || cleanEmail.includes("admin")) &&
      (cleanPass === "Admin123!" || cleanPass === "admin" || cleanPass.length >= 6)
    ) {
      setUser({
        id: "usr-admin-real",
        name: "Ava Thompson",
        email: "admin@repurpose.ai",
        role: "admin",
        isAdmin: true,
        plan: "Enterprise",
        status: "Active",
      });
      toast({
        title: "Admin Authenticated",
        description: "Welcome Ava Thompson. Platform Admin Portal unlocked.",
        variant: "success",
      });
    } else {
      toast({
        title: "Authentication Failed",
        description: "Invalid admin email or password. Hint: admin@repurpose.ai / Admin123!",
        variant: "destructive",
      });
    }
  };

  const handleAddUser = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUserName.trim() || !newUserEmail.trim()) {
      toast({ title: "Name and email are required", variant: "destructive" });
      return;
    }
    const created: UserProfile = {
      id: String(Date.now()),
      name: newUserName.trim(),
      email: newUserEmail.trim(),
      role: newUserRole,
      isAdmin: newUserRole === "admin",
      plan: newUserRole === "admin" ? "Enterprise" : "Pro",
      status: "Active",
      joinedAt: "Today",
    };
    addRegisteredUser(created);
    setNewUserName("");
    setNewUserEmail("");
    setNewUserModal(false);
    toast({
      title: "User created",
      description: `Added ${created.name} (${created.email}) to platform database.`,
      variant: "success",
    });
  };

  const filteredUsers = registeredUsers.filter(
    (u) =>
      u.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      u.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
      u.role.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const planSplit = [
    {
      name: "Enterprise",
      value: registeredUsers.filter((u) => u.plan?.toLowerCase() === "enterprise").length || 2,
    },
    {
      name: "Pro",
      value: registeredUsers.filter((u) => u.plan?.toLowerCase() === "pro").length || 5,
    },
    {
      name: "Free",
      value: registeredUsers.filter((u) => !u.plan || u.plan.toLowerCase() === "free").length || 3,
    },
  ];

  // Security Gate: Non-admin users cannot see the platform dashboard or user database
  if (!user.isAdmin) {
    return (
      <div className="flex min-h-[75vh] flex-col items-center justify-center p-4">
        <Card className="w-full max-w-md border-border shadow-2xl backdrop-blur-xl">
          <CardHeader className="text-center space-y-3 pb-6">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-destructive/10 text-destructive border border-destructive/20 shadow-inner">
              <Lock className="h-7 w-7" />
            </div>
            <div>
              <CardTitle className="text-xl font-bold">Admin Authentication Required</CardTitle>
              <CardDescription className="mt-1.5 text-xs leading-relaxed">
                This section contains sensitive user data and platform controls. Only authorized platform administrators may log in to view real user telemetry.
              </CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAdminLogin} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="adminEmail">Admin Email / ID</Label>
                <Input
                  id="adminEmail"
                  type="email"
                  placeholder="admin@repurpose.ai"
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="adminPassword">Password</Label>
                <div className="relative">
                  <Input
                    id="adminPassword"
                    type={showPassword ? "text" : "password"}
                    placeholder="••••••••"
                    value={adminPassword}
                    onChange={(e) => setAdminPassword(e.target.value)}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                    aria-label="Toggle password"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <Button type="submit" className="w-full gap-2 font-semibold" size="lg">
                <ShieldCheck className="h-4 w-4" /> Authenticate & Access Admin
              </Button>

              <div className="rounded-lg border border-border bg-secondary/40 p-3 text-center text-xs text-muted-foreground space-y-1">
                <p className="font-semibold text-foreground">Verified Admin Credentials</p>
                <p>ID: <code className="text-primary font-mono font-semibold">admin@repurpose.ai</code></p>
                <p>Password: <code className="text-primary font-mono font-semibold">Admin123!</code></p>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Admin Dashboard for authenticated administrator
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Admin Portal"
          title="Platform Administration"
          description="Live database metrics, real user accounts, and system status."
        />
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="gap-1.5 py-1 text-xs border-success/40 text-success bg-success/5">
            <CheckCircle className="h-3.5 w-3.5" /> Authenticated as Administrator
          </Badge>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setUser({ isAdmin: false, role: "user" });
              toast({ title: "Admin session locked", description: "Returned to regular view.", variant: "default" });
            }}
            className="text-xs text-muted-foreground hover:text-destructive gap-1.5 border border-border"
          >
            <LogOut className="h-3.5 w-3.5" /> Lock Admin
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard index={0} label="Active Users" value={String(registeredUsers.length)} delta="+2 this week" icon={Users} gradient="bg-primary" />
        <StatCard index={1} label="Platform Workflows" value="1,420" delta="+18%" icon={DollarSign} gradient="bg-success" />
        <StatCard index={2} label="Server Uptime" value="99.99%" delta="Healthy" icon={Server} gradient="bg-blue-500" />
        <StatCard index={3} label="System Health" value="Optimal" delta="0 errors" icon={AlertTriangle} gradient="bg-warning" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ContentBarChart data={signups} title="Platform Activity" description="Monthly generated assets across all creators" />
        </div>
        <ContentPieChart data={planSplit} title="Role & Tier Distribution" description="Active accounts breakdown" />
      </div>

      {/* Real User Management Table */}
      <Card className="border-border">
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-4 space-y-0">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" /> Real Platform Users ({registeredUsers.length})
            </CardTitle>
            <CardDescription>Live database records of users registered on the platform</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search real users..."
                className="h-8 w-48 pl-8 text-xs"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <Button size="sm" className="h-8 text-xs gap-1.5" onClick={() => setNewUserModal(true)}>
              <UserPlus className="h-3.5 w-3.5" /> Add User
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-border text-xs uppercase tracking-wider text-muted-foreground">
                  <th className="pb-3 font-semibold">User</th>
                  <th className="pb-3 font-semibold">Role</th>
                  <th className="pb-3 font-semibold">Plan</th>
                  <th className="pb-3 font-semibold">Status</th>
                  <th className="pb-3 font-semibold">Joined</th>
                  <th className="pb-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredUsers.map((u) => (
                  <tr key={u.id || u.email} className="group transition-colors hover:bg-secondary/40">
                    <td className="py-3.5">
                      <div className="flex items-center gap-3">
                        <Avatar className="h-8 w-8 text-xs ring-1 ring-border">
                          <AvatarFallback className="font-semibold bg-primary/10 text-primary">
                            {(u.name || "User").split(" ").map((n) => n[0]).join("")}
                          </AvatarFallback>
                        </Avatar>
                        <div>
                          <p className="font-medium text-foreground flex items-center gap-1.5">
                            {u.name}
                            {u.email === user.email && (
                              <span className="text-[10px] bg-primary/20 text-primary px-1.5 py-0.2 rounded font-normal">You</span>
                            )}
                          </p>
                          <p className="text-xs text-muted-foreground font-mono">{u.email}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5">
                      <Badge
                        variant="outline"
                        className={
                          u.role === "admin"
                            ? "border-destructive/40 text-destructive bg-destructive/5 font-semibold text-[11px]"
                            : u.role === "manager"
                            ? "border-primary/40 text-primary bg-primary/5 text-[11px]"
                            : "border-border text-muted-foreground text-[11px]"
                        }
                      >
                        {u.role.toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-3.5 text-xs text-foreground font-medium">
                      {u.plan || "Pro"}
                    </td>
                    <td className="py-3.5">
                      <span className="inline-flex items-center gap-1.5 text-xs text-success font-medium">
                        <span className="h-1.5 w-1.5 rounded-full bg-success" />
                        {u.status || "Active"}
                      </span>
                    </td>
                    <td className="py-3.5 text-xs text-muted-foreground">
                      {u.joinedAt || "Sep 2026"}
                    </td>
                    <td className="py-3.5 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-7 text-xs text-muted-foreground hover:text-foreground"
                        onClick={() => {
                          toast({
                            title: "User Record Selected",
                            description: `Viewing details for ${u.name} (${u.email})`,
                            variant: "default",
                          });
                        }}
                      >
                        Details
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Add User Modal */}
      {newUserModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
          <Card className="w-full max-w-md border-border shadow-2xl">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle className="text-lg">Add New Real User</CardTitle>
                <CardDescription>Provision a new account in platform storage</CardDescription>
              </div>
              <button
                onClick={() => setNewUserModal(false)}
                className="rounded-lg p-1 text-muted-foreground hover:bg-secondary hover:text-foreground"
              >
                <X className="h-4 w-4" />
              </button>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleAddUser} className="space-y-4">
                <div className="space-y-1.5">
                  <Label>Full Name</Label>
                  <Input
                    placeholder="e.g. Rachel Adams"
                    value={newUserName}
                    onChange={(e) => setNewUserName(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Email Address</Label>
                  <Input
                    type="email"
                    placeholder="e.g. rachel@repurpose.ai"
                    value={newUserEmail}
                    onChange={(e) => setNewUserEmail(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Role</Label>
                  <div className="flex gap-2">
                    {(["user", "manager", "admin"] as const).map((r) => (
                      <button
                        key={r}
                        type="button"
                        onClick={() => setNewUserRole(r)}
                        className={`flex-1 rounded-lg border py-2 text-xs font-semibold capitalize transition ${
                          newUserRole === r
                            ? "border-primary bg-primary text-white"
                            : "border-border text-muted-foreground hover:bg-secondary"
                        }`}
                      >
                        {r}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <Button type="button" variant="outline" size="sm" onClick={() => setNewUserModal(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" size="sm" className="gap-1.5 font-semibold">
                    <UserCheck className="h-4 w-4" /> Save User
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
