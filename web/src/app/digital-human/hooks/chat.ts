import { useEffect, useRef, useState } from "react";
import {
    useChatRecordStore,
    useSentioAgentStore,
    useSentioTtsStore,
    useSentioBasicStore,
} from "~/lib/store/sentio";
import { CHAT_ROLE, EventResponse, STREAMING_EVENT_TYPE } from "~/lib/protocol";
import { Live2dManager } from '~/lib/live2d/live2dManager';
import { SENTIO_TTS_PUNC } from '~/lib/constants';
import { base64ToArrayBuffer, ttsTextPreprocess } from '~/lib/func';
import { convertMp3ArrayBufferToWavArrayBuffer } from "~/lib/utils/audio";
import {
    api_tts_infer,
    api_agent_stream,
} from '~/lib/api/server';
import { SENTIO_RECODER_MIN_TIME, SENTIO_RECODER_MAX_TIME, SENTIO_TTS_SENTENCE_LENGTH_MIN } from "~/lib/constants";
import { Workflow, WorkflowStep, WorkflowTask } from "~/core/workflow";

export function useAudioTimer() {
    // 时间记录
    const startTime = useRef(new Date());
    const toast = (message: string) => {
        console.warn(message);
    }
    const startAudioTimer = () => {
        startTime.current = new Date();
    }
    const stopAudioTimer = (): boolean => {
        const duration = new Date().getTime() - startTime.current.getTime();
        if (duration < SENTIO_RECODER_MIN_TIME) {
            toast(`Recording time < ${SENTIO_RECODER_MIN_TIME}`);
        } else if (duration > SENTIO_RECODER_MAX_TIME) {
            toast(`Recording time > ${SENTIO_RECODER_MAX_TIME}`);
        } else {
            return true;
        }
        return false;
    }

    return { startAudioTimer, stopAudioTimer }
}

// 根据断句符号找到第一个断句
const findPuncIndex = (content: string, beginIndex: number) => {
    let latestIndex = -1;
    // 找最近的断句标点符号
    for (let i = 0; i < SENTIO_TTS_PUNC.length; i++) {
        const index = content.indexOf(SENTIO_TTS_PUNC[i], beginIndex);
        if (index > beginIndex) {
            if (latestIndex < 0 || index < latestIndex) {
                latestIndex = index;
            }
        }
    }
    return latestIndex;
}

export function useChatWithAgent() {
    const [ chatting, setChatting ] = useState(false);
    const { engine: agentEngine, settings: agentSettings } = useSentioAgentStore();
    const { engine: ttsEngine, settings: ttsSettings } = useSentioTtsStore();
    const { sound } = useSentioBasicStore();

    const { addChatRecord, updateLastRecord } = useChatRecordStore();
    const controller = useRef<AbortController | null>(null);
    const conversationId = useRef<string>("");
    const messageId = useRef<string>("");

    const abort = () => {
        setChatting(false);
        // 停止音频播放
        Live2dManager.getInstance().stopAudio();
        if (controller.current) {
            controller.current.abort("abort");
            controller.current = null;
        }
    }

    const chatWithAgent = (
        message: string, 
        postProcess?: (conversation_id: string, message_id: string, think: string, content: string) => void
    ) => {
        addChatRecord({ role: CHAT_ROLE.HUMAN, think: "", content: message });
        // Initial AI message placeholder
        addChatRecord({ role: CHAT_ROLE.AI, think: "", content: "...", workflow: undefined });
        
        controller.current = new AbortController();
        setChatting(true);
        
        let agentResponse = "";
        let agentThink = "";
        let agentDone = true;
        
        // Workflow state tracking
        let currentWorkflow: Workflow = {
            id: `wf-${Date.now()}`,
            name: "Digital Human Workflow",
            steps: [],
        };

        const updateWorkflow = (event: string, dataStr: string) => {
            try {
                const eventObj = JSON.parse(dataStr);
                const data = eventObj.data;
                
                switch (event) {
                    case "start_of_workflow":
                        currentWorkflow.id = data.workflow_id || currentWorkflow.id;
                        break;
                    
                    case "start_of_agent": {
                        // Create new step
                        const step: WorkflowStep = {
                            id: data.agent_id || `step-${Date.now()}`,
                            title: data.agent_name,
                            agentName: data.agent_name,
                            status: "running",
                            tasks: [],
                        };
                        currentWorkflow.steps.push(step);
                        break;
                    }

                    case "end_of_agent": {
                        // Mark last step as completed
                        const lastStep = currentWorkflow.steps[currentWorkflow.steps.length - 1];
                        if (lastStep && lastStep.agentName === data.agent_name) {
                            lastStep.status = "completed";
                        }
                        break;
                    }

                    case "tool_call": {
                        const lastStep = currentWorkflow.steps[currentWorkflow.steps.length - 1];
                        if (lastStep) {
                            const task: WorkflowTask = {
                                id: data.tool_call_id,
                                type: "tool_call",
                                state: "pending",
                                payload: {
                                    toolName: data.tool_name,
                                    input: data.tool_input,
                                }
                            };
                            lastStep.tasks.push(task);
                        }
                        break;
                    }

                    case "tool_call_result": {
                        const lastStep = currentWorkflow.steps[currentWorkflow.steps.length - 1];
                        if (lastStep) {
                            const task = lastStep.tasks.find(t => t.id === data.tool_call_id);
                            if (task && task.type === "tool_call") {
                                task.state = "success";
                                task.payload.output = data.tool_result;
                            }
                        }
                        break;
                    }

                    case "message": {
                        // Handling thinking or partial messages within a step
                        const delta = data.delta || {};
                        const lastStep = currentWorkflow.steps[currentWorkflow.steps.length - 1];
                        
                        if (lastStep) {
                            // Check if we have an active thinking task
                            let thinkingTask = lastStep.tasks.find(t => t.type === "thinking" && t.state === "pending");
                            
                            if (delta.reasoning_content) {
                                if (!thinkingTask) {
                                    thinkingTask = {
                                        id: `think-${Date.now()}`,
                                        type: "thinking",
                                        state: "pending",
                                        payload: { reason: "" }
                                    };
                                    lastStep.tasks.push(thinkingTask);
                                }
                                if (thinkingTask.type === "thinking") {
                                    thinkingTask.payload.reason = (thinkingTask.payload.reason || "") + delta.reasoning_content;
                                }
                            }
                            
                            // If we have content but it's not the final answer yet (e.g. planner output)
                            if (delta.content) {
                                 if (!thinkingTask) {
                                    thinkingTask = {
                                        id: `think-${Date.now()}`,
                                        type: "thinking",
                                        state: "pending",
                                        payload: { text: "" }
                                    };
                                    lastStep.tasks.push(thinkingTask);
                                }
                                if (thinkingTask.type === "thinking") {
                                    thinkingTask.payload.text = (thinkingTask.payload.text || "") + delta.content;
                                }
                            }
                        }
                        break;
                    }
                }
                
                // Update chat record with new workflow state
                // We create a new object reference to trigger re-renders
                updateLastRecord({ 
                    role: CHAT_ROLE.AI, 
                    think: agentThink, 
                    content: agentResponse,
                    workflow: { ...currentWorkflow, steps: [...currentWorkflow.steps] }
                });

            } catch (e) {
                // Ignore parsing errors for non-JSON data
            }
        };

        const agentCallback = (response: EventResponse) => {
            const event = response.event;
            const data = response.data;
            
            // Process workflow events
            // These come as custom events or within the stream
            if (Object.values(STREAMING_EVENT_TYPE).includes(event as any)) {
                 // For standard events, we might need to check if data is JSON workflow event
                 // But typically our backend sends specific events.
                 // Wait, the backend yields: start_of_agent, etc. as keys?
                 // No, the backend protocol wraps everything in `event: type \n data: ...`
                 // In `src/api/digital_human.py`, we see it yielding `eventStreamText`, `eventStreamThink` etc.
                 // BUT for workflow events (start_of_agent), it was yielding them raw in `run_agent_workflow` 
                 // and we captured them in `execution_events` but NOT yielding them to the stream in `digital_human.py`
                 // EXCEPT for message content.
                 
                 // Ah! I need to update the backend to yield these workflow events to the frontend!
                 // Currently `src/api/digital_human.py` consumes them but only yields TEXT/THINK/AUDIO/ID.
                 // It does NOT yield `start_of_agent` etc. to the client.
                 // I need to fix the backend first.
                 
                 // However, let's assume the backend WILL send them.
                 // The frontend protocol `STREAMING_EVENT_TYPE` does not have `START_OF_AGENT` etc.
                 // It has `TASK` which might be generic? Or I should add `WORKFLOW` event type?
                 // Or just overload `TEXT` or `TASK`?
                 
                 // Let's look at `digital_human.py` again.
                 // It loops `run_agent_workflow`.
                 // It checks `if event["event"] == "message"`.
                 // It has `elif event["event"] == "start_of_agent": pass`.
                 
                 // So currently the frontend receives NOTHING about workflow structure.
                 
            }
            
            switch (event) {
                case STREAMING_EVENT_TYPE.CONVERSATION_ID:
                    conversationId.current = data;
                    break;
                case STREAMING_EVENT_TYPE.MESSAGE_ID:
                    messageId.current = data;
                    break;
                case STREAMING_EVENT_TYPE.THINK:
                    agentThink += data;
                    updateLastRecord({ role: CHAT_ROLE.AI, think: agentThink, content: agentResponse, workflow: currentWorkflow });
                    break;
                case STREAMING_EVENT_TYPE.TEXT:
                    agentResponse += data;
                    updateLastRecord({ role: CHAT_ROLE.AI, think: agentThink, content: agentResponse, workflow: currentWorkflow });
                    if (agentDone) {
                        agentDone = false;
                    }
                    break;
                case STREAMING_EVENT_TYPE.AUDIO:
                    if (sound) {
                        const audioData = base64ToArrayBuffer(data);
                        convertMp3ArrayBufferToWavArrayBuffer(audioData).then((buffer) => {
                            Live2dManager.getInstance().pushAudioQueue(buffer);
                        });
                    }
                    break;
                
                // Add handling for generic workflow events if we piggyback on TASK or a new type
                case STREAMING_EVENT_TYPE.TASK:
                    // Using TASK event to transport workflow updates
                    updateWorkflow(JSON.parse(data).event, data); 
                    break;

                case STREAMING_EVENT_TYPE.ERROR:
                    console.error(data);
                    break;
                case STREAMING_EVENT_TYPE.DONE:
                    if (postProcess) {
                        postProcess(conversationId.current, messageId.current, agentThink, agentResponse);
                    }
                    // 延迟设置 chatting 为 false，等待音频播放完成
                    const checkAudioComplete = () => {
                        const live2dManager = Live2dManager.getInstance();
                        // 检查是否还在播放或队列中还有音频
                        if (live2dManager.isAudioPlaying() || live2dManager.getAudioQueueLength() > 0) {
                            // 继续等待
                            setTimeout(checkAudioComplete, 100);
                        } else {
                            // 音频播放完成，设置 chatting 为 false
                            setChatting(false);
                        }
                    };
                    // 延迟 200ms 开始检查，给音频数据一些处理时间
                    setTimeout(checkAudioComplete, 200);
                    break;
                default:
                    break;
            }
        }
        
        const agentErrorCallback = (error: Error) => {
            agentDone = true;
            setChatting(false);
        }
        api_agent_stream(agentEngine, agentSettings, message, conversationId.current, controller.current.signal, agentCallback, agentErrorCallback);
    }

    const chat = (
        message: string,
        postProcess?: (conversation_id: string, message_id: string, think: string, content: string) => void
    ) => {
        abort();
        chatWithAgent(message, postProcess);
    }

    useEffect(() => {
        conversationId.current = "";
        return () => {
            abort();
        }
    }, [agentEngine, agentSettings])

    return { chat, abort, chatting, conversationId };
}
