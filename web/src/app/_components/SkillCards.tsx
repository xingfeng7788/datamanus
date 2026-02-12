import { motion } from "framer-motion";
import {
  FileSearchOutlined,
  CodeOutlined,
  BarChartOutlined,
  GlobalOutlined,
  PictureOutlined,
  VideoCameraOutlined,
  DatabaseOutlined,
  ExperimentOutlined,
} from "@ant-design/icons";

interface SkillCardProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  gradient: string;
  onClick: () => void;
  delay?: number;
}

function SkillCard({ icon, title, description, gradient, onClick, delay = 0 }: SkillCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay }}
      whileHover={{ scale: 1.05, y: -3 }}
      whileTap={{ scale: 0.98 }}
      onClick={onClick}
      title={description}
      className={`group relative cursor-pointer overflow-hidden rounded-xl bg-gradient-to-br ${gradient} shadow-md transition-all duration-300 hover:shadow-xl border border-white/20 aspect-square flex flex-col items-center justify-center p-3`}
    >
      {/* 背景装饰 */}
      <div className="absolute -right-4 -top-4 h-16 w-16 rounded-full bg-white/10 blur-xl transition-all duration-300 group-hover:scale-150" />
      <div className="absolute -bottom-4 -left-4 h-16 w-16 rounded-full bg-white/10 blur-xl transition-all duration-300 group-hover:scale-150" />
      
      <div className="relative z-10 flex flex-col items-center text-center">
        <div className="mb-1.5 flex h-10 w-10 items-center justify-center rounded-lg bg-white/20 backdrop-blur-sm text-xl text-white shadow-md transition-all duration-300 group-hover:scale-110 group-hover:rotate-6">
          {icon}
        </div>
        <h3 className="text-xs font-bold text-white transition-all duration-300 leading-tight">{title}</h3>
      </div>
      
      {/* 悬浮时的光效 */}
      <div className="absolute inset-0 opacity-0 transition-opacity duration-300 group-hover:opacity-100">
        <div className="absolute inset-0 bg-gradient-to-t from-white/10 to-transparent" />
      </div>
    </motion.div>
  );
}

interface SkillCardsProps {
  onSkillClick: (prompt: string) => void;
}

export function SkillCards({ onSkillClick }: SkillCardsProps) {
  const skills = [
    {
      icon: <GlobalOutlined />,
      title: "联网搜索",
      description: "使用 Tavily 搜索引擎实时搜索互联网信息，获取最新资讯和数据",
      gradient: "from-emerald-500 via-teal-600 to-cyan-600",
      prompt: "帮我搜索最新的技术资讯",
    },
    {
      icon: <FileSearchOutlined />,
      title: "网页爬取",
      description: "使用 Crawl4AI/Firecrawl 爬取网页内容，提取结构化数据和信息",
      gradient: "from-blue-500 via-indigo-600 to-purple-600",
      prompt: "帮我爬取网页内容并分析",
    },
    {
      icon: <CodeOutlined />,
      title: "代码执行",
      description: "执行 Python 代码和 Bash 命令，进行数据处理和系统操作",
      gradient: "from-blue-500 via-blue-600 to-indigo-600",
      prompt: "帮我执行 Python 代码进行数据处理",
    },
    {
      icon: <DatabaseOutlined />,
      title: "数据库查询",
      description: "连接多种数据库（MySQL、PostgreSQL 等），执行 SQL 查询和数据导出",
      gradient: "from-slate-500 via-gray-600 to-zinc-600",
      prompt: "帮我查询数据库并分析数据",
    },
    {
      icon: <BarChartOutlined />,
      title: "数据可视化",
      description: "基于数据自动生成各类图表（折线图、柱状图、散点图等）",
      gradient: "from-purple-500 via-purple-600 to-pink-600",
      prompt: "帮我创建数据可视化图表",
    },
    {
      icon: <FileSearchOutlined />,
      title: "文件分析",
      description: "分析 CSV、Excel、PDF、Markdown 等文件，提取信息和洞察",
      gradient: "from-amber-500 via-yellow-600 to-orange-600",
      prompt: "帮我分析文件内容",
    },
    {
      icon: <PictureOutlined />,
      title: "文生图",
      description: "根据文本描述生成图片，支持单图和组图生成（OpenAI、Seedream）",
      gradient: "from-orange-500 via-red-500 to-pink-600",
      prompt: "帮我根据描述生成图片",
    },
    {
      icon: <PictureOutlined />,
      title: "图生图",
      description: "基于参考图片进行编辑、风格转换、多图融合或生成组图",
      gradient: "from-rose-500 via-pink-600 to-fuchsia-600",
      prompt: "帮我编辑或转换图片",
    },
    {
      icon: <PictureOutlined />,
      title: "图片理解",
      description: "深度分析图片内容，支持图片问答、OCR 文字识别和视觉推理",
      gradient: "from-pink-500 via-rose-600 to-red-600",
      prompt: "帮我分析这张图片",
    },
    {
      icon: <VideoCameraOutlined />,
      title: "文生视频",
      description: "根据文本描述生成视频（火山引擎 Seedance、阿里云万相）",
      gradient: "from-violet-500 via-purple-600 to-indigo-600",
      prompt: "帮我根据描述生成视频",
    },
    {
      icon: <VideoCameraOutlined />,
      title: "图生视频",
      description: "基于首帧/首尾帧图片生成视频动画，支持多种分辨率和时长",
      gradient: "from-indigo-500 via-blue-600 to-cyan-600",
      prompt: "帮我将图片转换为视频",
    },
    {
      icon: <ExperimentOutlined />,
      title: "参考生视频",
      description: "基于图片/视频作为参考生成视频动画, 支持多种分辨率和时长",
      gradient: "from-teal-500 via-emerald-600 to-green-600",
      prompt: "参考这几张图片生成视频",
    },
  ];

  return (
    <div className="w-full max-w-5xl mx-auto px-4">
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="mb-6 text-center"
      >
        <h2 className="mb-2 bg-gradient-to-r from-blue-600 via-purple-600 to-pink-600 bg-clip-text text-2xl font-bold text-transparent">
          ✨ 探索强大功能
        </h2>
        <p className="text-gray-600 text-sm">
          选择一个技能开始，或直接在下方输入您的需求
        </p>
      </motion.div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
        {skills.map((skill, index) => (
          <SkillCard
            key={skill.title}
            icon={skill.icon}
            title={skill.title}
            description={skill.description}
            gradient={skill.gradient}
            onClick={() => onSkillClick(skill.prompt)}
            delay={index * 0.05}
          />
        ))}
      </div>
    </div>
  );
}
