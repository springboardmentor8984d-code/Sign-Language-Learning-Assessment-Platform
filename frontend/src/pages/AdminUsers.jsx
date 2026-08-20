import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { useAuth } from "../context/AuthContext";
import {
    Users,
    UserPlus,
    Search,
    Filter,
    ShieldAlert,
    X,
    CheckCircle2,
    Trash2,
    AlertTriangle,
    Edit3,
    Eye,
    Check
} from "lucide-react";

const ROLES = ["LEARNER", "INSTRUCTOR", "ACCESSIBILITY_TRAINER", "ADMIN"];

function AdminUsers() {
    const { user: currentUser } = useAuth();
    const [users, setUsers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");
    const [filterRole, setFilterRole] = useState("ALL");

    // Create user modal state
    const [showModal, setShowModal] = useState(false);
    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [newRole, setNewRole] = useState("INSTRUCTOR");
    const [modalError, setModalError] = useState("");

    // View user modal state
    const [viewTarget, setViewTarget] = useState(null);

    // Edit user modal state
    const [editTarget, setEditTarget] = useState(null);
    const [editFullName, setEditFullName] = useState("");
    const [editEmail, setEditEmail] = useState("");
    const [editPassword, setEditPassword] = useState("");
    const [editConfirmPassword, setEditConfirmPassword] = useState("");
    const [editRole, setEditRole] = useState("LEARNER");
    const [editError, setEditError] = useState("");
    const [editLoading, setEditLoading] = useState(false);

    // Delete confirmation modal state
    const [deleteTarget, setDeleteTarget] = useState(null);
    const [deleteLoading, setDeleteLoading] = useState(false);
    const [deleteError, setDeleteError] = useState("");

    useEffect(() => {
        fetchUsers();
    }, []);

    const fetchUsers = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/admin/users", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setUsers(data);
            }
        } catch (err) {
            console.error("Failed to fetch users:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleCreateUser = async (e) => {
        e.preventDefault();
        setModalError("");
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/admin/users", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    full_name: fullName,
                    email,
                    password,
                    role: newRole
                })
            });

            if (res.ok) {
                setShowModal(false);
                setFullName("");
                setEmail("");
                setPassword("");
                fetchUsers();
            } else {
                const errData = await res.json();
                setModalError(errData.detail || "Failed to create user.");
            }
        } catch (err) {
            setModalError("Network error occurred.");
        }
    };

    const handleOpenEdit = (u) => {
        setEditTarget(u);
        setEditFullName(u.full_name);
        setEditEmail(u.email);
        setEditRole(u.role);
        setEditPassword("");
        setEditConfirmPassword("");
        setEditError("");
    };

    const handleUpdateUser = async (e) => {
        e.preventDefault();
        setEditError("");

        if (editPassword && editPassword !== editConfirmPassword) {
            setEditError("New password and confirmation do not match.");
            return;
        }

        setEditLoading(true);
        try {
            const token = localStorage.getItem("token");
            const payload = {
                full_name: editFullName,
                email: editEmail,
                role: editRole
            };
            if (editPassword.trim()) {
                payload.password = editPassword.trim();
            }

            const res = await fetch(`http://127.0.0.1:8000/admin/users/${editTarget.user_id}`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                setEditTarget(null);
                fetchUsers();
            } else {
                const errData = await res.json();
                setEditError(errData.detail || "Failed to update user.");
            }
        } catch (err) {
            setEditError("Network error occurred while saving user.");
        } finally {
            setEditLoading(false);
        }
    };

    const handleRoleChange = async (userId, targetRole) => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/admin/users/${userId}/role`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ role: targetRole })
            });

            if (res.ok) {
                fetchUsers();
            }
        } catch (err) {
            console.error("Failed to update role:", err);
        }
    };

    const handleDeleteConfirm = (u) => {
        if (currentUser && currentUser.user_id === u.user_id) {
            alert("You cannot delete your own account.");
            return;
        }
        setDeleteTarget(u);
        setDeleteError("");
    };

    const handleDeleteUser = async () => {
        if (!deleteTarget) return;
        setDeleteLoading(true);
        setDeleteError("");
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/admin/users/${deleteTarget.user_id}`, {
                method: "DELETE",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                setDeleteTarget(null);
                fetchUsers();
            } else {
                const errData = await res.json();
                setDeleteError(errData.detail || "Failed to delete user.");
            }
        } catch (err) {
            setDeleteError("Network error occurred.");
        } finally {
            setDeleteLoading(false);
        }
    };

    const filtered = users.filter(u => {
        const matchesSearch = u.full_name.toLowerCase().includes(search.toLowerCase()) ||
                              u.email.toLowerCase().includes(search.toLowerCase());
        const matchesRole = filterRole === "ALL" || u.role === filterRole;
        return matchesSearch && matchesRole;
    });

    const getRoleBadgeStyle = (r) => {
        if (r === "ADMIN") return "bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800";
        if (r === "INSTRUCTOR") return "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800";
        if (r === "ACCESSIBILITY_TRAINER") return "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800";
        return "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800";
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">User Management</h1>
                        <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Manage user accounts, assign roles, and provision privileged staff.</p>
                    </div>

                    <button
                        onClick={() => setShowModal(true)}
                        className="px-5 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-lg shadow-blue-600/20 flex items-center gap-2 uppercase tracking-wider transition-all cursor-pointer"
                    >
                        <UserPlus className="w-4 h-4" />
                        <span>Create Privileged User</span>
                    </button>
                </div>

                {/* Filters */}
                <div className="flex flex-col sm:flex-row gap-4 justify-between items-center bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm transition-colors">
                    <div className="relative w-full sm:w-80">
                        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            placeholder="Search by name or email..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600"
                        />
                    </div>

                    <div className="flex items-center gap-2">
                        <Filter className="w-4 h-4 text-slate-500" />
                        <span className="text-xs font-bold text-slate-600 dark:text-slate-300 uppercase tracking-wider">Role:</span>
                        <div className="flex flex-wrap gap-1">
                            {["ALL", ...ROLES].map(r => (
                                <button
                                    key={r}
                                    onClick={() => setFilterRole(r)}
                                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                                        filterRole === r
                                            ? "bg-slate-900 dark:bg-blue-600 text-white shadow-sm"
                                            : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700"
                                    }`}
                                >
                                    {r}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Users Table */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading user database...</div>
                ) : filtered.length === 0 ? (
                    <div className="py-16 text-center bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 space-y-4">
                        <Users className="w-12 h-12 text-slate-300 dark:text-slate-600 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">No users match filter</h3>
                    </div>
                ) : (
                    <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm transition-colors">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs font-medium text-slate-600 dark:text-slate-300">
                                <thead className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                                    <tr>
                                        <th className="py-4 px-6">User ID</th>
                                        <th className="py-4 px-6">Full Name</th>
                                        <th className="py-4 px-6">Email Address</th>
                                        <th className="py-4 px-6">Current Role</th>
                                        <th className="py-4 px-6">Modify Role</th>
                                        <th className="py-4 px-6 text-center">Actions</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                                    {filtered.map(u => (
                                        <tr key={u.user_id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40 transition-colors">
                                            <td className="py-4 px-6 font-mono font-bold text-slate-400">
                                                #{u.user_id}
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-900 dark:text-white">
                                                {u.full_name}
                                                {currentUser && currentUser.user_id === u.user_id && (
                                                    <span className="ml-2 text-[10px] bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 px-1.5 py-0.5 rounded font-bold">YOU</span>
                                                )}
                                            </td>
                                            <td className="py-4 px-6 text-slate-600 dark:text-slate-400">
                                                {u.email}
                                            </td>
                                            <td className="py-4 px-6">
                                                <span className={`px-3 py-1 rounded-full text-[10px] font-extrabold uppercase border ${getRoleBadgeStyle(u.role)}`}>
                                                    {u.role}
                                                </span>
                                            </td>
                                            <td className="py-4 px-6">
                                                <select
                                                    value={u.role}
                                                    onChange={(e) => handleRoleChange(u.user_id, e.target.value)}
                                                    className="bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-bold text-slate-700 dark:text-slate-200 py-1.5 px-2.5 focus:outline-none focus:ring-2 focus:ring-blue-600"
                                                >
                                                    {ROLES.map(r => (
                                                        <option key={r} value={r}>{r}</option>
                                                    ))}
                                                </select>
                                            </td>
                                            <td className="py-4 px-6">
                                                <div className="flex items-center justify-center gap-1.5">
                                                    {/* View */}
                                                    <button
                                                        onClick={() => setViewTarget(u)}
                                                        title={`View ${u.full_name}`}
                                                        className="p-1.5 rounded-lg text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-950/40 transition-all cursor-pointer"
                                                    >
                                                        <Eye className="w-4 h-4" />
                                                    </button>
                                                    
                                                    {/* Edit */}
                                                    <button
                                                        onClick={() => handleOpenEdit(u)}
                                                        title={`Edit ${u.full_name}`}
                                                        className="p-1.5 rounded-lg text-amber-600 hover:bg-amber-50 dark:hover:bg-amber-950/40 transition-all cursor-pointer"
                                                    >
                                                        <Edit3 className="w-4 h-4" />
                                                    </button>

                                                    {/* Delete */}
                                                    <button
                                                        onClick={() => handleDeleteConfirm(u)}
                                                        disabled={currentUser && currentUser.user_id === u.user_id}
                                                        title={currentUser && currentUser.user_id === u.user_id ? "Cannot delete your own account" : `Delete ${u.full_name}`}
                                                        className="p-1.5 rounded-lg text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40 transition-all disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
                                                    >
                                                        <Trash2 className="w-4 h-4" />
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}

                {/* View User Modal */}
                {viewTarget && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <h3 className="text-xl font-bold text-slate-900 dark:text-white">User Account Details</h3>
                                <button onClick={() => setViewTarget(null)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            <div className="space-y-3 text-sm">
                                <div className="bg-slate-50 dark:bg-slate-800/80 p-4 rounded-2xl border border-slate-200 dark:border-slate-700 space-y-2">
                                    <div className="flex justify-between">
                                        <span className="text-slate-500 dark:text-slate-400 font-medium">User ID:</span>
                                        <span className="font-mono font-bold text-slate-900 dark:text-white">#{viewTarget.user_id}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-slate-500 dark:text-slate-400 font-medium">Full Name:</span>
                                        <span className="font-bold text-slate-900 dark:text-white">{viewTarget.full_name}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-slate-500 dark:text-slate-400 font-medium">Email:</span>
                                        <span className="text-slate-700 dark:text-slate-300 font-medium">{viewTarget.email}</span>
                                    </div>
                                    <div className="flex justify-between items-center">
                                        <span className="text-slate-500 dark:text-slate-400 font-medium">Role:</span>
                                        <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase border ${getRoleBadgeStyle(viewTarget.role)}`}>
                                            {viewTarget.role}
                                        </span>
                                    </div>
                                    {viewTarget.created_at && (
                                        <div className="flex justify-between">
                                            <span className="text-slate-500 dark:text-slate-400 font-medium">Registered:</span>
                                            <span className="text-slate-700 dark:text-slate-300">{new Date(viewTarget.created_at).toLocaleDateString()}</span>
                                        </div>
                                    )}
                                </div>
                            </div>

                            <div className="flex gap-3 pt-2">
                                <button
                                    onClick={() => setViewTarget(null)}
                                    className="w-full py-3 bg-slate-900 dark:bg-blue-600 hover:bg-slate-800 text-white rounded-xl text-sm font-bold transition-all cursor-pointer"
                                >
                                    Close
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Edit User Modal */}
                {editTarget && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Edit User Account</h3>
                                <button onClick={() => setEditTarget(null)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            <form onSubmit={handleUpdateUser} className="space-y-4">
                                {editError && (
                                    <div className="bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-bold p-3 rounded-xl border border-red-200 dark:border-red-800">
                                        {editError}
                                    </div>
                                )}

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Full Name</label>
                                    <input
                                        type="text"
                                        required
                                        value={editFullName}
                                        onChange={(e) => setEditFullName(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Email Address</label>
                                    <input
                                        type="email"
                                        required
                                        value={editEmail}
                                        onChange={(e) => setEditEmail(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Role</label>
                                    <select
                                        value={editRole}
                                        onChange={(e) => setEditRole(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                    >
                                        <option value="LEARNER">LEARNER</option>
                                        <option value="INSTRUCTOR">INSTRUCTOR</option>
                                        <option value="ACCESSIBILITY_TRAINER">ACCESSIBILITY_TRAINER</option>
                                        <option value="ADMIN">ADMIN</option>
                                    </select>
                                </div>

                                <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
                                    <p className="text-[11px] font-semibold text-slate-400 mb-2">Leave password fields blank to keep existing password.</p>
                                    
                                    <div className="space-y-3">
                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">New Password (Optional)</label>
                                            <input
                                                type="password"
                                                placeholder="••••••••"
                                                value={editPassword}
                                                onChange={(e) => setEditPassword(e.target.value)}
                                                className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                            />
                                        </div>

                                        {editPassword && (
                                            <div>
                                                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Confirm New Password</label>
                                                <input
                                                    type="password"
                                                    placeholder="••••••••"
                                                    value={editConfirmPassword}
                                                    onChange={(e) => setEditConfirmPassword(e.target.value)}
                                                    className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                                />
                                            </div>
                                        )}
                                    </div>
                                </div>

                                <div className="flex gap-3 pt-2">
                                    <button
                                        type="button"
                                        onClick={() => setEditTarget(null)}
                                        className="flex-1 py-3 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all cursor-pointer"
                                    >
                                        Cancel
                                    </button>
                                    <button
                                        type="submit"
                                        disabled={editLoading}
                                        className="flex-1 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all disabled:opacity-60 cursor-pointer"
                                    >
                                        {editLoading ? "Saving..." : "Save Changes"}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Create Privileged User Modal */}
                {showModal && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Create Privileged User</h3>
                                <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            <form onSubmit={handleCreateUser} className="space-y-4">
                                {modalError && (
                                    <div className="bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-bold p-3 rounded-xl border border-red-200 dark:border-red-800">
                                        {modalError}
                                    </div>
                                )}

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Full Name</label>
                                    <input
                                        type="text"
                                        required
                                        placeholder="e.g. Dr. Jane Smith"
                                        value={fullName}
                                        onChange={(e) => setFullName(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Email Address</label>
                                    <input
                                        type="email"
                                        required
                                        placeholder="email@example.com"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Initial Password</label>
                                    <input
                                        type="password"
                                        required
                                        placeholder="••••••••"
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Assign Role</label>
                                    <select
                                        value={newRole}
                                        onChange={(e) => setNewRole(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                    >
                                        <option value="INSTRUCTOR">INSTRUCTOR</option>
                                        <option value="ACCESSIBILITY_TRAINER">ACCESSIBILITY_TRAINER</option>
                                        <option value="ADMIN">ADMIN</option>
                                        <option value="LEARNER">LEARNER</option>
                                    </select>
                                </div>

                                <button
                                    type="submit"
                                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 rounded-xl text-xs uppercase tracking-wider shadow-lg transition-all cursor-pointer"
                                >
                                    Create User Account
                                </button>
                            </form>
                        </div>
                    </div>
                )}

                {/* Delete Confirmation Modal */}
                {deleteTarget && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <div className="flex items-center gap-3">
                                    <div className="p-2 bg-red-100 dark:bg-red-950/60 rounded-xl">
                                        <AlertTriangle className="w-5 h-5 text-red-600 dark:text-red-400" />
                                    </div>
                                    <h3 className="text-xl font-bold text-slate-900 dark:text-white">Delete User</h3>
                                </div>
                                <button onClick={() => setDeleteTarget(null)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            <div className="space-y-3">
                                <p className="text-sm text-slate-700 dark:text-slate-300 font-medium">
                                    Are you sure you want to delete this user? This action cannot be undone.
                                </p>
                                <div className="bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl p-4 space-y-1">
                                    <p className="text-sm font-bold text-slate-900 dark:text-white">{deleteTarget.full_name}</p>
                                    <p className="text-xs text-slate-600 dark:text-slate-400">{deleteTarget.email}</p>
                                    <span className={`inline-block px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase border mt-1 ${getRoleBadgeStyle(deleteTarget.role)}`}>
                                        {deleteTarget.role}
                                    </span>
                                </div>
                                {deleteError && (
                                    <div className="bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-bold p-3 rounded-xl border border-red-200 dark:border-red-800">
                                        {deleteError}
                                    </div>
                                )}
                            </div>

                            <div className="flex gap-3 pt-2">
                                <button
                                    onClick={() => setDeleteTarget(null)}
                                    className="flex-1 py-3 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all cursor-pointer"
                                >
                                    Cancel
                                </button>
                                <button
                                    onClick={handleDeleteUser}
                                    disabled={deleteLoading}
                                    className="flex-1 py-3 bg-red-600 hover:bg-red-700 text-white rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all disabled:opacity-60 cursor-pointer"
                                >
                                    <Trash2 className="w-4 h-4" />
                                    {deleteLoading ? "Deleting..." : "Yes, Delete User"}
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default AdminUsers;
