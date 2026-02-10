"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { Users, Database, FileBox, ArrowLeft, Shield, LayoutDashboard, ChevronRight, Network, ChevronDown, Settings, Bot } from "lucide-react";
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
  { name: "模型配置", href: "/admin/models", icon: Bot },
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
    <div className="flex h-screen w-screen overflow-hidden bg-slate-100">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 bg-slate-900 flex flex-col">
        {/* Logo */}
        <div className="h-16 px-5 flex items-center gap-3 border-b border-white/10">
          <div className="h-9 w-9 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center text-white shadow-lg">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <h1 className="font-bold text-white text-base">后台管理</h1>
            <p className="text-[10px] text-slate-400 uppercase tracking-wider">Admin Panel</p>
          </div>
        </div>
        
        {/* Navigation */}
        <nav className="flex-1 py-4 px-3 space-y-1 overflow-y-auto scrollbar-thin scrollbar-thumb-slate-700 scrollbar-track-transparent">
          <div className="px-3 mb-3 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">
            菜单
          </div>
          {sidebarItems.map((item) => {
            if (item.children) {
                const isExpanded = expandedMenus.includes(item.name);
                const isActiveParent = isChildActive(item);
                
                return (
                    <div key={item.name}>
                        <button
                            onClick={() => toggleMenu(item.name)}
                            className={`w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                                isActiveParent || isExpanded
                                    ? "text-white bg-slate-800"
                                    : "text-slate-400 hover:text-white hover:bg-slate-800/50"
                            }`}
                        >
                            <div className="flex items-center gap-3">
                                <item.icon className={`h-[18px] w-[18px] ${isActiveParent ? "text-blue-400" : ""}`} />
                                <span>{item.name}</span>
                            </div>
                            <ChevronDown className={`h-4 w-4 transition-transform ${isExpanded ? "rotate-180" : ""}`} />
                        </button>
                        
                        <AnimatePresence>
                            {isExpanded && (
                                <motion.div 
                                    initial={{ height: 0, opacity: 0 }}
                                    animate={{ height: "auto", opacity: 1 }}
                                    exit={{ height: 0, opacity: 0 }}
                                    className="overflow-hidden"
                                >
                                    <div className="ml-6 mt-1 space-y-1 border-l border-slate-700 pl-3">
                                        {item.children.map((child) => {
                                            const isActive = pathname === child.href;
                                            return (
                                                <Link
                                                    key={child.href}
                                                    href={child.href!}
                                                    className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors ${
                                                        isActive
                                                            ? "text-white bg-blue-600"
                                                            : "text-slate-400 hover:text-white hover:bg-slate-800/50"
                                                    }`}
                                                >
                                                    <child.icon className="h-4 w-4" />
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
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "text-white bg-blue-600 shadow-lg shadow-blue-600/30"
                    : "text-slate-400 hover:text-white hover:bg-slate-800/50"
                }`}
              >
                <item.icon className="h-[18px] w-[18px]" />
                <span>{item.name}</span>
                {isActive && <ChevronRight className="ml-auto h-4 w-4" />}
              </Link>
            );
          })}
        </nav>

        {/* Footer */}
        <div className="p-3 border-t border-white/10">
          <button
            onClick={() => router.push("/")}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            返回应用
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Content */}
        <div className="flex-1 overflow-y-auto bg-slate-50">
          <div className="min-h-full p-6 lg:p-8">
            {children}
          </div>
        </div>
      </main>
    </div>
  );
}
