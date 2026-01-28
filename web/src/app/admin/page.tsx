"use client";

import { useEffect, useState } from "react";
import { getUsers, getDatabaseConfigs, getKnowledgeGraphs, getAssets } from "~/core/api/admin";
import { Users, Database, Network, FileBox, ArrowUp, Activity, PieChart as PieChartIcon, Clock, CheckCircle, AlertCircle, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from "recharts";

export default function AdminDashboard() {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    userCount: 0,
    dbCount: 0,
    kgCount: 0,
    assetCount: 0,
    assetSize: 0,
    kgStatus: [] as any[],
    recentActivity: [] as any[]
  });

  useEffect(() => {
    async function fetchData() {
      try {
        const [users, dbs, kgs, assets] = await Promise.all([
          getUsers(),
          getDatabaseConfigs(),
          getKnowledgeGraphs(),
          getAssets()
        ]);

        // Calculate KG Status Distribution
        const kgStatusCounts = kgs.reduce((acc: any, kg: any) => {
          acc[kg.status] = (acc[kg.status] || 0) + 1;
          return acc;
        }, {});
        
        const kgStatusData = Object.keys(kgStatusCounts).map(status => ({
          name: status,
          value: kgStatusCounts[status]
        }));

        // Calculate Total Asset Size
        const totalSize = assets.reduce((acc: number, file: any) => acc + file.size, 0);

        // Recent Activity (Merge KGs and Users for a simple feed)
        const recentKGs = kgs.map((kg: any) => ({
            type: 'kg',
            title: `Created Knowledge Graph: ${kg.name}`,
            date: new Date(kg.created_at),
            status: kg.status,
            id: kg.id
        }));
        
        // Mock user creation dates since API might not return it for all or format differs, 
        // but assuming 'created_at' exists or we use current time for new ones. 
        // Admin API for users didn't explicitly show created_at in previous reads, 
        // but let's assume valid sorting or just use KGs for now to be safe.
        // Actually, let's just use KGs for "System Activity" as it's the core value.
        
        const activity = [...recentKGs]
            .sort((a: any, b: any) => b.date.getTime() - a.date.getTime())
            .slice(0, 5);

        setStats({
          userCount: users.length,
          dbCount: dbs.length,
          kgCount: kgs.length,
          assetCount: assets.length,
          assetSize: totalSize,
          kgStatus: kgStatusData,
          recentActivity: activity
        });
      } catch (error) {
        console.error("Failed to fetch dashboard data", error);
      } finally {
        setLoading(false);
      }
    }

    fetchData();
  }, []);

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return "0 B";
    const k = 1024;
    const sizes = ["B", "KB", "MB", "GB", "TB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const COLORS = ['#10b981', '#ef4444', '#3b82f6', '#f59e0b']; // Emerald, Red, Blue, Amber

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0 }
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500/80" /></div>;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">系统概览</h1>
        <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
          <Activity className="h-4 w-4 text-indigo-500" />
          实时监控系统运行状态与数据指标
        </p>
      </div>

      <motion.div 
        variants={container}
        initial="hidden"
        animate="show"
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
      >
        <motion.div variants={item} className="bg-white p-6 rounded-2xl border border-slate-100 shadow-lg hover:shadow-2xl hover:shadow-indigo-500/10 transition-all group relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-indigo-500 to-blue-500 opacity-0 group-hover:opacity-100 transition-opacity"></div>
            <div className="flex items-center justify-between mb-4">
                <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-indigo-50 to-indigo-100 text-indigo-600 flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner">
                    <Users className="h-6 w-6" />
                </div>
                <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full flex items-center gap-1 ring-1 ring-emerald-100">
                    <ArrowUp className="h-3 w-3" /> Active
                </span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mb-1 group-hover:text-indigo-600 transition-colors">{stats.userCount}</div>
            <div className="text-sm text-slate-500 font-medium">注册用户</div>
        </motion.div>

        <motion.div variants={item} className="bg-white p-6 rounded-2xl border border-slate-100 shadow-lg hover:shadow-2xl hover:shadow-blue-500/10 transition-all group relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 to-cyan-500 opacity-0 group-hover:opacity-100 transition-opacity"></div>
            <div className="flex items-center justify-between mb-4">
                <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-blue-50 to-blue-100 text-blue-600 flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner">
                    <Database className="h-6 w-6" />
                </div>
                <span className="text-xs font-bold text-slate-400 bg-slate-50 px-2.5 py-1 rounded-full ring-1 ring-slate-100">Total</span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mb-1 group-hover:text-blue-600 transition-colors">{stats.dbCount}</div>
            <div className="text-sm text-slate-500 font-medium">数据库连接</div>
        </motion.div>

        <motion.div variants={item} className="bg-white p-6 rounded-2xl border border-slate-100 shadow-lg hover:shadow-2xl hover:shadow-purple-500/10 transition-all group relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-purple-500 to-pink-500 opacity-0 group-hover:opacity-100 transition-opacity"></div>
            <div className="flex items-center justify-between mb-4">
                <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-purple-50 to-purple-100 text-purple-600 flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner">
                    <Network className="h-6 w-6" />
                </div>
                 <span className="text-xs font-bold text-purple-600 bg-purple-50 px-2.5 py-1 rounded-full flex items-center gap-1 ring-1 ring-purple-100">
                    KG
                </span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mb-1 group-hover:text-purple-600 transition-colors">{stats.kgCount}</div>
            <div className="text-sm text-slate-500 font-medium">知识图谱构建</div>
        </motion.div>

        <motion.div variants={item} className="bg-white p-6 rounded-2xl border border-slate-100 shadow-lg hover:shadow-2xl hover:shadow-orange-500/10 transition-all group relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-orange-500 to-amber-500 opacity-0 group-hover:opacity-100 transition-opacity"></div>
            <div className="flex items-center justify-between mb-4">
                <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-orange-50 to-orange-100 text-orange-600 flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner">
                    <FileBox className="h-6 w-6" />
                </div>
                 <span className="text-xs font-bold text-slate-500 bg-slate-100 px-2.5 py-1 rounded-full font-mono ring-1 ring-slate-200">
                    {formatBytes(stats.assetSize)}
                </span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mb-1 group-hover:text-orange-600 transition-colors">{stats.assetCount}</div>
            <div className="text-sm text-slate-500 font-medium">静态资源文件</div>
        </motion.div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Chart Section */}
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="lg:col-span-2 bg-white p-8 rounded-2xl border border-slate-100 shadow-lg hover:shadow-xl transition-shadow"
        >
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                        <PieChartIcon className="h-5 w-5 text-indigo-500" />
                        图谱构建状态分布
                    </h2>
                    <p className="text-sm text-slate-500 mt-1">知识图谱构建任务的执行结果统计</p>
                </div>
            </div>
            <div className="h-[300px] w-full">
                {stats.kgStatus.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                            <Pie
                                data={stats.kgStatus}
                                cx="50%"
                                cy="50%"
                                innerRadius={80}
                                outerRadius={110}
                                fill="#8884d8"
                                paddingAngle={5}
                                dataKey="value"
                            >
                                {stats.kgStatus.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                ))}
                            </Pie>
                            <Tooltip 
                                contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }}
                                itemStyle={{ fontWeight: 600, color: '#1e293b' }}
                            />
                            <Legend verticalAlign="bottom" height={36} iconType="circle" />
                        </PieChart>
                    </ResponsiveContainer>
                ) : (
                    <div className="h-full flex flex-col items-center justify-center text-slate-400">
                        <PieChartIcon className="h-12 w-12 mb-2 opacity-20" />
                        暂无统计数据
                    </div>
                )}
            </div>
        </motion.div>

        {/* Recent Activity */}
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="bg-white p-8 rounded-2xl border border-slate-100 shadow-lg hover:shadow-xl transition-shadow flex flex-col"
        >
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2 mb-6">
                <Clock className="h-5 w-5 text-indigo-500" />
                最新动态
            </h2>
            <div className="flex-1 overflow-auto -mx-4 px-4">
                <div className="space-y-6">
                    {stats.recentActivity.length > 0 ? (
                        stats.recentActivity.map((item, i) => (
                            <div key={i} className="flex gap-4 relative">
                                {i !== stats.recentActivity.length - 1 && (
                                    <div className="absolute left-[19px] top-8 bottom-[-24px] w-0.5 bg-slate-100" />
                                )}
                                <div className={`relative z-10 h-10 w-10 rounded-full flex items-center justify-center border-2 ${
                                    item.status === 'completed' ? 'bg-emerald-50 border-emerald-100 text-emerald-600' :
                                    item.status === 'failed' ? 'bg-red-50 border-red-100 text-red-600' :
                                    'bg-blue-50 border-blue-100 text-blue-600'
                                }`}>
                                    {item.status === 'completed' ? <CheckCircle className="h-5 w-5" /> :
                                     item.status === 'failed' ? <AlertCircle className="h-5 w-5" /> :
                                     <Activity className="h-5 w-5" />}
                                </div>
                                <div className="flex-1 pt-1">
                                    <h4 className="text-sm font-bold text-slate-900">{item.title}</h4>
                                    <p className="text-xs text-slate-500 mt-1">{item.date.toLocaleString()}</p>
                                    <span className={`inline-block mt-2 text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded ${
                                         item.status === 'completed' ? 'bg-emerald-50 text-emerald-600' :
                                         item.status === 'failed' ? 'bg-red-50 text-red-600' :
                                         'bg-blue-50 text-blue-600'
                                    }`}>
                                        {item.status}
                                    </span>
                                </div>
                            </div>
                        ))
                    ) : (
                        <div className="text-center py-10 text-slate-400 text-sm">
                            暂无活动记录
                        </div>
                    )}
                </div>
            </div>
        </motion.div>
      </div>
    </div>
  );
}
