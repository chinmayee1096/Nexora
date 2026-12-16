import React from 'react';
export const templates=[
 {id:'swiss',name:'Swiss Grid',tag:'Editorial',desc:'Crisp grid and typographic hierarchy.'},{id:'column',name:'Editorial Column',tag:'Asymmetric',desc:'Narrative column with compact evidence rail.'},{id:'blueprint',name:'Technical Blueprint',tag:'Engineering',desc:'Structured technical profile with project index.'},{id:'academic',name:'Academic Research',tag:'Research',desc:'Formal chronology for research and study.'},{id:'timeline',name:'Modern Timeline',tag:'Chronological',desc:'A guided line through career milestones.'},{id:'ats',name:'Minimal ATS',tag:'ATS-ready',desc:'Single column, high legibility, no decoration.'},{id:'asymmetric',name:'Asymmetric Professional',tag:'Editorial',desc:'Offset sidebar with strong contrast.'},{id:'showcase',name:'Project Showcase',tag:'Portfolio',desc:'Projects lead with bold evidence blocks.'},{id:'executive',name:'Executive Profile',tag:'Leadership',desc:'Premium profile with compact side rail.'},{id:'global',name:'International Standard',tag:'Global',desc:'Measured corporate structure and clear dates.'}
];
type Props={content:any;template:string;accent?:string;config?:any;onEdit?:(section:number,text:string)=>void;onEditTitle?:(section:number,text:string)=>void};
type LayoutProps={items:React.ReactNode[]};
const SwissGrid=({items}:LayoutProps)=><main className="layout-swiss"><div className="swiss-marker">01 / CAREER EVIDENCE</div>{items}</main>;
const EditorialColumn=({items}:LayoutProps)=><div className="resume-columns layout-column"><aside>{items.slice(0,2)}</aside><main>{items.slice(2)}</main></div>;
const TechnicalBlueprint=({items}:LayoutProps)=><main className="layout-blueprint"><div className="blueprint-index">ENGINEERING RECORD / {String(items.length).padStart(2,'0')} SIGNALS</div>{items}</main>;
const AcademicResearch=({items}:LayoutProps)=><main className="layout-academic"><div className="academic-rule">ACADEMIC & PROFESSIONAL RECORD</div>{items}</main>;
const ModernTimeline=({items}:LayoutProps)=><main className="layout-timeline">{items.map((x:any)=><div className="timeline-wrap" key={x.key}>{x}</div>)}</main>;
const MinimalATS=({items}:LayoutProps)=><main className="layout-ats">{items}</main>;
const AsymmetricProfessional=({items}:LayoutProps)=><div className="resume-columns asymmetric-layout"><aside><div className="asym-label">PROFILE / SIGNAL</div>{items.slice(0,2)}</aside><main>{items.slice(2)}</main></div>;
const ProjectShowcase=({items}:LayoutProps)=><main className="layout-showcase">{items}</main>;
const ExecutiveProfile=({items}:LayoutProps)=><div className="resume-columns executive-layout"><aside><div className="executive-rail">EXECUTIVE PROFILE</div>{items.slice(0,2)}</aside><main>{items.slice(2)}</main></div>;
const InternationalStandard=({items}:LayoutProps)=><main className="layout-global"><div className="global-heading">PROFESSIONAL CURRICULUM VITAE</div>{items}</main>;
const renderers:Record<string,React.ComponentType<LayoutProps>>={swiss:SwissGrid,column:EditorialColumn,blueprint:TechnicalBlueprint,academic:AcademicResearch,timeline:ModernTimeline,ats:MinimalATS,asymmetric:AsymmetricProfessional,showcase:ProjectShowcase,executive:ExecutiveProfile,global:InternationalStandard};
export function ResumePreview({content,template,accent='#6658d8',config={},onEdit,onEditTitle}:Props){
 const sections=(content?.sections||[]).filter((s:any)=>s.visible!==false); const name=content?.name||'Your Name',head=content?.headline||'Professional headline',contact=content?.contact||'Email · Location · Portfolio';
 let order=sections;
 if(template==='blueprint'||template==='showcase') order=[...sections].sort((a:any,b:any)=>Number(b.title==='Projects')-Number(a.title==='Projects'));
 if(template==='academic') order=[...sections].sort((a:any,b:any)=>Number(b.title==='Education')-Number(a.title==='Education'));
 const items=order.map((s:any,i:number)=><section id={`preview-section-${sections.indexOf(s)}`} className={'resume-section '+(template==='timeline'?'timeline-entry':'')} key={`${s.title}-${sections.indexOf(s)}`}><h3 contentEditable suppressContentEditableWarning onBlur={e=>onEditTitle?.(sections.indexOf(s),e.currentTarget.innerText)}>{s.title}</h3><div contentEditable suppressContentEditableWarning onBlur={e=>onEdit?.(sections.indexOf(s),e.currentTarget.innerText)}>{s.body||'Add evidence and outcomes for this section.'}</div></section>);
 const Layout=renderers[template]||SwissGrid;
 return <article className={`resume-page resume-${template}`} style={{'--accent':accent,'--section-space':`${config.sectionSpacing||14}px`,fontFamily:config.font||'Arial',fontSize:`${config.fontSize||10}px`,lineHeight:config.lineSpacing||1.5,textAlign:config.alignment||'left',padding:`${config.margin||43}px`} as React.CSSProperties}><header className="resume-head"><div className="resume-overline">{template==='academic'?'CURRICULUM VITAE':template==='blueprint'?'ENGINEERING PROFILE':'CAREER PORTFOLIO'}</div><h1>{name}</h1><strong>{head}</strong><p>{contact}</p></header><Layout items={items}/><footer>NEXORA · ENGINEER YOUR CAREER</footer></article>
}
