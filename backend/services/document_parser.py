"""
文档解析服务 - 支持 PDF/PPTX/DOCX/Markdown
"""
import os
from pathlib import Path
from typing import List, Tuple
import config


def parse_document(file_path: str) -> Tuple[str, str]:
    """
    解析文档，返回 (纯文本, 文件类型)

    Args:
        file_path: 文件路径

    Returns:
        (提取的文本内容, 文件类型)
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    parsers = {
        ".pdf": parse_pdf,
        ".pptx": parse_pptx,
        ".ppt": parse_pptx,
        ".docx": parse_docx,
        ".doc": parse_docx,
        ".md": parse_markdown,
        ".markdown": parse_markdown,
        ".txt": parse_txt,
    }

    parser = parsers.get(suffix)
    if not parser:
        raise ValueError(f"不支持的文件格式: {suffix}")

    text = parser(str(path))
    return text, suffix.lstrip(".")


def parse_pdf(file_path: str) -> str:
    """解析PDF文件"""
    import fitz  # PyMuPDF
    doc = fitz.open(file_path)
    texts = []
    for page in doc:
        text = page.get_text("text")
        if text.strip():
            texts.append(text.strip())
    doc.close()
    return "\n\n".join(texts)


def parse_pptx(file_path: str) -> str:
    """解析PPT/PPTX文件（仅文字）"""
    from pptx import Presentation
    prs = Presentation(file_path)
    texts = []
    for slide_num, slide in enumerate(prs.slides, 1):
        slide_texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        slide_texts.append(text)
            elif shape.has_table:
                for row in shape.table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip(" |"):
                        slide_texts.append(row_text)
        if slide_texts:
            texts.append(f"[幻灯片 {slide_num}]\n" + "\n".join(slide_texts))
    return "\n\n".join(texts)


def parse_pptx_with_images(file_path: str, api_key: str = None, base_url: str = None, model: str = None) -> str:
    """
    解析PPT/PPTX文件，提取文字+嵌入图片，用多模态模型描述图片。

    Args:
        file_path: PPTX 文件路径
        api_key: 多模态 API Key
        base_url: 多模态 API Base URL
        model: 多模态模型名

    Returns:
        图文混排的文本（图片描述插入到对应幻灯片位置）
    """
    import base64
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    from io import BytesIO

    api_key = api_key or config.MULTIMODAL_API_KEY
    base_url = base_url or config.MULTIMODAL_BASE_URL
    model = model or config.MULTIMODAL_MODEL

    def describe_and_save(img_bytes: bytes, slide_num: int, img_idx: int) -> str:
        """用多模态模型描述图片并保存到本地，返回 Markdown 图片语法"""
        try:
            from openai import OpenAI
            from PIL import Image as PILImage
            from io import BytesIO
            import uuid
            client = OpenAI(api_key=api_key, base_url=base_url)
            # MiMo-V2.5: 图片放前面 + RGBA 模式
            pil_img = PILImage.open(BytesIO(img_bytes))
            if pil_img.mode != 'RGBA':
                pil_img = pil_img.convert('RGBA')
            buf = BytesIO()
            pil_img.save(buf, format='PNG')
            img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            # 保存图片到本地
            img_dir = Path(config.BASE_DIR) / "data" / "images"
            img_dir.mkdir(parents=True, exist_ok=True)
            img_name = f"slide{slide_num}_img{img_idx}_{uuid.uuid4().hex[:6]}.png"
            pil_img.save(str(img_dir / img_name), format='PNG')
            # 调多模态模型描述
            resp = client.chat.completions.create(
                model=model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                        {"type": "text", "text": "请用1-2句话描述这张图片的内容。如果是图表，描述数据和趋势。如果是截图，描述界面和信息。"}
                    ]
                }],
                max_tokens=200,
            )
            desc = (resp.choices[0].message.content or "").strip() or "图片"
            return f"![{desc}](/api/images/{img_name})"
        except Exception:
            return ""

    prs = Presentation(file_path)
    slides_output = []

    for slide_num, slide in enumerate(prs.slides, 1):
        parts = [f"[幻灯片 {slide_num}]"]

        # 提取文字
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        parts.append(text)
            elif shape.has_table:
                rows = []
                for row in shape.table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip(" |"):
                        rows.append(row_text)
                if rows:
                    parts.append("\n".join(rows))

        # 提取嵌入图片：描述+保存+生成 Markdown 图片语法
        img_idx = 0
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    image = shape.image
                    md_img = describe_and_save(image.blob, slide_num, img_idx)
                    if md_img:
                        parts.append(md_img)
                    img_idx += 1
                except Exception:
                    pass

        if len(parts) > 1:  # 有文字或图片描述
            slides_output.append("\n".join(parts))

    return "\n\n".join(slides_output)


def parse_docx(file_path: str) -> str:
    """解析DOCX文件"""
    from docx import Document
    doc = Document(file_path)
    texts = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            texts.append(text)
    # 也提取表格内容
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                texts.append(row_text)
    return "\n\n".join(texts)


def parse_markdown(file_path: str) -> str:
    """解析Markdown文件"""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def parse_txt(file_path: str) -> str:
    """解析纯文本文件"""
    # 尝试多种编码
    for encoding in ["utf-8", "gbk", "gb2312", "utf-16"]:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError(f"无法解码文件: {file_path}")


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    递归语义切分：将长文本分割为语义完整的片段。

    切分优先级：段落(\\n\\n) → 换行(\\n) → 句子(。！？) → 分句(；) → 逗号(，) → 字符(兜底)
    表格行（连续 |...| 行）作为原子单元，不拆分。

    Args:
        text: 原始文本
        chunk_size: 片段大小（字符数），默认 config.CHUNK_SIZE
        overlap: 片段重叠大小，默认 config.CHUNK_OVERLAP

    Returns:
        文本片段列表
    """
    chunk_size = chunk_size or config.CHUNK_SIZE
    overlap = overlap or config.CHUNK_OVERLAP

    if not text.strip():
        return []

    # ── 1. 表格保护：将连续表格行替换为占位符 ──
    table_blocks = []
    lines = text.split('\n')
    protected_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith('|') and stripped.endswith('|'):
            # 收集连续表格行
            table_rows = [stripped]
            j = i + 1
            while j < len(lines):
                s = lines[j].strip()
                if s.startswith('|') and s.endswith('|'):
                    table_rows.append(s)
                    j += 1
                else:
                    break
            placeholder = f'\n\n[TABLE_BLOCK_{len(table_blocks)}]\n\n'
            table_blocks.append('\n'.join(table_rows))
            protected_lines.append(placeholder)
            i = j
        else:
            protected_lines.append(line)
            i += 1
    protected_text = '\n'.join(protected_lines)

    # ── 2. 递归切分 ──
    separators = ['\n\n', '\n', '。', '！', '？', '；', '，']

    def recursive_split(text_to_split: str, seps: list) -> list:
        """按分隔符优先级逐级切分，最终按字符窗口拆分"""
        if not seps:
            # 兜底：按 chunk_size 强制切分，窗口间重叠
            result = []
            step = max(chunk_size - overlap, 1)
            for start in range(0, len(text_to_split), step):
                sub = text_to_split[start:start + chunk_size]
                if sub.strip():
                    result.append(sub.strip())
            return result

        sep = seps[0]
        remaining = seps[1:]

        if sep not in text_to_split:
            return recursive_split(text_to_split, remaining)

        parts = text_to_split.split(sep)
        result = []
        for part in parts:
            if not part.strip():
                continue
            if len(part) <= chunk_size:
                result.append(part.strip())
            else:
                result.extend(recursive_split(part, remaining))
        return result

    raw_chunks = recursive_split(protected_text, separators)

    # ── 3. 合并短片段 + 还原表格 ──
    chunks = []
    current = ''

    for chunk in raw_chunks:
        # 还原表格占位符
        for idx, table_text in enumerate(table_blocks):
            placeholder = f'[TABLE_BLOCK_{idx}]'
            if placeholder in chunk:
                chunk = chunk.replace(placeholder, f'\n{table_text}\n')

        if not current:
            current = chunk
        elif len(current) + len(chunk) + 1 <= chunk_size:
            current = current + '\n' + chunk
        else:
            if current.strip():
                chunks.append(current.strip())
            current = chunk

    if current.strip():
        chunks.append(current.strip())

    return chunks
