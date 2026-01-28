'use client'

import { useRef, useEffect, memo, useCallback } from 'react';
import { User, Sun } from 'lucide-react';
import { useChatRecordStore, useSentioBasicStore } from '~/lib/store/sentio';
import { CHAT_ROLE, ChatMessage } from '~/lib/protocol';
import { Card, CardBody, Spinner } from '../ui-stub';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm'
import clsx from 'clsx';
import { WorkflowProgressView } from '~/app/_components/WorkflowProgressView';

const ChatThink = memo(({message, thinking}: {message: string, thinking: boolean}) => {
    const { showThink } = useSentioBasicStore();
    const ThinkMessage = () => {
        return (
            <div className='flex flex-col gap-1'>
                <p className='text-2xl'>🤔</p>
                <Markdown
                    className='text-gray-400 text-sm border-l-2 px-2 border-gray-400'
                    remarkPlugins={[remarkGfm]}
                >
                    {message.replace(/\\n/g, "  \n")}
                </Markdown>
            </div>
        )
    }
    const Thinking = useCallback(() => {
        return (
            thinking ?
            <div className='flex flex-row gap-1 items-center overflow-hidden'>
                <p className='text-2xl'>🤔</p>
                <p>Thinking...</p>
                <Spinner color='warning' variant="dots" />
            </div>
            :
            <></>
        )
    }, [thinking]);

    return (
        showThink? <ThinkMessage /> : <Thinking />
    )
});

const isWorkflowComplex = (workflow: any) => {
    if (!workflow || !workflow.steps) return false;
    const complexAgents = ['browser', 'coder', 'researcher', 'data_analyst', 'vision', 'file_manager', 'supervisor', 'planner'];
    return workflow.steps.some((step: any) => complexAgents.includes(step.agentName));
}

export const ChatRecord = () => {
    const chatbotRef = useRef<HTMLDivElement>(null);
    const { chatRecord, clearChatRecord } = useChatRecordStore();
    useEffect(() => {
        // 聊天滚动条到底部
        if (chatbotRef.current) {
            const container = chatbotRef.current;
            // Only auto-scroll if user is already near the bottom (within 150px)
            const isNearBottom = container.scrollHeight - container.scrollTop - container.clientHeight < 150;
            
            if (isNearBottom) {
                container.scrollTop = container.scrollHeight + 100;
            }
        }
    }, [chatRecord]);

    useEffect(() => {
        // 新窗口清空聊天记录
        clearChatRecord();
    }, []);
    return (
        <div className='flex-1 min-h-0 flex flex-col w-full max-w-5xl mx-auto space-y-6 p-4 md:p-6 overflow-y-auto no-scrollbar z-10' ref={chatbotRef}>
            {
                chatRecord.map((message: ChatMessage, index: number) => (
                    <div key={index} className="w-full">
                        <div className={clsx(
                            "flex gap-3 items-start",
                            message.role == CHAT_ROLE.HUMAN ? "flex-row-reverse" : "flex-row"
                        )}>
                            <div className={clsx(
                                "flex-shrink-0 w-11 h-11 rounded-full flex items-center justify-center shadow-lg transition-all duration-300 hover:scale-110",
                                message.role == CHAT_ROLE.HUMAN
                                    ? "bg-gradient-to-br from-blue-400 to-blue-600 text-white shadow-blue-500/30"
                                    : "bg-gradient-to-br from-yellow-400 to-orange-500 text-white shadow-yellow-500/30"
                            )}>
                                {message.role == CHAT_ROLE.HUMAN ? <User className='size-6' /> : <Sun className='size-6' />}
                            </div>
                            <Card className={clsx(
                                "border border-gray-200 shadow-xl transition-all duration-300 hover:shadow-2xl hover:scale-[1.01]",
                                message.role == CHAT_ROLE.HUMAN
                                    ? "bg-gradient-to-br from-blue-50 to-blue-100"
                                    : "bg-white",
                                (message.role == CHAT_ROLE.AI && message.workflow && message.workflow.steps.length > 0 && isWorkflowComplex(message.workflow))
                                    ? "max-w-4xl w-full"
                                    : "max-w-[85%] md:max-w-lg"
                                )}
                            >
                                <CardBody className='p-4 md:p-5 flex flex-col gap-3'>
                                    {/* Workflow 展示 */}
                                    {message.role == CHAT_ROLE.AI && message.workflow && message.workflow.steps.length > 0 && isWorkflowComplex(message.workflow) && (
                                        <div className="mb-2">
                                            <WorkflowProgressView 
                                                workflow={message.workflow} 
                                                isLive={index === chatRecord.length - 1} 
                                                className="border-none shadow-none bg-transparent"
                                            />
                                        </div>
                                    )}

                                    {/* 思考内容展示 */
                                        message.role == CHAT_ROLE.AI &&
                                        message.think && <ChatThink message={message.think} thinking={message.content.length == 0 && index == chatRecord.length - 1}/>
                                    }
                                    {/* 回复内容展示 */}
                                    {/*这里将\n替换为 两个空格 + \n 是为了兼容Markdown的语法 */}
                                    {/* 如果已经有 reporter 步骤（Final Report），则隐藏重复的 content，除非 workflow 很简单 */}
                                    {(!message.workflow?.steps?.some((s: any) => s.agentName === 'reporter') || !isWorkflowComplex(message.workflow)) && (
                                        <Markdown remarkPlugins={[remarkGfm]}>{message.content.replace(/\\n/g, "  \n")}</Markdown>
                                    )}
                                </CardBody>
                            </Card>
                        </div>
                    </div>
                ))
            }
        </div>
    )
}
