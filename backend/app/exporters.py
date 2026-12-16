from io import BytesIO
from html import escape
import re
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from docx import Document as WordDocument
from docx.shared import Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

def reportlab_links(text):
    return re.sub(r'https?://[^\s<>]+',lambda m: f'<link href="{escape(m.group(0).rstrip(".,);]"),quote=True)}" color="#6553cf">{escape(m.group(0).rstrip(".,);]"))}</link>',escape(text))

def html_links(text):
    output=[]; cursor=0
    for match in re.finditer(r'https?://[^\s<>]+',text):
        raw=match.group(0); url=raw.rstrip('.,);]'); suffix=raw[len(url):]
        output.append(escape(text[cursor:match.start()]))
        output.append(f'<a href="{escape(url,quote=True)}">{escape(url)}</a>{escape(suffix)}')
        cursor=match.end()
    output.append(escape(text[cursor:]))
    return ''.join(output)

def word_link(paragraph,url):
    rid=paragraph.part.relate_to(url,RT.HYPERLINK,is_external=True)
    link=OxmlElement('w:hyperlink'); link.set(qn('r:id'),rid)
    run=OxmlElement('w:r'); props=OxmlElement('w:rPr'); color=OxmlElement('w:color'); color.set(qn('w:val'),'6553CF'); props.append(color); run.append(props)
    node=OxmlElement('w:t'); node.text=url; run.append(node); link.append(run); paragraph._p.append(link)

def render(doc, profile, fmt):
    content = doc.content or {}
    sections = content.get('sections') or [{'title':s.title,'body':s.body,'visible':s.visible,'position':s.position} for s in sorted(getattr(doc,'sections',[]),key=lambda x:x.position)]
    title = doc.title or 'Career portfolio'
    if fmt == 'txt':
        lines = [content.get('name') or 'Your Name', content.get('headline') or '', content.get('contact') or '', '']
        for s in sections:
            if s.get('visible', True): lines += [s.get('title','').upper(), s.get('body',''), '']
        return ('\n'.join(lines)).encode('utf-8'), 'text/plain', 'txt'
    if fmt == 'html':
        body = ''.join(f"<section><h2>{escape(s.get('title',''))}</h2><p>{escape(s.get('body','')).replace(chr(10),'<br>')}</p></section>" for s in sections if s.get('visible', True))
        contact=html_links(content.get('contact',''))
        html = f"<!doctype html><html><head><meta charset='utf-8'><title>{escape(title)}</title><style>body{{font:15px/1.55 Arial,sans-serif;max-width:800px;margin:48px auto;color:#1d2733}}h1{{margin-bottom:0}}h2{{border-bottom:1px solid #ddd;padding-bottom:6px;text-transform:uppercase;font-size:14px}}</style></head><body><h1>{escape(content.get('name') or 'Your Name')}</h1><p>{escape(content.get('headline',''))}<br>{contact}</p>{body}</body></html>"
        return html.encode(), 'text/html', 'html'
    out = BytesIO()
    if fmt == 'docx':
        d = WordDocument(); sec = d.sections[0]; sec.top_margin=Inches(.65); sec.bottom_margin=Inches(.65); sec.left_margin=Inches(.7); sec.right_margin=Inches(.7)
        d.add_heading(content.get('name') or 'Your Name', 0); d.add_paragraph(content.get('headline',''))
        contact=d.add_paragraph()
        for part in content.get('contact','').split(' · '):
            if re.match(r'^https?://',part): word_link(contact,part)
            else: contact.add_run(part)
            if part!=content.get('contact','').split(' · ')[-1]: contact.add_run(' · ')
        for s in sections:
            if s.get('visible', True):
                d.add_heading(s.get('title','Section'), 2)
                for line in s.get('body','').splitlines(): d.add_paragraph(line, style='List Bullet' if line.strip().startswith('•') else 'Normal')
        d.save(out); return out.getvalue(), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'docx'
    styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='NexoraTitle', parent=styles['Title'], textColor=colors.HexColor('#18233a'), fontSize=21, leading=25, spaceAfter=4)); styles.add(ParagraphStyle(name='NexoraSection', parent=styles['Heading2'], textColor=colors.HexColor('#6553cf'), fontSize=10, leading=14, spaceBefore=12, spaceAfter=4))
    pdf=SimpleDocTemplate(out,pagesize=A4,rightMargin=48,leftMargin=48,topMargin=42,bottomMargin=42); story=[Paragraph(escape(content.get('name') or 'Your Name'),styles['NexoraTitle']),Paragraph(escape(content.get('headline','')),styles['Normal']),Paragraph(reportlab_links(content.get('contact','')),styles['Normal']),Spacer(1,8)]
    for s in sections:
        if s.get('visible',True):
            story += [Paragraph(escape(s.get('title','Section').upper()),styles['NexoraSection']),Paragraph(escape(s.get('body','')).replace('\n','<br/>'),styles['BodyText'])]
    pdf.build(story); return out.getvalue(), 'application/pdf', 'pdf'
