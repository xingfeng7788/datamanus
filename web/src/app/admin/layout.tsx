"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { Users, Database, FileBox, ArrowLeft, Shield, LayoutDashboard, ChevronRight, Network, ChevronDown, Settings } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

type SidebarItem = {
    name: string;
    href?: string;
    icon: any;
    children?: SidebarItem[];
};

const sidebarItems: SidebarItem[] = [
  { name: "仪表盘", href: "/admin", icon: LayoutDashboard },
  { name: "用户管理", href: "/admin/users", icon: Users },
  { name: "数据库配置", href: "/admin/database", icon: Database },
  { name: "知识图谱", href: "/admin/knowledge-graph", icon: Network },
  { name: "静态资源", href: "/admin/assets", icon: FileBox },
  { name: "系统设置", href: "/admin/settings", icon: Settings },
];

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  
  // Initialize with "知识图谱" expanded by default or check pathname to expand relevant parent
  const [expandedMenus, setExpandedMenus] = useState<string[]>([]);

  const toggleMenu = (name: string) => {
    setExpandedMenus(prev => 
        prev.includes(name) 
            ? prev.filter(item => item !== name)
            : [...prev, name]
    );
  };

  const isChildActive = (item: SidebarItem) => {
      if (!item.children) return false;
      return item.children.some(child => pathname === child.href);
  };

  return (
    <div className="flex h-screen bg-gradient-to-br from-slate-50 via-blue-50/20 to-indigo-50/30 font-sans overflow-hidden">
      {/* Sidebar - Dark Tech Theme */}
      <aside className="w-72 bg-gradient-to-b from-slate-900 via-slate-900 to-slate-950 flex flex-col shadow-2xl z-20 relative overflow-hidden border-r border-white/5">
        {/* Abstract Background Shapes for Sidebar */}
        <div className="absolute top-0 left-0 w-full h-full overflow-hidden pointer-events-none opacity-20">
            <div className="absolute -top-[10%] -left-[10%] w-[50%] h-[30%] bg-blue-500 rounded-full blur-[80px] animate-pulse" />
            <div className="absolute top-[40%] -right-[20%] w-[60%] h-[40%] bg-indigo-600 rounded-full blur-[100px] animate-pulse" style={{ animationDelay: '1s' }} />
        </div>

        <div className="p-6 relative z-10 flex items-center gap-3 border-b border-white/10">
          <div className="h-11 w-11 bg-gradient-to-br from-blue-500 via-indigo-500 to-purple-600 rounded-xl flex items-center justify-center text-white shadow-lg shadow-blue-500/30 ring-2 ring-white/20 backdrop-blur-md hover:scale-105 transition-transform">
            <Shield className="h-6 w-6" />
          </div>
          <div>
            <h1 className="font-bold text-white text-lg tracking-wide">后台管理</h1>
            <p className="text-[10px] text-blue-200/70 font-bold uppercase tracking-widest">System Admin</p>
          </div>
        </div>
        
        <nav className="flex-1 p-4 space-y-2 relative z-10 overflow-y-auto no-scrollbar">
          <div className="px-3 mb-3 text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
            <div className="w-1 h-1 rounded-full bg-blue-400 animate-pulse"></div>
            Main Menu
          </div>
          {sidebarItems.map((item) => {
            if (item.children) {
                const isExpanded = expandedMenus.includes(item.name);
                const isActiveParent = isChildActive(item);
                
                return (
                    <div key={item.name} className="space-y-1">
                        <button
                            onClick={() => toggleMenu(item.name)}
                            className={`group w-full flex items-center justify-between gap-3 px-3 py-3 rounded-xl text-sm font-medium transition-all duration-300 ${
                                isActiveParent || isExpanded
                                    ? "text-white bg-white/10 shadow-lg shadow-blue-500/10"
                                    : "text-slate-400 hover:text-white hover:bg-white/5"
                            }`}
                        >
                            <div className="flex items-center gap-3">
                                <item.icon className={`h-5 w-5 transition-colors ${isActiveParent ? "text-blue-400" : "group-hover:text-blue-300"}`} />
                                <span>{item.name}</span>
                            </div>
                            <ChevronDown className={`h-4 w-4 transition-transform duration-300 ${isExpanded ? "rotate-180" : ""}`} />
                        </button>
                        
                        <AnimatePresence>
                            {isExpanded && (
                                <motion.div 
                                    initial={{ height: 0, opacity: 0 }}
                                    animate={{ height: "auto", opacity: 1 }}
                                    exit={{ height: 0, opacity: 0 }}
                                    className="overflow-hidden"
                                >
                                    <div className="pl-4 space-y-1 border-l border-white/10 ml-5 my-1">
                                        {item.children.map((child) => {
                                            const isChildActive = pathname === child.href;
                                            return (
                                                <Link
                                                    key={child.href}
                                                    href={child.href!}
                                                    className={`group relative flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                                                        isChildActive
                                                            ? "text-white bg-blue-600/20 shadow-sm ring-1 ring-blue-500/30"
                                                            : "text-slate-400 hover:text-white hover:bg-white/5"
                                                    }`}
                                                >
                                                    {isChildActive && (
                                                        <div className="absolute left-0 top-1/2 -translate-y-1/2 -left-[17px] w-1.5 h-1.5 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]" />
                                                    )}
                                                    <child.icon className={`h-4 w-4 ${isChildActive ? "text-blue-400" : "group-hover:text-slate-300"}`} />
                                                    <span>{child.name}</span>
                                                </Link>
                                            );
                                        })}
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>
                );
            }

            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href!}
                href={item.href!}
                className={`group relative flex items-center gap-3 px-3 py-3 rounded-xl text-sm font-medium transition-all duration-300 overflow-hidden ${
                  isActive
                    ? "text-white bg-gradient-to-r from-blue-600/20 to-indigo-600/20 shadow-lg ring-1 ring-blue-500/30 backdrop-blur-sm"
                    : "text-slate-400 hover:text-white hover:bg-white/5"
                }`}
              >
                {isActive && (
                    <div className="absolute left-0 top-0 h-full w-1 bg-blue-500 shadow-[0_0_10px_rgba(59,130,246,0.8)]" />
                )}

                <item.icon className={`h-5 w-5 transition-transform duration-300 ${isActive ? "text-blue-400 scale-110" : "group-hover:text-blue-300"}`} />
                <span className="relative z-10">{item.name}</span>
                
                {isActive && (
                    <ChevronRight className="ml-auto h-4 w-4 text-blue-400 animate-pulse" />
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 relative z-10">
          <button
            onClick={() => router.push("/")}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-bold text-slate-300 shadow-sm transition-all hover:bg-white/10 hover:text-white hover:border-white/20 active:scale-[0.98] backdrop-blur-sm hover:shadow-lg hover:shadow-blue-500/10"
          >
            <ArrowLeft className="h-4 w-4" />
            返回应用
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto bg-gradient-to-br from-slate-50 via-blue-50/20 to-indigo-50/30 relative">
        {/* Content Background Mesh */}
        <div className="fixed inset-0 pointer-events-none opacity-30 z-0">
             <div className="absolute top-[-10%] right-[-5%] w-[30vw] h-[30vw] bg-gradient-to-br from-blue-100 to-indigo-100 rounded-full blur-[120px] animate-pulse" />
             <div className="absolute bottom-[-10%] left-[10%] w-[25vw] h-[25vw] bg-gradient-to-br from-purple-100 to-pink-100 rounded-full blur-[140px] animate-pulse" style={{ animationDelay: '2s' }} />
        </div>

        <div className="w-full p-6 md:p-10 relative z-10 animate-in fade-in slide-in-from-bottom-4 duration-500">
          {children}
        </div>
      </main>
    </div>
  );
}