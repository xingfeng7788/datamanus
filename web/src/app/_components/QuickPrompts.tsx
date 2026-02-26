import { motion } from "framer-motion";
import { cn } from "~/core/utils";

interface QuickPromptsProps {
  onPromptClick: (prompt: string) => void;
  className?: string;
}

export function QuickPrompts({ onPromptClick, className }: QuickPromptsProps) {
  const prompts = [
    { text: "搜索Openclaw最新动向以及技术趋势", icon: "🔍" },
    { text: "生成一张科技感的图片", icon: "🎨" },
    { text: "查询近半年的销售额数据", icon: "💾" },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
      className={cn("flex flex-wrap items-center justify-center gap-2", className)}
    >
      {prompts.map((prompt, index) => (
        <motion.button
          key={prompt.text}
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.3, delay: 0.4 + index * 0.1 }}
          whileHover={{ scale: 1.05, y: -2 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => onPromptClick(prompt.text)}
          className="group relative overflow-hidden rounded-full border border-gray-200/80 bg-white/60 px-4 py-2.5 text-sm font-medium text-gray-700 shadow-sm backdrop-blur-sm transition-all duration-300 hover:border-blue-300 hover:bg-white/80 hover:text-blue-700 hover:shadow-md"
        >
          <span className="relative z-10 flex items-center gap-2">
            <span className="text-base">{prompt.icon}</span>
            {prompt.text}
          </span>
          {/* 悬浮渐变效果 */}
          <div className="absolute inset-0 -z-0 bg-gradient-to-r from-blue-50 to-purple-50 opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
        </motion.button>
      ))}
    </motion.div>
  );
}
