"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { getGraphData } from "~/core/api/admin";
import { Loader2, Maximize2, ZoomIn, ZoomOut, RefreshCw, Info, X, Tag, Calendar, Database, FileText, Target, Layers, Crosshair, Search } from "lucide-react";
import dynamic from "next/dynamic";
import { motion, AnimatePresence } from "framer-motion";

// Dynamically import ForceGraph2D to avoid SSR issues
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => <div className="flex items-center justify-center h-full text-slate-400">Loading Graph Engine...</div>
});

interface GraphExplorerModalProps {
    kgId: number;
    isOpen: boolean;
    onClose: () => void;
}

// Helper Hook for Resize Observer
const useDimensions = (ref: any) => {
    const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
    useEffect(() => {
        if (!ref.current) return;
        
        const measure = () => {
             const { width, height } = ref.current.getBoundingClientRect();
             setDimensions({ width, height });
        };
        
        measure();

        const resizeObserver = new ResizeObserver(entries => {
            if (entries[0]) {
                const { width, height } = entries[0].contentRect;
                setDimensions({ width, height });
            }
        });
        resizeObserver.observe(ref.current);
        return () => resizeObserver.disconnect();
    }, [ref, ref.current]); // Add ref.current dependency
    return dimensions;
};

export default function GraphExplorerModal({ kgId, isOpen, onClose }: GraphExplorerModalProps) {
  const [data, setData] = useState<{ nodes: any[], links: any[] }>({ nodes: [], links: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [selectedLink, setSelectedLink] = useState<any>(null);
  
  const [operationLoading, setOperationLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearching, setIsSearching] = useState(false);

  // Graph Ref
  const fgRef = useRef<any>();
  const containerRef = useRef<HTMLDivElement>(null);
  const dimensions = useDimensions(containerRef);

  const fetchData = useCallback(async () => {
    if (!kgId) return;
    setLoading(true);
    setError("");
    try {
      const res = await getGraphData(kgId);
      setData(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [kgId]);

  useEffect(() => {
    if (isOpen && kgId) {
        fetchData();
    } else {
        // Reset state when closed
        setData({ nodes: [], links: [] });
        setSelectedNode(null);
        setSelectedLink(null);
    }
  }, [isOpen, kgId, fetchData]);

  // Auto-center graph when loading completes (Initial load & Focus)
  useEffect(() => {
      if (!loading && data.nodes.length > 0) {
          setTimeout(() => {
              if (fgRef.current) {
                  fgRef.current.zoomToFit(1000, 50);
              }
          }, 500);
      }
  }, [loading, data.nodes.length]);

  const handleNodeClick = (node: any) => {
    setSelectedNode(node);
    setSelectedLink(null);
    
    // Zoom to node (No offset needed as sidebar pushes layout)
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
  
  // Node Actions
  const handleRecenter = () => {
      if (selectedNode && fgRef.current) {
        fgRef.current.centerAt(selectedNode.x, selectedNode.y, 1000);
        fgRef.current.zoom(3, 1000);
      }
  };

  const handleExpandNode = async () => {
      if (!selectedNode) return;
      setOperationLoading(true);
      
      try {
          const newData = await getGraphData(kgId, selectedNode.id, 'expand');
          
          setData(prev => {
              const existingNodeIds = new Set(prev.nodes.map(n => n.id));
              const newNodes = newData.nodes.filter((n: any) => !existingNodeIds.has(n.id));
              
              const existingLinkKeys = new Set(prev.links.map(l => {
                  const s = typeof l.source === 'object' ? l.source.id : l.source;
                  const t = typeof l.target === 'object' ? l.target.id : l.target;
                  return `${s}-${t}-${l.type}`;
              }));
              
              const newLinks = newData.links.filter((l: any) => !existingLinkKeys.has(`${l.source}-${l.target}-${l.type}`));
              
              return {
                  nodes: [...prev.nodes, ...newNodes],
                  links: [...prev.links, ...newLinks]
              };
          });
      } catch (e: any) {
          alert("Expansion failed: " + e.message);
      } finally {
          setOperationLoading(false);
      }
  };

  const handleFocusNode = async () => {
      if (!selectedNode) return;
      setLoading(true);
      
      try {
          const newData = await getGraphData(kgId, selectedNode.id, 'focus');
          setData(newData);
          setTimeout(() => {
              if (fgRef.current) {
                  fgRef.current.zoomToFit(1000, 50);
              }
          }, 500);
      } catch (e: any) {
          setError(e.message);
      } finally {
          setLoading(false);
      }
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

  // Custom Node Rendering
  const nodeCanvasObject = (node: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
      const label = node.properties.name || node.id;
      const fontSize = 12/globalScale;
      ctx.font = `${fontSize}px Sans-Serif`;
      
      ctx.fillStyle = node.color || '#3b82f6';
      
      // Draw Node Circle
      ctx.beginPath();
      ctx.arc(node.x, node.y, 5, 0, 2 * Math.PI, false);
      ctx.fill();

      // Node Selection Highlight
      if (selectedNode && selectedNode.id === node.id) {
          ctx.strokeStyle = '#fff';
          ctx.lineWidth = 2 / globalScale;
          ctx.stroke();
          
          ctx.shadowColor = node.color;
          ctx.shadowBlur = 10;
          ctx.fill();
          ctx.shadowBlur = 0;
      }

      // Draw Text Label below node
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#e2e8f0'; 
      ctx.fillText(label, node.x, node.y + 8);
      
      if (globalScale > 1.5) {
           const typeLabel = node.label || 'Node';
           ctx.font = `${10/globalScale}px Sans-Serif`;
           ctx.fillStyle = '#94a3b8'; 
           ctx.fillText(typeLabel, node.x, node.y + 8 + fontSize);
      }
  };

  // Custom Link Rendering
  const linkCanvasObjectMode = () => 'after';
  const linkCanvasObject = (link: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
      if (globalScale < 1.2) return;

      const label = link.type;
      const start = link.source;
      const end = link.target;
      
      if (typeof start !== 'object' || typeof end !== 'object') return;

      const textPos = Object.assign({}, ...['x', 'y'].map(c => ({
        [c]: start[c] + (end[c] - start[c]) / 2 
      })));

      const relLink = { x: end.x - start.x, y: end.y - start.y };
      const maxTextLength = Math.sqrt(Math.pow(relLink.x, 2) + Math.pow(relLink.y, 2)) - 8;

      let textAngle = Math.atan2(relLink.y, relLink.x);
      if (textAngle > Math.PI / 2) textAngle = -(Math.PI - textAngle);
      if (textAngle < -Math.PI / 2) textAngle = -(-Math.PI - textAngle);

      const fontSize = 10/globalScale;
      ctx.font = `${fontSize}px Sans-Serif`;
      const textWidth = ctx.measureText(label).width;
      if (textWidth > maxTextLength) return;

      ctx.save();
      ctx.translate(textPos.x, textPos.y);
      ctx.rotate(textAngle);
      ctx.fillStyle = '#1e1e1e'; 
      ctx.fillRect(-textWidth / 2 - 2, -fontSize / 2 - 1, textWidth + 4, fontSize + 2);
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#64748b'; 
      ctx.fillText(label, 0, 0);
      ctx.restore();
  };

  const renderProperties = (properties: any) => {
      const entries = Object.entries(properties);
      const priorityKeys = ['name', 'title', 'description', 'summary', 'valid_at', 'created_at', 'source'];
      
      const sortedEntries = entries.sort((a, b) => {
          const indexA = priorityKeys.indexOf(a[0]);
          const indexB = priorityKeys.indexOf(b[0]);
          if (indexA !== -1 && indexB !== -1) return indexA - indexB;
          if (indexA !== -1) return -1;
          if (indexB !== -1) return 1;
          return a[0].localeCompare(b[0]);
      });

      return (
          <div className="space-y-3">
              {sortedEntries.map(([key, value]) => {
                  if (typeof value === 'object' && value !== null) return null;
                  if (key === 'uuid' || key === 'element_id' || key === 'group_id') return null;
                  
                  return (
                      <div key={key} className="group flex flex-col gap-1 p-2 hover:bg-[#3e3e42] rounded-md transition-colors">
                          <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider flex items-center gap-1">
                              {key === 'valid_at' || key === 'created_at' ? <Calendar className="h-3 w-3" /> : <Tag className="h-3 w-3" />}
                              {key}
                          </span>
                          <span className="text-sm text-slate-200 font-mono break-words whitespace-pre-wrap leading-relaxed">
                              {String(value)}
                          </span>
                      </div>
                  );
              })}
          </div>
      );
  };

  const handleSearch = async () => {
      if (!searchQuery.trim()) return;
      setLoading(true);
      setIsSearching(true);
      setSelectedNode(null);
      setSelectedLink(null);
      
      try {
          const res = await getGraphData(kgId, searchQuery, 'search');
          setData(res);
          if (res.nodes.length === 0) {
              setError("No matching nodes found.");
          } else {
              setError(""); // Clear error if results found
          }
      } catch (err: any) {
          setError(err.message);
      } finally {
          setLoading(false);
      }
  };

  const clearSearch = () => {
      setSearchQuery("");
      setIsSearching(false);
      fetchData();
  };

  return (
    <AnimatePresence>
        {isOpen && (
            <>
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
                    onClick={onClose}
                />
                <motion.div
                    initial={{ opacity: 0, scale: 0.95, x: "-50%", y: "-50%" }}
                    animate={{ opacity: 1, scale: 1, x: "-50%", y: "-50%" }}
                    exit={{ opacity: 0, scale: 0.95, x: "-50%", y: "-50%" }}
                    className="fixed top-1/2 left-[calc(50vw+9rem)] w-[calc(100vw-22rem)] max-w-6xl h-[85vh] z-50 bg-[#1e1e1e] rounded-2xl shadow-2xl overflow-hidden flex flex-col font-sans border border-[#3e3e42]"
                >
                    {/* Header */}
                    <div className="bg-[#252526] border-b border-[#3e3e42] h-14 flex items-center justify-between px-4 shadow-md flex-shrink-0 gap-4">
                        <div className="flex items-center gap-3 min-w-[200px]">
                            <div className="flex flex-col">
                                <h1 className="text-sm font-bold text-white leading-tight">Graph Explorer</h1>
                                <span className="text-[10px] text-slate-400 font-mono">ID: {kgId} • {data.nodes.length} Nodes • {data.links.length} Rel</span>
                            </div>
                        </div>

                        {/* Search Bar */}
                        <div className="flex-1 max-w-md relative group">
                            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                <Search className="h-4 w-4 text-slate-500 group-focus-within:text-blue-400 transition-colors" />
                            </div>
                            <input
                                type="text"
                                className="block w-full pl-10 pr-10 py-1.5 bg-[#1e1e1e] border border-[#3e3e42] rounded-md text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-blue-500/50 focus:border-blue-500/50 transition-all"
                                placeholder="Search nodes by name or content..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                            />
                            {searchQuery && (
                                <button 
                                    onClick={clearSearch}
                                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-500 hover:text-slate-300"
                                >
                                    <X className="h-3 w-3" />
                                </button>
                            )}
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
                            <div className="w-px h-6 bg-[#3e3e42] mx-1" />
                            <button onClick={onClose} className="p-2 hover:bg-red-500/20 hover:text-red-400 rounded-md text-slate-400 transition-colors">
                                <X className="h-5 w-5" />
                            </button>
                        </div>
                    </div>

                    <div className="flex-1 flex overflow-hidden bg-[#1e1e1e]">
                        <div ref={containerRef} className="flex-1 relative min-w-0">
                            {error ? (
                                <div className="flex flex-col items-center justify-center h-full text-slate-400">
                                    <div className="p-4 bg-red-900/20 text-red-400 rounded-xl border border-red-900/50 flex items-center gap-2 mb-4">
                                        <Info className="h-5 w-5" />
                                        {error}
                                    </div>
                                    <button onClick={fetchData} className="px-4 py-2 bg-[#3e3e42] hover:bg-[#505055] text-white rounded-lg transition-colors">Try Again</button>
                                </div>
                            ) : loading ? (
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
                            ) : dimensions.width > 0 && dimensions.height > 0 ? (
                                <ForceGraph2D
                                    ref={fgRef}
                                    width={dimensions.width}
                                    height={dimensions.height}
                                    graphData={data}
                                    nodeCanvasObject={nodeCanvasObject}
                                    linkCanvasObject={linkCanvasObject}
                                    linkCanvasObjectMode={linkCanvasObjectMode}
                                    linkColor={() => '#555'}
                                    linkDirectionalArrowLength={3.5}
                                    linkDirectionalArrowRelPos={1}
                                    onNodeClick={handleNodeClick}
                                    onLinkClick={handleLinkClick}
                                    onBackgroundClick={handleBackgroundClick}
                                    onNodeDragEnd={node => {
                                        node.fx = node.x;
                                        node.fy = node.y;
                                    }}
                                    cooldownTicks={100}
                                    d3AlphaDecay={0.02}
                                    d3VelocityDecay={0.3}
                                />
                            ) : null}
                        </div>

                        {/* Details Sidebar */}
                        <AnimatePresence>
                            {(selectedNode || selectedLink) && (
                                <motion.div 
                                    initial={{ width: 0, opacity: 0 }}
                                    animate={{ width: 320, opacity: 1 }}
                                    exit={{ width: 0, opacity: 0 }}
                                    className="bg-[#252526] border-l border-[#3e3e42] shadow-2xl flex flex-col overflow-hidden"
                                >
                                    <div className="w-80 h-full flex flex-col">
                                        {/* Sidebar Header */}
                                        <div className="p-5 border-b border-[#3e3e42] flex justify-between items-start sticky top-0 bg-[#252526]/95 backdrop-blur z-10">
                                            <div className="flex-1 pr-2">
                                                <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500 block mb-1.5">
                                                    {selectedNode ? "SELECTED NODE" : "SELECTED RELATIONSHIP"}
                                                </span>
                                                <h2 className="text-lg font-bold text-white break-words leading-tight">
                                                    {selectedNode ? (
                                                        <span className="flex items-center gap-2">
                                                            <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: selectedNode.color }} />
                                                            {selectedNode.properties.name || selectedNode.id}
                                                        </span>
                                                    ) : (
                                                        <span className="flex items-center gap-2 text-blue-400">
                                                            <span className="text-xs bg-blue-500/20 px-2 py-0.5 rounded border border-blue-500/30 font-mono">TYPE</span>
                                                            {selectedLink.type}
                                                        </span>
                                                    )}
                                                </h2>
                                            </div>
                                            <button onClick={() => { setSelectedNode(null); setSelectedLink(null); }} className="text-slate-500 hover:text-white transition-colors p-1 hover:bg-[#3e3e42] rounded">
                                                <X className="h-5 w-5" />
                                            </button>
                                        </div>
                                        
                                        {/* Sidebar Content */}
                                        <div className="p-5 space-y-6 flex-1 overflow-y-auto custom-scrollbar">
                                            {selectedNode && (
                                                <>
                                                    {/* Action Buttons */}
                                                    <div className="grid grid-cols-3 gap-2 pb-2">
                                                        <button 
                                                            onClick={handleExpandNode}
                                                            disabled={operationLoading}
                                                            className="flex flex-col items-center gap-1.5 p-2 rounded-lg bg-[#3e3e42] hover:bg-[#505055] text-slate-300 transition-colors disabled:opacity-50"
                                                            title="延伸显示邻居节点"
                                                        >
                                                            {operationLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Layers className="h-4 w-4 text-emerald-400" />}
                                                            <span className="text-[10px] font-bold">延伸</span>
                                                        </button>
                                                        <button 
                                                            onClick={handleFocusNode}
                                                            className="flex flex-col items-center gap-1.5 p-2 rounded-lg bg-[#3e3e42] hover:bg-[#505055] text-slate-300 transition-colors"
                                                            title="以此节点为中心聚焦"
                                                        >
                                                            <Target className="h-4 w-4 text-amber-400" />
                                                            <span className="text-[10px] font-bold">聚焦</span>
                                                        </button>
                                                        <button 
                                                            onClick={handleRecenter}
                                                            className="flex flex-col items-center gap-1.5 p-2 rounded-lg bg-[#3e3e42] hover:bg-[#505055] text-slate-300 transition-colors"
                                                            title="将视图居中到此节点"
                                                        >
                                                            <Crosshair className="h-4 w-4 text-blue-400" />
                                                            <span className="text-[10px] font-bold">居中</span>
                                                        </button>
                                                    </div>

                                                    <div className="bg-[#1e1e1e] rounded-lg p-3 border border-[#3e3e42]">
                                                        <h3 className="text-[10px] font-bold text-slate-500 uppercase mb-2 flex items-center gap-1">
                                                            <Database className="h-3 w-3" />
                                                            Labels
                                                        </h3>
                                                        <div className="flex flex-wrap gap-2">
                                                            {selectedNode.labels.map((label: string) => (
                                                                <span key={label} className="px-2.5 py-1 bg-indigo-500/20 text-indigo-300 text-xs font-medium rounded-md border border-indigo-500/30">
                                                                    {label}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>
                                                    
                                                    <div>
                                                        <h3 className="text-[10px] font-bold text-slate-500 uppercase mb-3 flex items-center gap-1 pl-1">
                                                            <FileText className="h-3 w-3" />
                                                            Properties
                                                        </h3>
                                                        <div className="bg-[#1e1e1e] rounded-lg border border-[#3e3e42] overflow-hidden p-1">
                                                            {renderProperties(selectedNode.properties)}
                                                        </div>
                                                    </div>
                                                </>
                                            )}
                                            
                                            {selectedLink && (
                                                <div>
                                                    <h3 className="text-[10px] font-bold text-slate-500 uppercase mb-3 flex items-center gap-1 pl-1">
                                                        <FileText className="h-3 w-3" />
                                                        Properties
                                                    </h3>
                                                    <div className="bg-[#1e1e1e] rounded-lg border border-[#3e3e42] overflow-hidden p-1">
                                                        {Object.keys(selectedLink.properties).length > 0 ? (
                                                            renderProperties(selectedLink.properties)
                                                        ) : (
                                                            <div className="p-4 text-sm text-slate-600 italic text-center">No properties on this relationship</div>
                                                        )}
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>
                </motion.div>
            </>
        )}
    </AnimatePresence>
  );
}
