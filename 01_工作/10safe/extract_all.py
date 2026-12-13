"""Extract all text from ALL docx/pptx/pdf files in the project, searching for electric tool / live work keywords."""
import zipfile
import xml.etree.ElementTree as ET
import re
import os
import glob

ns = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
}

def extract_text_from_docx(filepath):
    """Extract all paragraph text from a .docx file."""
    try:
        with zipfile.ZipFile(filepath, 'r') as z:
            doc_xml = z.read('word/document.xml').decode('utf-8', errors='ignore')
        
        # Parse XML - need to handle inline namespace
        root = ET.fromstring(doc_xml)
        
        paras = []
        for p in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
            texts = []
            for t in p.iter('{http://schemas.openxml-formats.org/wordprocessingml/2006/main}t') if False else p.findall('.//w:t', ns):
                text = t.text or ''
                if text:
                    texts.append(text)
            
            # Also try without namespace (fallback)
            if not texts:
                for t in p.iter('w:t'):
                    text = t.text or ''
                    if text:
                        texts.append(text)
            
            para_text = ''.join(texts).strip()
            if para_text:
                paras.append(para_text)
        
        return parass
    
    except Exception as e:
        return None, str(e)

def extract_via_term():
    """Search for keywords in docx paragraphs using regex on raw XML."""
    
    # Target files
    search_dirs = [
        "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度",
        "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs",
    ]
    
    all_files = []
    for sd in search_dirs:
        if os.path.exists(sd):
            for root, _, files in os.walk(sd):
                for f in sorted(files):
                    if f.endswith(('.docx', '.doc')):
                        all_files.append(os.path.join(root, f))
    
    print(f"Found {len(all_files)} .docx/.doc files")
    
    # Search with regex since namespace handling is tricky
    for filepath in all_files:
        fname = os.path.basename(filepath)
        try:
            with zipfile.ZipFile(filepath, 'r') as z:
                doc_xml = z.read('word/document.xml').decode('utf-8', errors='ignore').replace('\n', ' ')
            
            # Extract text from w:t tags
            texts = re.findall(r'<w:t[^>]*>([^<]*)</w:t>', doc_xml)
            para_text = ' '.join(texts).strip()
            
            if not para_text:
                continue
            
            # Check for any of our keywords
            key_terms = ['螺丝刀', '电动工器具', '手工具', '手电钻', '扳手', '带电作业', '活线绝缘', '手持电动', '电批']
            found_term = None
            for term in key_terms:
                if term in para_text:
                    found_term = term
                    break
            
            if not found_term:
                # Broader check - any tool-related content
                broad_terms = ['工器具', '电动', '螺丝', '扳手', '带电', '绝缘工具']
                for bt in broad_terms:
                    if bt in para_text and len(para_text) > 10:
                        found_term = bt
                        break
            
            if found_term:
                print(f"\n>>> {fname} (keyword: {found_term})")
                # Show paragraphs containing the keyword with context
                for match in re.finditer(r'[^\n]*?{}\n?[^\n]*'.format(re.escape(found_term)), para_text):
                    ctx = match.group().strip()
                    print(f"  |{ctx[:400]}|")
            
        except zipfile.BadZipFile:
            print(f"\n[SKIP] {fname} (not a zip) - probably .doc legacy format")
        except Exception as e:
            print(f"\n[ERROR] {fname}: {e}")

extract_via_term()
