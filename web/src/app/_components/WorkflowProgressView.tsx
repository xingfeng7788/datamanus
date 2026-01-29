import { DownOutlined, UpOutlined, RightOutlined } from "@ant-design/icons";
import { parse } from "best-effort-json-parser";
import { useMemo, useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Atom } from "~/core/icons";
import { cn } from "~/core/utils";
import {
  type WorkflowStep,
  type Workflow,
  type ThinkingTask,
} from "~/core/workflow";

import { Markdown } from "./Markdown";
import { ToolCallView } from "./ToolCallView";

export function WorkflowProgressView({
  className,
  workflow,
  onImageClick,
  onFileClick,
  isLive = false, // Add isLive prop to distinguish between history and live generation
}: {
  className?: string;
  workflow: Workflow;
  onImageClick?: (url: string) => void;
  onFileClick?: (url: string, name: string) => void;
  isLive?: boolean;
}) {
  const steps = useMemo(() => {
    return workflow.steps.filter((step) => step.agentName !== "reporter" && step.agentName !== "coordinator");
  }, [workflow]);

  const reportStep = useMemo(() => {
    return workflow.steps.find((step) => step.agentName === "reporter");
  }, [workflow]);

  // Track expanded steps
  const [expandedSteps, setExpandedSteps] = useState<Set<string>>(new Set());
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const prevStepCountRef = useRef(0);

  // Automatically expand steps logic
  useEffect(() => {
    if (!isLive) {
        // If not live (viewing history), keep everything collapsed by default.
        return;
    }

    const currentStepCount = steps.length;
    
    // Auto-expand the latest step
    if (currentStepCount > 0) {
        const latestStepId = steps[currentStepCount - 1]?.id;
        
        if (latestStepId) {
            setExpandedSteps(prev => {
                if (prev.has(latestStepId)) return prev;
                const next = new Set(prev);
                next.add(latestStepId);
                return next;
            });
        }
    }
    prevStepCountRef.current = currentStepCount;
  }, [steps, isLive]);

  // Auto-scroll to the bottom of the main content area when steps or expansion change
  useEffect(() => {
    if (isLive && scrollContainerRef.current) {
        scrollContainerRef.current.scrollTo({
            top: scrollContainerRef.current.scrollHeight,
            behavior: "smooth"
        });
    }
  }, [steps, expandedSteps, isLive]);

  const toggleStep = (id: string) => {
    setExpandedSteps(prev => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className={cn("flex overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm", className)}>
        {/* Sidebar Navigation */}
        <aside className="flex w-[200px] flex-shrink-0 flex-col border-r border-gray-100 bg-gray-50/50">
          <div className="flex-shrink-0 px-4 py-4 text-[11px] font-bold text-gray-400 uppercase tracking-widest">执行步骤</div>
          <ol className="flex flex-grow list-none flex-col gap-1 px-2 py-2 overflow-y-auto">
            {steps.map((step, idx) => (
              <li
                key={step.id}
                className={cn(
                    "flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 transition-all hover:bg-gray-100",
                    expandedSteps.has(step.id) ? "bg-white shadow-sm text-primary" : "text-gray-500"
                )}
                onClick={() => {
                  toggleStep(step.id);
                  const element = document.getElementById(step.id);
                  if (element) {
                    element.scrollIntoView({ behavior: "smooth", block: "start" });
                  }
                }}
              >
                <span className="text-[10px] font-mono opacity-50">{idx + 1}</span>
                <div className="text-xs font-medium truncate">{getStepName(step)}</div>
              </li>
            ))}
          </ol>
        </aside>

        {/* Main Content Area */}
        <main 
            ref={scrollContainerRef}
            className="flex-grow overflow-auto bg-white p-0 relative"
        >
          <div className="flex flex-col divide-y divide-gray-100 pb-10">
            {steps.map((step, stepIndex) => {
              const isExpanded = expandedSteps.has(step.id);
              return (
                <div key={step.id} className="flex flex-col">
                  {/* Step Header Toggle */}
                  <button 
                    onClick={() => toggleStep(step.id)}
                    className="flex items-center justify-between w-full px-6 py-4 text-left hover:bg-gray-50 transition-colors group sticky top-0 bg-white z-10 border-b border-transparent data-[expanded=true]:border-gray-50"
                    data-expanded={isExpanded}
                  >
                    <div className="flex items-center gap-3">
                        <span className={cn(
                            "flex items-center justify-center w-6 h-6 rounded-full text-[10px] font-bold transition-colors",
                            isExpanded ? "bg-primary text-white" : "bg-gray-100 text-gray-400 group-hover:bg-gray-200"
                        )}>
                            {stepIndex + 1}
                        </span>
                        <h3 id={step.id} className="text-sm font-bold text-gray-800">
                            {getStepName(step)}
                        </h3>
                    </div>
                    <div className="text-gray-400 group-hover:text-gray-600 transition-transform">
                        {isExpanded ? <DownOutlined className="text-[10px]" /> : <RightOutlined className="text-[10px]" />}
                    </div>
                  </button>

                  {/* Step Content */}
                  <AnimatePresence initial={false}>
                    {isExpanded && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: "easeInOut" }}
                        className="overflow-hidden"
                      >
                        <div className="px-6 pb-6 pt-2 ml-3 border-l-2 border-gray-50 mb-2 ml-9">
                          <ul className="flex flex-col gap-4">
                            {(() => {
                                const tasks = step.tasks.filter(
                                    (task) =>
                                    !(
                                        task.type === "thinking" &&
                                        !task.payload.text &&
                                        !task.payload.reason
                                    )
                                );
                                
                                // For non-planner agents, we reorder to put tool calls before thinking
                                // This ensures the typing stream (thinking) stays at the bottom
                                let renderedTasks = tasks;
                                if (step.agentName !== "planner") {
                                    const toolCalls = tasks.filter(t => t.type === "tool_call");
                                    const thinking = tasks.filter(t => t.type === "thinking");
                                    renderedTasks = [...toolCalls, ...thinking];
                                }

                                return renderedTasks.map((task) =>
                                    task.type === "thinking" &&
                                    step.agentName === "planner" ? (
                                    <PlanTaskView key={task.id} task={task} onImageClick={onImageClick} onFileClick={onFileClick} />
                                    ) : (
                                    <li key={task.id} className="flex flex-col gap-2">
                                        {task.type === "thinking" ? (
                                        <Markdown
                                            className="text-gray-600 text-sm leading-relaxed"
                                            onImageClick={onImageClick}
                                            onFileClick={onFileClick}
                                        >
                                            {task.payload.text}
                                        </Markdown>
                                        ) : (
                                        <div className="bg-gray-50/50 rounded-xl p-3 border border-gray-100">
                                            <ToolCallView task={task} onImageClick={onImageClick} />
                                        </div>
                                        )}
                                    </li>
                                    )
                                );
                            })()}
                          </ul>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              );
            })}
          </div>
        </main>
      </div>

      {/* Final Report Step */}
      {reportStep && (
        <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col gap-4 rounded-2xl border border-gray-200 bg-white p-6 shadow-sm"
        >
          <div className="flex items-center gap-2 mb-2 text-primary">
             <div className="h-1 w-4 bg-primary rounded-full" />
             <span className="text-xs font-bold uppercase tracking-wider">最终分析报告</span>
          </div>
          <Markdown onImageClick={onImageClick} onFileClick={onFileClick}>
            {reportStep.tasks[0]?.type === "thinking"
              ? reportStep.tasks[0].payload.text
              : ""}
          </Markdown>
        </motion.div>
      )}
    </div>
  );
}

function PlanTaskView({ task, onImageClick, onFileClick }: { task: ThinkingTask; onImageClick?: (url: string) => void; onFileClick?: (url: string, name: string) => void; }) {
  const planData = useMemo(() => {
    const text = task.payload.text?.trim() || "";
    if (text.startsWith('{') || text.includes('"thought"') || text.includes('"steps"')) {
      try {
          const parsed = parse(text);
          if (parsed && typeof parsed === 'object') {
              return {
                  isJson: true,
                  title: parsed.title,
                  steps: Array.isArray(parsed.steps) ? parsed.steps : [],
                  thought: parsed.thought
              };
          }
      } catch (e) {}
    }
    return { isJson: false };
  }, [task.payload.text]);
  
  const [showReason, setShowReason] = useState(false);
  const reason = planData.thought || task.payload.reason;
  
  // If it looks like JSON but parsing is still incomplete or failing, 
  // we try to hide the raw JSON and show a loading state or partial content.
  const isLikelyJson = task.payload.text?.trim().startsWith('{');

  if (!planData.isJson && !isLikelyJson) {
      return (
        <li className="flex flex-col gap-2">
            <Markdown className="text-gray-600 text-sm leading-relaxed" onImageClick={onImageClick} onFileClick={onFileClick}>
                {task.payload.text}
            </Markdown>
        </li>
      );
  }

  return (
    <li key={task.id} className="flex flex-col gap-4">
      {(reason || (isLikelyJson && !planData.isJson)) && (
        <div className="overflow-hidden rounded-xl border border-gray-100 bg-gray-50/30">
          <button
            className="flex w-full items-center gap-2 px-3 py-2 text-[11px] font-bold text-gray-500 hover:bg-gray-100/50 transition-colors"
            onClick={() => setShowReason(!showReason)}
          >
            <Atom className={cn("h-3.5 w-3.5 text-blue-500", !showReason && "opacity-50")} />
            <span>深度思考过程</span>
            <div className="ml-auto opacity-50">
                {showReason ? <UpOutlined className="text-[8px]" /> : <DownOutlined className="text-[8px]" />}
            </div>
          </button>
          <AnimatePresence>
            {showReason && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
              >
                <div className="px-4 pb-3 pt-1">
                    <Markdown 
                      className="text-xs text-gray-500 italic border-l-2 border-blue-100 pl-3 leading-relaxed"
                      onImageClick={onImageClick}
                      onFileClick={onFileClick}
                    >
                      {reason || "正在规划任务路径..."}
                    </Markdown>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      )}

      <div className="flex flex-col gap-3">
        {planData.title && (
            <h4 className="text-base font-bold text-gray-900 px-1 border-l-4 border-primary pl-3">
                {planData.title}
            </h4>
        )}
        
        <div className="grid gap-3">
            {planData.steps?.map((step: any, idx: number) => (
                <div key={idx} className="group relative flex flex-col gap-2 rounded-xl border border-blue-100/50 bg-blue-50/10 p-4 transition-all hover:bg-blue-50/20 hover:shadow-sm">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-blue-100 text-[10px] font-bold text-blue-600">
                                {idx + 1}
                            </span>
                            <span className="text-[10px] font-bold uppercase tracking-wider text-blue-400">
                                {getStepName({ agentName: step.agent_name || step.agentName } as any)}
                            </span>
                        </div>
                    </div>
                    
                    <div className="flex flex-col gap-1">
                        {step.title && <div className="text-sm font-bold text-gray-800">{step.title}</div>}
                        {step.description && <div className="text-xs text-gray-500 leading-relaxed">{step.description}</div>}
                    </div>

                    {step.note && (
                        <div className="mt-1 flex items-start gap-1.5 rounded-lg bg-white/50 p-2 text-[10px] text-gray-400 border border-gray-100/50">
                            <span className="font-bold text-blue-300">NOTE:</span>
                            <span>{step.note}</span>
                        </div>
                    )}
                </div>
            ))}
            {isLikelyJson && planData.steps.length === 0 && !planData.title && (
                <div className="flex items-center gap-2 px-4 py-8 text-gray-400 text-sm italic">
                    <div className="h-2 w-2 rounded-full bg-blue-400 animate-pulse" />
                    正在生成执行计划...
                </div>
            )}
        </div>
      </div>
    </li>
  );
}

function getStepName(step: WorkflowStep) {
  switch (step.agentName) {
    case "browser":
      return "网页浏览交互";
    case "coder":
      return "代码编写与执行";
    case "file_manager":
      return "本地文件管理";
    case "planner":
      return "任务目标规划";
    case "researcher":
      return "互联网信息检索";
    case "supervisor":
      return "策略评估";
    case "data_analyst":
      return "数据分析";
    case "knowledge":
      return "私有知识库查询";
    case "coordinator":
      return "多代理协同";
    case "vision":
      return "视觉多模态分析";
    case "file_analyst":
      return "文件分析";
    default:
      return step.agentName;
  }
}
