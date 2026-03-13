import os
import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path

def set_table_header_background(cell, color_str):
    """Sets the background color for a cell (e.g., 'D9D9D9')"""
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), color_str)
    cell._tc.get_or_add_tcPr().append(shading_elm)

def create_audit_docx():
    md_path = Path("PROJECT_WORKFLOW_AUDIT.md")
    docx_path = Path("PROJECT_WORKFLOW_AUDIT.docx")

    if not md_path.exists():
        print(f"Error: {md_path} not found.")
        return

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    doc = Document()

    # Premium Global Styles
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)
    style.font.color.rgb = RGBColor(33, 37, 41)

    # Process block by block to handle tables correctly
    sections = re.split(r'\n\n+', content)
    
    for section in sections:
        lines = section.split('\n')
        first_line = lines[0].strip()

        # Handle Headings
        if first_line.startswith("# "):
            p = doc.add_heading(first_line[2:], level=0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.color.rgb = RGBColor(0, 51, 102) # Dark Blue
                run.font.name = 'Segoe UI'
        
        elif first_line.startswith("## "):
            p = doc.add_heading(first_line[3:], level=1)
            for run in p.runs:
                run.font.color.rgb = RGBColor(0, 82, 155) # Mid Blue
                run.font.name = 'Segoe UI'
        
        elif first_line.startswith("### "):
            p = doc.add_heading(first_line[4:], level=2)
            for run in p.runs:
                run.font.color.rgb = RGBColor(0, 102, 204)
        
        # Handle Separators
        elif first_line.startswith("---"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run("____________________________________________________________________")
            run.font.color.rgb = RGBColor(200, 200, 200)

        # Handle Tables (Markdown format)
        elif "|" in first_line and any("-" in l for l in lines):
            # Filtering out separator rows like | :--- | :--- |
            table_rows = [row for row in lines if row.strip() and not re.match(r'^\|[\s:-|]*\|$', row.strip())]
            if not table_rows: continue
            
            headers = [c.strip() for c in table_rows[0].split('|') if c.strip()]
            data_rows = []
            for row in table_rows[1:]:
                cells = [c.strip() for c in row.split('|') if c.strip()]
                if cells:
                    data_rows.append(cells)
            
            if headers:
                table = doc.add_table(rows=1, cols=len(headers))
                table.style = 'Table Grid'
                hdr_cells = table.rows[0].cells
                for i, h in enumerate(headers):
                    hdr_cells[i].text = h
                    set_table_header_background(hdr_cells[i], '003366') # Dark Blue Header
                    paragraph = hdr_cells[i].paragraphs[0]
                    run = paragraph.runs[0]
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255) # White Text
                
                for idx, row_data in enumerate(data_rows):
                    row_cells = table.add_row().cells
                    is_even = idx % 2 == 0
                    for i, val in enumerate(row_data):
                        if i < len(row_cells):
                            row_cells[i].text = val
                            if not is_even:
                                set_table_header_background(row_cells[i], 'F2F2F2') # Slight gray banding
            doc.add_paragraph() # Spacing

        # Handle Code Blocks
        elif first_line.startswith("```"):
            code_content = "\n".join(l for l in lines if not l.startswith("```"))
            p = doc.add_paragraph()
            run = p.add_run(code_content)
            run.font.name = 'Consolas'
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(80, 80, 80)
            
        # Handle Lists
        elif first_line.startswith("- ") or first_line.startswith("* "):
            for line in lines:
                if line.strip().startswith(("- ", "* ")):
                    p = doc.add_paragraph(line.strip()[2:], style='List Bullet')
        
        # Handle Numbered Lists
        elif re.match(r'^\d+\.', first_line):
            for line in lines:
                match = re.match(r'^(\d+)\.\s+(.*)', line.strip())
                if match:
                    p = doc.add_paragraph(match.group(2), style='List Number')

        # Normal Paragraphs
        else:
            text = " ".join(lines).strip()
            if text:
                # Handle Alert blocks manually
                if text.startswith("> [!"):
                    p = doc.add_paragraph()
                    run = p.add_run(text)
                    run.font.italic = True
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(153, 0, 0)
                else:
                    doc.add_paragraph(text)

    # Save
    try:
        doc.save(str(docx_path))
        print(f"Success: Premium document saved as {docx_path}")
    except Exception as e:
        print(f"Error saving document: {e}. Ensure it is not open in another application.")

if __name__ == "__main__":
    create_audit_docx()
