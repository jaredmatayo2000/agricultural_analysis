#!/usr/bin/env python
"""
Create a professional Word document from README.md
Run: python create_word_document.py
"""

import sys
from pathlib import Path

def install_package(package):
    """Install a package using pip"""
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("Installing python-docx...")
    install_package("python-docx")
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn          # ← add this
    from docx.oxml import OxmlElement    # ← add this
def set_cell_background(cell, color):
    """Set background color for table cell"""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shading)

def create_word_document():
    """Create a formatted Word document from README.md"""
    
    print("Creating Word document...")
    
    # Create document
    doc = Document()
    
    # Set page margins
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    
    # Add cover page
    title = doc.add_heading('Agricultural Data Analysis Pipeline', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Add subtitle
    subtitle = doc.add_paragraph('Comprehensive Data Analysis Pipeline for Agricultural Research')
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].font.size = Pt(14)
    subtitle.runs[0].font.italic = True
    
    doc.add_paragraph()
    
    # Add version and date
    from datetime import datetime
    info_table = doc.add_table(rows=3, cols=2)
    info_table.style = 'Table Grid'
    
    info_table.cell(0, 0).text = 'Version:'
    info_table.cell(0, 1).text = '1.0'
    info_table.cell(1, 0).text = 'Date:'
    info_table.cell(1, 1).text = datetime.now().strftime('%B %d, %Y')
    info_table.cell(2, 0).text = 'Author:'
    info_table.cell(2, 1).text = 'Agricultural Data Science Team'
    
    for row in info_table.rows:
        for cell in row.cells:
            set_cell_background(cell, 'F0F0F0')
    
    doc.add_page_break()
    
    # Add table of contents placeholder
    doc.add_heading('Table of Contents', 1)
    toc_para = doc.add_paragraph()
    toc_para.add_run('(Click "View > Navigation Pane" in Word to see outline)').italic = True
    
    doc.add_page_break()
    
    # Read README content
    readme_path = Path('README.md')
    if not readme_path.exists():
        print("README.md not found!")
        return None
    
    with open(readme_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Process content
    lines = content.split('\n')
    in_code_block = False
    code_lines = []
    
    for line in lines:
        # Skip main title
        if line.startswith('# 🌾 Agricultural Data Analysis Pipeline'):
            continue
        
        # Handle code blocks
        if line.startswith('```'):
            if in_code_block:
                # Add code block
                code_para = doc.add_paragraph()
                for code_line in code_lines:
                    run = code_para.add_run(code_line + '\n')
                    run.font.name = 'Courier New'
                    run.font.size = Pt(9)
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            continue
        
        if in_code_block:
            code_lines.append(line)
            continue
        
        # Skip horizontal rules
        if line.strip() == '---':
            doc.add_paragraph('_' * 70)
            continue
        
        # Handle headings
        if line.startswith('## '):
            doc.add_heading(line[3:], level=1)
        elif line.startswith('### '):
            doc.add_heading(line[4:], level=2)
        elif line.startswith('#### '):
            doc.add_heading(line[5:], level=3)
        
        # Handle list items
        elif line.strip().startswith('- '):
            doc.add_paragraph(line.strip()[2:], style='List Bullet')
        elif line.strip().startswith('* '):
            doc.add_paragraph(line.strip()[2:], style='List Bullet')
        
        # Handle numbered lists
        elif line.strip() and line.strip()[0].isdigit() and '. ' in line[:5]:
            doc.add_paragraph(line.strip(), style='List Number')
        
        # Handle regular paragraphs
        elif line.strip():
            # Process inline formatting
            para = doc.add_paragraph()
            text = line.strip()
            
            # Handle bold text
            parts = text.split('**')
            for i, part in enumerate(parts):
                if i % 2 == 1:  # bold
                    run = para.add_run(part)
                    run.bold = True
                else:
                    # Handle inline code in non-bold parts
                    code_parts = part.split('`')
                    for j, code_part in enumerate(code_parts):
                        if j % 2 == 1:  # code
                            run = para.add_run(code_part)
                            run.font.name = 'Courier New'
                            run.font.size = Pt(10)
                        else:
                            if code_part:
                                para.add_run(code_part)
        
        elif line == '':
            doc.add_paragraph()
    
    # Add footer
    for section in doc.sections:
        footer = section.footer
        footer_para = footer.paragraphs[0]
        footer_para.text = "Agricultural Data Analysis Pipeline - Confidential"
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer_para.runs[0].font.size = Pt(8)
    
    # Save document
    output_path = 'Agricultural_Data_Analysis_README.docx'
    doc.save(output_path)
    print(f"\n✅ Word document created successfully: {output_path}")
    print(f"📄 File size: {Path(output_path).stat().st_size / 1024:.1f} KB")
    
    return output_path

def create_batch_file():
    """Create a batch file to convert README using pandoc if available"""
    batch_content = """@echo off
echo Converting README.md to Word document...

REM Check if pandoc is installed
where pandoc >nul 2>nul
if %errorlevel% neq 0 (
    echo Pandoc not found. Installing...
    echo Please download pandoc from: https://pandoc.org/installing.html
    echo Or run: python create_word_document.py
    pause
    exit /b 1
)

REM Convert using pandoc
pandoc README.md -o Agricultural_Analysis_README.docx ^
    --toc ^
    --toc-depth=3 ^
    --number-sections ^
    --metadata title="Agricultural Data Analysis Pipeline" ^
    --highlight-style=tango

echo Word document created: Agricultural_Analysis_README.docx
pause
"""
    
    with open('convert_to_word.bat', 'w') as f:
        f.write(batch_content)
    print("Created batch file: convert_to_word.bat")

if __name__ == "__main__":
    print("="*60)
    print("Agricultural Data Analysis - Word Document Generator")
    print("="*60)
    print()
    
    # Create Word document
    doc_path = create_word_document()
    
    if doc_path:
        print("\n" + "="*60)
        print("✅ SUCCESS!")
        print("="*60)
        print(f"\nYour Word document is ready: {doc_path}")
        print("\nYou can now:")
        print("  1. Open the document in Microsoft Word")
        print("  2. Print or share the document")
        print("  3. Convert to PDF (File > Save As > PDF)")
        
        # Try to open the document
        try:
            import os
            os.startfile(doc_path)
            print(f"\nOpening {doc_path}...")
        except:
            pass
    
    # Create backup batch file
    create_batch_file()