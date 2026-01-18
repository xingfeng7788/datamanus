"use client";

import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import { Bot } from "lucide-react"; // Import Bot icon

import { UserMenu } from "./UserMenu";

export function AppHeader() {
  const router = useRouter();

  return (
    <div className="flex w-full items-center justify-between">
      <motion.div
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5 }}
        className="flex cursor-pointer items-center gap-3"
      >
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 shadow-lg shadow-blue-500/20 ring-1 ring-black/5">
           <div className="h-4 w-4 bg-white/90 rounded-sm" />
        </div>
        <span className="bg-gradient-to-r from-gray-900 to-gray-700 bg-clip-text text-xl font-bold tracking-tight text-transparent">
          DataManus
        </span>
      </motion.div>

      <div className="flex items-center gap-4">
        {/* Digital Human Button */}
        <button
          onClick={() => router.push("/digital-human")}
          className="flex items-center gap-2 rounded-full border border-gray-200 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 shadow-sm hover:bg-gray-50 transition-all"
        >
          <div className="h-6 w-6 flex items-center justify-center rounded-full bg-purple-100 text-purple-600">
             <Bot className="h-4 w-4" />
          </div>
          <span>Digital Human</span>
        </button>

        <UserMenu />
      </div>
    </div>
  );
}
