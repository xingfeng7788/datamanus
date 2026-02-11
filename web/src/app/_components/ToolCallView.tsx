import {
  DatabaseOutlined,
  GlobalOutlined,
  LineChartOutlined,
  PythonOutlined,
  ReadOutlined,
  SearchOutlined,
  TableOutlined,
  UnorderedListOutlined,
  FileTextOutlined,
  FolderOpenOutlined,
  FileSearchOutlined,
  ExportOutlined,
} from "@ant-design/icons";
import { LRUCache } from "lru-cache";
import { useMemo } from "react";
import SyntaxHighlighter from "react-syntax-highlighter";
import { docco } from "react-syntax-highlighter/dist/esm/styles/hljs";

import { type ToolCallTask } from "~/core/workflow";
import { cn } from "~/core/utils";

export function ToolCallView({ task, onImageClick }: { task: ToolCallTask; onImageClick?: (url: string) => void }) {
  if (task.payload.toolName === "tavily_search") {
    return <TravilySearchToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "crawl_tool") {
    return <CrawlToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "browser" || task.payload.toolName === "browser_use") {
    return <BrowserToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "python_repl_tool") {
    return <PythonReplToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "bash_tool") {
    return <BashToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "execute_sql_tool") {
    return <SQLToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "export_sql_to_csv_tool") {
    return <ExportSQLToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "list_tables_tool") {
    return <ListTablesToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "list_databases_tool") {
    return <ListDatabasesToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "get_schema_tool") {
    return <GetSchemaToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "create_plot_tool") {
    return <CreatePlotToolCallView task={task as ToolCallTask<any>} onImageClick={onImageClick} />;
  } else if (task.payload.toolName === "retrieve_knowledge_tool") {
    return <KnowledgeToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "list_files") {
    return <ListFilesToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "read_file_content") {
    return <ReadFileContentToolCallView task={task as ToolCallTask<any>} />;
  } else if (task.payload.toolName === "inspect_file") {
    return <InspectFileToolCallView task={task as ToolCallTask<any>} />;
  } else if (
    ["text_to_image_tool", "image_understanding_tool", "image_to_image_tool"].includes(task.payload.toolName)
  ) {
    return <VisionToolCallView task={task as ToolCallTask<any>} />;
  } else if (
    ["text_to_video_tool", "image_to_video_tool", "reference_to_video_tool"].includes(task.payload.toolName)
  ) {
    return <VideoToolCallView task={task as ToolCallTask<any>} />;
  }
  return <div>{task.payload.toolName}</div>;
}

function ListFilesToolCallView({ task }: { task: ToolCallTask<{ extension?: string }> }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <FolderOpenOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">查看可用文件列表 {task.payload.input.extension && <span className="text-gray-500 font-normal">(过滤: {task.payload.input.extension})</span>}</span>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function ReadFileContentToolCallView({ task }: { task: ToolCallTask<{ file_path: string }> }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <FileSearchOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">读取文件内容：&quot;{task.payload.input.file_path}&quot;</span>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function InspectFileToolCallView({ task }: { task: ToolCallTask<{ file_path: string; full_data?: boolean }> }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <FileTextOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">读取文件：&quot;{task.payload.input.file_path}&quot; {task.payload.input.full_data && <span className="text-xs text-blue-500 font-normal">(全量)</span>}</span>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function VisionToolCallView({
  task,
}: {
  task: ToolCallTask<any>;
}) {
  const icon = useMemo(() => {
    return <LineChartOutlined className="h-4 w-4 text-sm" />;
  }, []);

  const title = useMemo(() => {
    switch (task.payload.toolName) {
      case "text_to_image_tool": return "文生图工具";
      case "image_understanding_tool": return "视觉理解工具";
      case "image_to_image_tool": return "图生图工具";
      default: return task.payload.toolName;
    }
  }, [task.payload.toolName]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        {icon}
        <span className="text-sm font-medium">{title}</span>
      </div>
      <div className="mx-4 mt-1 max-h-[200px] overflow-auto rounded-lg border bg-gray-50 p-2 text-xs text-gray-600 italic">
        {JSON.stringify(task.payload.input)}
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
           <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function VideoToolCallView({
  task,
}: {
  task: ToolCallTask<any>;
}) {
  const title = useMemo(() => {
    switch (task.payload.toolName) {
      case "text_to_video_tool": return "文生视频工具";
      case "image_to_video_tool": return "图生视频工具";
      case "reference_to_video_tool": return "参考生视频工具";
      default: return task.payload.toolName;
    }
  }, [task.payload.toolName]);

  const videoUrl = useMemo(() => {
    if (task.state === "success" && task.payload.output) {
      // 尝试从输出中提取视频路径
      const match = task.payload.output.match(/saved to (assets\/[^\s]+\.mp4)/);
      if (match) {
        const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace("/api", "");
        return `${baseUrl}/${match[1]}`;
      }
    }
    return null;
  }, [task.state, task.payload.output]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <LineChartOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">{title}</span>
      </div>
      <div className="mx-4 mt-1 max-h-[200px] overflow-auto rounded-lg border bg-gray-50 p-2 text-xs text-gray-600 italic">
        {JSON.stringify(task.payload.input)}
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 flex flex-col gap-2">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap rounded-lg border bg-white p-2">
            {task.payload.output}
          </pre>
          {videoUrl && (
            <div className="max-w-[600px] overflow-hidden rounded-lg border bg-white shadow-sm">
              <video
                src={videoUrl}
                controls
                className="h-auto w-full"
                onError={(e) => {
                  e.currentTarget.style.display = "none";
                }}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function ExportSQLToolCallView({ task }: { task: ToolCallTask<{ query: string; filename: string }> }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <ExportOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">导出 SQL 结果到文件：&quot;{task.payload.input.filename}&quot;</span>
      </div>
       <div className="mx-4 mt-1 max-h-[200px] overflow-auto rounded-lg border bg-gray-50 p-2">
        <SyntaxHighlighter language="sql" style={docco} customStyle={{ margin: 0, padding: 0 }}>
          {task.payload.input.query}
        </SyntaxHighlighter>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
           <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function SQLToolCallView({
  task,
}: {
  task: ToolCallTask<{ query: string; limit?: number }>;
}) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <div>
          <DatabaseOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          <span className="text-sm font-medium">执行 SQL 查询 {task.payload.input.limit && <span className="text-xs text-gray-500 font-normal">(Limit: {task.payload.input.limit})</span>}</span>
        </div>
      </div>
      <div className="mx-4 mt-1 max-h-[200px] overflow-auto rounded-lg border bg-gray-50 p-2">
        <SyntaxHighlighter language="sql" style={docco} customStyle={{ margin: 0, padding: 0 }}>
          {task.payload.input.query}
        </SyntaxHighlighter>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap">
            {task.payload.output}
          </pre>
        </div>
      )}
    </div>
  );
}

function ListDatabasesToolCallView({ task }: { task: ToolCallTask }) {
  const databases = useMemo(() => {
    try {
      const parsed = JSON.parse(task.payload.output ?? "[]");
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }, [task.payload.output]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <DatabaseOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">查看可用数据库列表</span>
      </div>
      {task.state === "success" && databases.length > 0 ? (
        <div className="mx-4 mt-1 overflow-hidden rounded-lg border bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-xs">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-3 py-2 text-left font-medium text-gray-500">ID</th>
                  <th className="px-3 py-2 text-left font-medium text-gray-500">Name</th>
                  <th className="px-3 py-2 text-left font-medium text-gray-500">Type</th>
                  <th className="px-3 py-2 text-left font-medium text-gray-500">Database</th>
                  <th className="px-3 py-2 text-left font-medium text-gray-500 w-1/3">Comment</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 bg-white">
                {databases.map((db: any, i: number) => (
                  <tr key={i} className="hover:bg-gray-50">
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-gray-900">{db.id ?? '-'}</td>
                    <td className="whitespace-nowrap px-3 py-2 font-bold text-gray-900">{db.name}</td>
                    <td className="whitespace-nowrap px-3 py-2 text-gray-500 uppercase">{db.type}</td>
                    <td className="whitespace-nowrap px-3 py-2 text-gray-900">{db.database}</td>
                    <td className="px-3 py-2 text-gray-500 italic truncate max-w-xs" title={db.comment}>{db.comment || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        task.state === "success" && task.payload.output && (
            <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-white p-2">
            <pre className="text-xs text-gray-700 whitespace-pre-wrap">
                {task.payload.output}
            </pre>
            </div>
        )
      )}
    </div>
  );
}

function ListTablesToolCallView({ task }: { task: ToolCallTask }) {
  return (
    <div className="flex items-center gap-2">
      <TableOutlined className="h-4 w-4 text-sm" />
      <span className="text-sm font-medium">查看数据库-表列表</span>
    </div>
  );
}

function GetSchemaToolCallView({ task, }: { task: ToolCallTask<{ table_name: string }> }) {
  return (
    <div className="flex items-center gap-2">
      <TableOutlined className="h-4 w-4 text-sm" />
      <span className="text-sm font-medium">查看表结构：&quot;{task.payload.input.table_name}&quot;</span>
    </div>
  );
}

function CreatePlotToolCallView({
  task,
  onImageClick,
}: {
  task: ToolCallTask<{ title: string; plot_type: string; filename: string }>;
  onImageClick?: (url: string) => void;
}) {
  const imageUrl = useMemo(() => {
    // Construct URL to the served assets directory
    // Assuming the API serves assets at /assets/
    const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace("/api", "");
    return `${baseUrl}/assets/${task.payload.input.filename}`;
  }, [task.payload.input.filename]);

  const plotTypeName = useMemo(() => {
    switch (task.payload.input.plot_type) {
      case 'line': return '折线图';
      case 'bar': return '柱状图';
      case 'scatter': return '散点图';
      default: return task.payload.input.plot_type;
    }
  }, [task.payload.input.plot_type]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <LineChartOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">
          创建 {plotTypeName}：&quot;{task.payload.input.title}&quot;
        </span>
      </div>
      {task.state === "success" && (
        <div className="mx-4 mt-1 flex flex-col gap-2">
          <div className="text-xs text-green-600">
            图表已保存为 {task.payload.input.filename}
          </div>
          <div className="max-w-[600px] overflow-hidden rounded-lg border bg-white shadow-sm">
            <img
              src={imageUrl}
              alt={task.payload.input.title}
              className={cn("h-auto w-full object-contain", onImageClick && "cursor-zoom-in hover:opacity-90 transition-opacity")}
              onClick={() => onImageClick?.(imageUrl)}
              onError={(e) => {
                e.currentTarget.style.display = "none";
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function KnowledgeToolCallView({
  task,
}: {
  task: ToolCallTask<{ query: string }>;
}) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <ReadOutlined className="h-4 w-4 text-sm" />
        <span className="text-sm font-medium">检索相关知识：&quot;{task.payload.input.query}&quot;</span>
      </div>
      {task.state === "success" && task.payload.output && (
        <div className="mx-4 mt-1 max-h-[300px] overflow-auto rounded-lg border bg-gray-50 p-2 italic text-gray-600 text-xs">
          {task.payload.output}
        </div>
      )}
    </div>
  );
}

function BrowserToolCallView({
  task,
}: {
  task: ToolCallTask<any>;
}) {
  const displayText = useMemo(() => {
    const input = task.payload.input;
    if (input.instruction) return input.instruction;
    if (input.action) {
      let text = input.action;
      if (input.url) text += ` ${input.url}`;
      if (input.text) text += ` "${input.text}"`;
      if (input.index !== undefined) text += ` [${input.index}]`;
      return text;
    }
    return JSON.stringify(input);
  }, [task.payload.input]);

  return (
    <div>
      <div className="flex items-center gap-2">
        <div>
          <GlobalOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          <span className="text-sm">{displayText}</span>
        </div>
      </div>
    </div>
  );
}

const pageCache = new LRUCache<string, string>({ max: 100 });
function CrawlToolCallView({ task }: { task: ToolCallTask<{ url: string }> }) {
  const results = useMemo(() => {
    try {
      return JSON.parse(task.payload.output ?? "") ?? null;
    } catch (error) {
      return null;
    }
  }, [task.payload.output]);
  const title = useMemo(() => {
    return pageCache.get(task.payload.input.url);
  }, [task.payload.input.url]);
  return (
    <div>
      <div className="flex items-center gap-2">
        <div>
          <GlobalOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          <span>正在阅读</span>{" "}
          <a
            className="text-sm font-bold"
            href={task.payload.input.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            &quot;{title ?? task.payload.input.url}&quot;
          </a>
        </div>
      </div>
    </div>
  );
}

function TravilySearchToolCallView({
  task,
}: {
  task: ToolCallTask<{ query: string }>;
}) {
  const results = useMemo(() => {
    try {
      const results = JSON.parse(task.payload.output ?? "") ?? [];
      results.forEach((result: { url: string; title: string }) => {
        pageCache.set(result.url, result.title);
      });
      return results;
    } catch (error) {
      return [];
    }
  }, [task.payload.output]);
  return (
    <div>
      <div className="flex items-center gap-2">
        <div>
          <SearchOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          正在搜索{" "}
          <span className="font-bold">
            &quot;{task.payload.input.query}&quot;
          </span>
        </div>
      </div>
      {task.state !== "pending" && (
        <div className="flex flex-col gap-2 pt-1">
          <div className="flex items-center gap-2">
            <div>
              <UnorderedListOutlined className="h-4 w-4 text-sm" />
            </div>
            <div>
              <span className="text-sm text-gray-500">
                找到 {results.length} 个结果
              </span>
            </div>
          </div>
          <ul className="flex flex-col gap-2 text-sm">
            {results.map((result: { url: string; title: string }) => (
              <li key={result.url} className="list-item list-inside pl-6">
                <a
                  className="flex items-center gap-2"
                  target="_blank"
                  rel="noopener noreferrer"
                  href={result.url}
                >
                  <img
                    className="h-4 w-4 rounded-full bg-slate-100 shadow"
                    src={new URL(result.url).origin + "/favicon.ico"}
                    alt={result.title}
                    onError={(e) => {
                      e.currentTarget.src =
                        "https://perishablepress.com/wp/wp-content/images/2021/favicon-standard.png";
                    }}
                  />
                  {result.title}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function PythonReplToolCallView({
  task,
}: {
  task: ToolCallTask<{ code: string }>;
}) {
  return (
    <div>
      <div className="flex items-center gap-2">
        <div>
          <PythonOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          <span>编写并执行 Python 代码</span>
        </div>
      </div>
      {task.payload.input.code && (
        <div className="min-w[640px] mx-4 mt-2 max-h-[420px] max-w-[640px] overflow-auto rounded-lg border bg-gray-50 p-2">
          <SyntaxHighlighter language="python" style={docco}>
            {task.payload.input.code}
          </SyntaxHighlighter>
        </div>
      )}
    </div>
  );
}

function BashToolCallView({ task }: { task: ToolCallTask<{ cmd: string }> }) {
  return (
    <div>
      <div className="flex items-center gap-2">
        <div>
          <PythonOutlined className="h-4 w-4 text-sm" />
        </div>
        <div>
          <span>
            执行 <a className="font-medium">Bash 命令</a>
          </span>
        </div>
      </div>
      {task.payload.input.cmd && (
        <div
          className="min-w[640px] mx-4 mt-2 max-h-[420px] max-w-[640px] overflow-auto rounded-lg border bg-gray-50 p-2"
          style={{ fontSize: "smaller" }}
        >
          <SyntaxHighlighter language="bash" style={docco}>
            {task.payload.input.cmd}
          </SyntaxHighlighter>
        </div>
      )}
    </div>
  );
}
