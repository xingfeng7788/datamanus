"use client";

import { useEffect, useState, useRef, useCallback, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { getGraphData } from "~/core/api/admin";
import { Loader2, ArrowLeft, Maximize2, ZoomIn, ZoomOut, RefreshCw, Info, X } from "lucide-react";
import dynamic from "next/dynamic";
import { motion, AnimatePresence } from "framer-motion";

// Dynamically import ForceGraph2D to avoid SSR issues
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => <div className="flex items-center justify-center h-full text-slate-400">Loading Graph Engine...</div>
});

function KnowledgeGraphExplorerContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const idParam = searchParams.get("id");
  const id = idParam ? Number(idParam) : 0;
  
  const [data, setData] = useState<{ nodes: any[], links: any[] }>({ nodes: [], links: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [selectedLink, setSelectedLink] = useState<any>(null);
  
  // Graph Ref
  const fgRef = useRef<any>();

  const fetchData = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      const res = await getGraphData(id);
      setData(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (id) fetchData();
  }, [id, fetchData]);

  const handleNodeClick = (node: any) => {
    setSelectedNode(node);
    setSelectedLink(null);
    
    // Zoom to node
    if (fgRef.current) {
        fgRef.current.centerAt(node.x, node.y, 1000);
        fgRef.current.zoom(3, 2000);
    }
  };

  const handleLinkClick = (link: any) => {
      setSelectedLink(link);
      setSelectedNode(null);
  };

  const handleBackgroundClick = () => {
      setSelectedNode(null);
      setSelectedLink(null);
  };
  
  const zoomIn = () => {
      if (fgRef.current) {
          fgRef.current.zoom(fgRef.current.zoom() * 1.2, 400);
      }
  };
  
  const zoomOut = () => {
      if (fgRef.current) {
          fgRef.current.zoom(fgRef.current.zoom() / 1.2, 400);
      }
  };
  
  const fitView = () => {
      if (fgRef.current) {
          fgRef.current.zoomToFit(400, 20);
      }
  };

  if (error) return (
      <div className="flex flex-col items-center justify-center h-screen bg-slate-50 text-slate-900">
          <div className="p-4 bg-red-50 text-red-600 rounded-xl border border-red-100 flex items-center gap-2 mb-4">
              <Info className="h-5 w-5" />
              {error}
          </div>
          <button onClick={() => router.back()} className="px-4 py-2 bg-slate-900 text-white rounded-lg">Go Back</button>
      </div>
  );

  if (!id) return (
      <div className="flex flex-col items-center justify-center h-screen bg-slate-50 text-slate-900">
          <div className="text-slate-500">No Graph ID provided.</div>
          <button onClick={() => router.back()} className="mt-4 px-4 py-2 bg-slate-900 text-white rounded-lg">Go Back</button>
      </div>
  );

  return (
    <div className="flex h-screen w-full bg-[#1e1e1e] text-slate-200 overflow-hidden relative font-sans">
        {/* Header */}
        <div className="absolute top-0 left-0 right-0 z-20 bg-[#252526] border-b border-[#3e3e42] h-14 flex items-center justify-between px-4 shadow-md">
            <div className="flex items-center gap-3">
                <button onClick={() => router.back()} className="p-2 hover:bg-[#3e3e42] rounded-md text-slate-400 hover:text-white transition-colors">
                    <ArrowLeft className="h-5 w-5" />
                </button>
                <div className="flex flex-col">
                    <h1 className="text-sm font-bold text-white leading-tight">Graph Explorer</h1>
                    <span className="text-[10px] text-slate-400 font-mono">ID: {id} • {data.nodes.length} Nodes • {data.links.length} Relationships</span>
                </div>
            </div>
            
            <div className="flex items-center gap-2">
                <div className="flex bg-[#3e3e42] rounded-md p-1 gap-1">
                    <button onClick={zoomOut} className="p-1.5 hover:bg-[#505055] rounded text-slate-300" title="Zoom Out"><ZoomOut className="h-4 w-4" /></button>
                    <button onClick={fitView} className="p-1.5 hover:bg-[#505055] rounded text-slate-300" title="Fit View"><Maximize2 className="h-4 w-4" /></button>
                    <button onClick={zoomIn} className="p-1.5 hover:bg-[#505055] rounded text-slate-300" title="Zoom In"><ZoomIn className="h-4 w-4" /></button>
                </div>
                <button onClick={fetchData} className="p-2 hover:bg-[#3e3e42] rounded-md text-slate-400 hover:text-white transition-colors" title="Reload Data">
                    <RefreshCw className={`h-5 w-5 ${loading ? 'animate-spin' : ''}`} />
                </button>
            </div>
        </div>

        {/* Main Canvas */}
        <div className="absolute inset-0 top-14 bg-[#1e1e1e]">
            {loading ? (
                <div className="flex h-full items-center justify-center">
                    <div className="flex flex-col items-center gap-3">
                        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
                        <span className="text-sm text-slate-500">Loading graph data...</span>
                    </div>
                </div>
            ) : data.nodes.length === 0 ? (
                <div className="flex h-full items-center justify-center text-slate-500">
                    No nodes found in this graph.
                </div>
            ) : (
                <ForceGraph2D
                    ref={fgRef}
                    graphData={data}
                    nodeLabel="label"
                    nodeColor={node => node.color || '#3b82f6'}
                    nodeVal="val"
                    linkColor={() => '#555'}
                    linkDirectionalArrowLength={3.5}
                    linkDirectionalArrowRelPos={1}
                    onNodeClick={handleNodeClick}
                    onLinkClick={handleLinkClick}
                    onBackgroundClick={handleBackgroundClick}
                    cooldownTicks={100}
                    d3AlphaDecay={0.02}
                    d3VelocityDecay={0.3}
                />
            )}
        </div>

        {/* Details Sidebar (Neo4j Style) */}
        <AnimatePresence>
            {(selectedNode || selectedLink) && (
                <motion.div 
                    initial={{ x: 400, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    exit={{ x: 400, opacity: 0 }}
                    transition={{ type: "spring", stiffness: 300, damping: 30 }}
                    className="absolute top-14 right-0 bottom-0 w-80 bg-[#252526] border-l border-[#3e3e42] shadow-2xl overflow-y-auto z-30"
                >
                    <div className="p-4 border-b border-[#3e3e42] flex justify-between items-start sticky top-0 bg-[#252526] z-10">
                        <div>
                            <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500 block mb-1">
                                {selectedNode ? "Node Details" : "Relationship Details"}
                            </span>
                            <h2 className="text-lg font-bold text-white break-words">
                                {selectedNode ? (
                                    <span className="flex items-center gap-2">
                                        <span className="w-3 h-3 rounded-full" style={{ backgroundColor: selectedNode.color }} />
                                        {selectedNode.properties.name || selectedNode.id}
                                    </span>
                                ) : (
                                    <span className="flex items-center gap-2 text-slate-300">
                                        <span className="text-xs bg-[#3e3e42] px-2 py-0.5 rounded">TYPE</span>
                                        {selectedLink.type}
                                    </span>
                                )}
                            </h2>
                        </div>
                        <button onClick={() => { setSelectedNode(null); setSelectedLink(null); }} className="text-slate-500 hover:text-white transition-colors">
                            <X className="h-5 w-5" />
                        </button>
                    </div>
                    
                    <div className="p-4 space-y-6">
                        {selectedNode && (
                            <>
                                <div>
                                    <h3 className="text-xs font-bold text-slate-500 uppercase mb-2">Labels</h3>
                                    <div className="flex flex-wrap gap-2">
                                        {selectedNode.labels.map((label: string) => (
                                            <span key={label} className="px-2 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-md border border-blue-500/30">
                                                {label}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                                
                                <div>
                                    <h3 className="text-xs font-bold text-slate-500 uppercase mb-2">Properties</h3>
                                    <div className="bg-[#1e1e1e] rounded-lg border border-[#3e3e42] overflow-hidden">
                                        {Object.entries(selectedNode.properties).map(([key, value], i) => (
                                            <div key={key} className={`flex flex-col p-3 ${i !== 0 ? 'border-t border-[#3e3e42]' : ''}`}>
                                                <span className="text-[10px] text-slate-500 font-mono mb-1">{key}</span>
                                                <span className="text-sm text-slate-300 font-mono break-all whitespace-pre-wrap">
                                                    {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                                                </span>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            </>
                        )}
                        
                        {selectedLink && (
                            <div>
                                <h3 className="text-xs font-bold text-slate-500 uppercase mb-2">Properties</h3>
                                <div className="bg-[#1e1e1e] rounded-lg border border-[#3e3e42] overflow-hidden">
                                    {Object.keys(selectedLink.properties).length > 0 ? (
                                        Object.entries(selectedLink.properties).map(([key, value], i) => (
                                            <div key={key} className={`flex flex-col p-3 ${i !== 0 ? 'border-t border-[#3e3e42]' : ''}`}>
                                                <span className="text-[10px] text-slate-500 font-mono mb-1">{key}</span>
                                                <span className="text-sm text-slate-300 font-mono break-all whitespace-pre-wrap">
                                                    {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                                                </span>
                                            </div>
                                        ))
                                    ) : (
                                        <div className="p-3 text-sm text-slate-600 italic">No properties</div>
                                    )}
                                </div>
                            </div>
                        )}
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    </div>
  );
}

export default function KnowledgeGraphExplorer() {
  return (
    <Suspense fallback={<div className="flex h-screen w-full items-center justify-center bg-[#1e1e1e] text-slate-400">Loading...</div>}>
      <KnowledgeGraphExplorerContent />
    </Suspense>
  );
}