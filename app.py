import streamlit as st
import difflib
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import tempfile
import os

# 임시 파일로 저장한 뒤 텍스트를 추출하는 함수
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
        os.remove(tmp_path) # 사용 후 임시 파일 삭제

# 모바일 화면에 맞춘 레이아웃 설정
st.set_page_config(page_title="EPUB 비교툴", layout="centered")
st.title("EPUB 텍스트 비교 📖")
st.write("메타데이터나 표지는 무시하고 본문 텍스트만 비교합니다.")

file1 = st.file_uploader("원본 EPUB 파일", type=['epub'])
file2 = st.file_uploader("수정된 EPUB 파일", type=['epub'])

if file1 and file2:
    if st.button("텍스트 비교하기"):
        text1 = extract_text_from_epub_bytes(file1.read())
        text2 = extract_text_from_epub_bytes(file2.read())
        
        diff = list(difflib.unified_diff(
            text1, text2, 
            fromfile='원본', tofile='수정본', 
            lineterm=''
        ))
        
        if not diff:
            st.success("두 파일의 텍스트가 완전히 동일합니다!")
        else:
            st.error("텍스트 차이점이 발견되었습니다:")
            
            # 폰 화면에서도 보기 편하게 추가(+)/삭제(-) 색상 입히기
            diff_html = ""
            for line in diff:
                if line.startswith('+') and not line.startswith('+++'):
                    diff_html += f"<div style='color: #155724; background-color: #d4edda; padding: 2px;'>{line}</div>"
                elif line.startswith('-') and not line.startswith('---'):
                    diff_html += f"<div style='color: #721c24; background-color: #f8d7da; padding: 2px;'>{line}</div>"
                elif line.startswith('@@'):
                    diff_html += f"<div style='color: #004085; background-color: #cce5ff; padding: 2px; margin-top: 8px;'>{line}</div>"
                else:
                    diff_html += f"<div style='color: #333; padding: 2px;'>{line}</div>"
            
            st.markdown(f"<div style='font-family: monospace; font-size: 14px; overflow-x: auto;'>{diff_html}</div>", unsafe_allow_html=True)