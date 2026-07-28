import streamlit as st
import difflib
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import tempfile
import os

def extract_text_from_epub_bytes(file_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".epub") as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
        
    try:
        book = epub.read_epub(tmp_path)
        text_lines = []
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                soup = BeautifulSoup(item.get_content(), 'html.parser')
                text = soup.get_text(separator='\n')
                lines = [line.strip() for line in text.split('\n') if line.strip()]
                text_lines.extend(lines)
        return text_lines
    finally:
        os.remove(tmp_path)

def align_paragraphs(paras1, paras2):
    matcher = difflib.SequenceMatcher(None, paras1, paras2)
    aligned1, aligned2 = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            for i, j in zip(range(i1, i2), range(j1, j2)):
                aligned1.append(paras1[i])
                aligned2.append(paras2[j])
        elif tag == 'replace':
            len1, len2 = i2 - i1, j2 - j1
            for k in range(max(len1, len2)):
                p1 = paras1[i1 + k] if k < len1 else ""
                p2 = paras2[j1 + k] if k < len2 else ""
                aligned1.append(p1)
                aligned2.append(p2)
        elif tag == 'delete':
            for i in range(i1, i2):
                aligned1.append(paras1[i])
                aligned2.append("")
        elif tag == 'insert':
            for j in range(j1, j2):
                aligned1.append("")
                aligned2.append(paras2[j])
    return aligned1, aligned2

def highlight_inline_diff(p1, p2):
    sm = difflib.SequenceMatcher(None, p1, p2)
    res1, res2 = "", ""
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            res1 += p1[i1:i2]
            res2 += p2[j1:j2]
        elif tag == 'delete':
            res1 += f"<span style='background-color:#f8d7da; color:#721c24; font-weight:bold; border-radius:3px; padding:0 2px;'>{p1[i1:i2]}</span>"
        elif tag == 'insert':
            res2 += f"<span style='background-color:#d4edda; color:#155724; font-weight:bold; border-radius:3px; padding:0 2px;'>{p2[j1:j2]}</span>"
        elif tag == 'replace':
            res1 += f"<span style='background-color:#f8d7da; color:#721c24; font-weight:bold; border-radius:3px; padding:0 2px;'>{p1[i1:i2]}</span>"
            res2 += f"<span style='background-color:#d4edda; color:#155724; font-weight:bold; border-radius:3px; padding:0 2px;'>{p2[j1:j2]}</span>"
    return res1, res2

st.set_page_config(page_title="EPUB 비교", layout="wide")
st.title("EPUB 텍스트 비교")

# 3. 색의 의미를 상단에 작게 써놓을 것
st.markdown('''
<div style='font-size: 13px; color: #555; background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin-bottom: 15px;'>
    📌 <b>색상 의미:</b><br>
    <span style='background-color:#f8d7da; color:#721c24; padding:0 4px; margin-right: 5px;'>빨간색</span> : 파일 1에서 지워졌거나 수정되기 전의 텍스트<br>
    <span style='background-color:#d4edda; color:#155724; padding:0 4px; margin-right: 5px;'>초록색</span> : 파일 2에서 새롭게 추가됐거나 수정된 후의 텍스트
</div>
''', unsafe_allow_html=True)

# 3. 다른 부분만 모아서 볼 수 있도록 할 것
show_only_diffs = st.checkbox("다른 부분만 모아서 보기", value=True)

# 1. 텍스트를 1 / 2로 할것
c1, c2 = st.columns(2)
with c1: file1 = st.file_uploader("파일 1", type=['epub'])
with c2: file2 = st.file_uploader("파일 2", type=['epub'])

if file1 and file2:
    if st.button("비교하기", use_container_width=True):
        with st.spinner('문단을 분석하고 있습니다...'):
            text1 = extract_text_from_epub_bytes(file1.read())
            text2 = extract_text_from_epub_bytes(file2.read())
            
            aligned1, aligned2 = align_paragraphs(text1, text2)
            
            # 2. 폰에서도 강제로 좌우로 각각 텍스트가 나오게 하는 HTML 레이아웃
            html_output = "<div style='display: flex; flex-direction: column; width: 100%; border-top: 2px solid #ddd;'>"
            html_output += "<div style='display: flex; width: 100%; font-weight: bold; background-color: #f1f3f4; padding: 10px 0;'>"
            html_output += "<div style='flex: 1; padding: 0 10px; border-right: 1px solid #ccc; text-align: center;'>파일 1</div>"
            html_output += "<div style='flex: 1; padding: 0 10px; text-align: center;'>파일 2</div>"
            html_output += "</div>"
            
            diff_count = 0
            for p1, p2 in zip(aligned1, aligned2):
                if p1 == p2:
                    if show_only_diffs:
                        continue
                    disp1, disp2 = p1, p2
                else:
                    diff_count += 1
                    # 4. 다른 부분은 한 문단을 보여주되 다른 부분만 표시할것
                    disp1, disp2 = highlight_inline_diff(p1, p2)
                    
                html_output += "<div style='display: flex; width: 100%; border-bottom: 1px solid #eee; padding: 12px 0; font-size: 14px; line-height: 1.6;'>"
                html_output += f"<div style='flex: 1; padding: 0 10px; border-right: 1px solid #ddd; word-break: break-word;'>{disp1 if disp1 else '&nbsp;'}</div>"
                html_output += f"<div style='flex: 1; padding: 0 10px; word-break: break-word;'>{disp2 if disp2 else '&nbsp;'}</div>"
                html_output += "</div>"
                
            html_output += "</div>"
            
            if show_only_diffs and diff_count == 0:
                st.success("두 파일 간에 다른 부분이 없습니다.")
            else:
                st.markdown(html_output, unsafe_allow_html=True)
