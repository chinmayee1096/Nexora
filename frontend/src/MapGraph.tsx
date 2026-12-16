import {ReactFlow,Background,Controls,MiniMap} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

export default function MapGraph({nodes,edges,onPick}:{nodes:any[];edges:any[];onPick:(node:any)=>void}){
 return <ReactFlow nodes={nodes} edges={edges} fitView onNodeClick={(_:unknown,node:any)=>onPick(node)}>
  <Background color="#3e4351" gap={18}/><Controls/>
  <MiniMap nodeColor={(node:any)=>node.className==='rf-skill'?'#8175e7':node.className==='rf-project'?'#64b9c6':node.className==='rf-opportunity'?'#c7985c':'#70b992'}/>
 </ReactFlow>
}
