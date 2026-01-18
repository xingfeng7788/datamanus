import { nanoid } from "nanoid";
import { Message, WorkflowMessage, TextMessage } from "../messaging";
import { Workflow, WorkflowStep, AgenticStep, WorkflowEngine } from "../workflow";
import { ChatEvent } from "../api";

export async function parseHistoryContent(rawContent: string, messageId: string, role: string, report?: string | null, createdAt?: string): Promise<Message[]> {
    const messages: Message[] = [];

    // 1. Handle User Message
    if (role === "user") {
        let content = rawContent;
        let files: { name: string; url: string; type: "image" | "file" }[] = [];
        try {
            if (content.startsWith("[") || content.startsWith("{")) {
                const parsed = JSON.parse(content);
                if (Array.isArray(parsed)) {
                    content = parsed.filter((item: any) => item.type === "text").map((item: any) => item.text || "").join("\n");
                    
                    const mediaItems = parsed.filter((item: any) => item.type === "image" || item.type === "image_url" || item.type === "file");
                    files = mediaItems.map((item: any) => {
                        let url = item.url || item.image_url;
                        if (typeof url !== 'string' && url?.url) url = url.url;
                        
                        let type = "image";
                        if (item.type === "file") {
                            type = "file";
                        } else if (item.type === "image" || item.type === "image_url") {
                            type = "image";
                        } else {
                            // Fallback based on extension if needed, or default to file
                            const ext = typeof url === 'string' ? url.split('.').pop()?.toLowerCase() : "";
                            if (ext && ['csv', 'xlsx', 'xls', 'pdf', 'txt', 'md', 'json', 'zip'].includes(ext)) {
                                type = "file";
                            }
                        }

                        return {
                            name: item.file_name || (type === "image" ? "image" : "file"),
                            url: url,
                            type: type as "image" | "file"
                        };
                    });
                }
            }
        } catch (e) {
            // Ignore
        }
        return [{
            id: messageId,
            role: "user",
            type: "text",
            content: content,
            files: files.length > 0 ? files : undefined,
            created_at: createdAt
        }];
    }

    // 2. Handle Assistant Message
    
    // 2a. Try New Format (Event Log)
    let events: ChatEvent[] | null = null;
    try {
        if (rawContent.startsWith("[")) {
            const parsed = JSON.parse(rawContent);
            if (Array.isArray(parsed) && parsed.length > 0 && parsed[0].event) {
                events = parsed.map((e: any) => ({
                    type: e.event,
                    data: e.data
                })) as ChatEvent[];
            }
        }
    } catch (e) {}

    if (events) {
        const engine = new WorkflowEngine();
        const startEvent = events.find(e => e.type === "start_of_workflow");
        const firstAgentEvent = events.find(e => e.type === "start_of_agent");

        let actualStart = startEvent;
        if (!actualStart && firstAgentEvent) {
            let workflowId = nanoid();
            if (firstAgentEvent.data && typeof firstAgentEvent.data.agent_id === 'string') {
                 const parts = firstAgentEvent.data.agent_id.split('_');
                 if (parts.length > 0 && parts[0]) workflowId = parts[0];
            }
            actualStart = {
                type: "start_of_workflow",
                data: { workflow_id: workflowId, input: [{ content: "Chat History" }] }
            } as any;
        }
        
        if (actualStart) {
            let workflow = engine.start(actualStart as any);
            async function* eventStream() {
                for (const e of events!) yield e;
            }
            for await (const updatedWorkflow of engine.run(eventStream())) {
                workflow = updatedWorkflow;
            }
            
            // Determine if we should show the workflow view
            const hasVisibleSteps = workflow.steps.some(s => s.agentName !== "reporter" && s.agentName !== "coordinator");
            const hasReporter = workflow.steps.some(s => s.agentName === "reporter");

            if (hasVisibleSteps || hasReporter) {
                messages.push({
                    id: messageId + "_workflow",
                    role: "assistant",
                    type: "workflow",
                    content: { workflow },
                    created_at: createdAt
                });
            }

            // Extract coordinator text as separate text messages
            // (Since coordinator steps are hidden in WorkflowProgressView)
            const coordinatorSteps = workflow.steps.filter(s => s.agentName === "coordinator");
            for (const step of coordinatorSteps) {
                const thinking = step.tasks.find(t => t.type === "thinking");
                if (thinking && thinking.payload.text && !thinking.payload.text.includes("handoff")) {
                     messages.push({
                        id: messageId + "_coordinator_" + step.id,
                        role: "assistant",
                        type: "text",
                        content: thinking.payload.text,
                        created_at: createdAt
                     });
                }
            }

            // Note: We DO NOT add a separate TextMessage for reporter because 
            // the reporter agent's output is already rendered inside WorkflowProgressView.
            return messages;
        }
    }

    // 2b. Fallback to Legacy Format
    let planJson: any = null;
    let markdownContent = report || rawContent;

    if (rawContent.trim().startsWith("{")) {
        const parts = rawContent.split("###");
        if (parts.length > 1 && parts[0]) {
            try {
                planJson = JSON.parse(parts[0].trim());
                if (!report) markdownContent = "###" + parts.slice(1).join("###");
            } catch (e) {}
        }
        if (!planJson) {
            try {
                const parsed = JSON.parse(rawContent);
                if (parsed.steps || parsed.thought) {
                    planJson = parsed;
                    if (!report) markdownContent = ""; 
                }
            } catch (e) {}
        }
    }
    
    if (planJson) {
        const workflow: Workflow = {
            id: nanoid(),
            name: planJson.title || "Plan",
            steps: (planJson.steps || []).map((step: any) => ({
                id: nanoid(),
                type: "agentic",
                agentId: step.agent_name || "unknown",
                agentName: step.agent_name || "Agent",
                tasks: [{
                    id: nanoid(),
                    type: "thinking",
                    state: "success",
                    payload: { text: step.title, reason: step.description }
                }]
            })),
            finalState: undefined
        };

        messages.push({
            id: messageId + "_workflow",
            role: "assistant",
            type: "workflow",
            content: { workflow },
            created_at: createdAt
        });
    }

    if (markdownContent && markdownContent.trim()) {
        messages.push({
            id: messageId,
            role: "assistant",
            type: "text",
            content: markdownContent,
            created_at: createdAt
        });
    }

    return messages;
}
