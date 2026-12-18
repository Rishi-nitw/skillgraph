import React from 'react';
import ReactFlow, { Background, Controls, MiniMap, Node, Edge } from 'reactflow';
import 'reactflow/dist/style.css';

const COLOR_MAP: Record<string, { bg: string; border: string; color: string }> = {
  demonstrated: { bg: '#ecfdf5', border: '#10b981', color: '#065f46' },
  partial: { bg: '#fffbeb', border: '#f59e0b', color: '#92400e' },
  missing: { bg: '#fff1f2', border: '#f43f5e', color: '#9f1239' },
  learning: { bg: '#eff6ff', border: '#3b82f6', color: '#1e40af' },
  optional: { bg: '#f1f5f9', border: '#94a3b8', color: '#334155' },
};

export const SkillGraphView: React.FC<{
  nodes: any[];
  edges: any[];
  onSelectNode?: (data: any) => void;
  height?: string;
}> = ({ nodes, edges, onSelectNode, height = '520px' }) => {
  const styledNodes: Node[] = nodes.map((n) => {
    const palette = COLOR_MAP[n.data?.color_key] || COLOR_MAP.missing;
    return {
      ...n,
      style: {
        background: palette.bg,
        border: `2px solid ${palette.border}`,
        color: palette.color,
        minWidth: 150,
        textAlign: 'center' as const,
      },
    };
  });

  const styledEdges: Edge[] = edges.map((e) => ({
    ...e,
    style: { stroke: '#6366f1', strokeWidth: 2 },
  }));

  return (
    <div style={{ height }} className="w-full rounded-2xl border border-slate-200 overflow-hidden bg-slate-50">
      <ReactFlow
        nodes={styledNodes}
        edges={styledEdges}
        fitView
        onNodeClick={(_, node) => onSelectNode?.(node.data)}
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
};
