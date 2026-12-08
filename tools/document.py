import io

from markitdown import MarkItDown, StreamInfo


def binary_document_to_markdown(binary_data: bytes, file_type: str) -> str:
    """Convert binary PDF or Word (.docx) data to Markdown.

    Args:
        binary_data: The raw bytes of the document.
        file_type: The file extension, such as "pdf" or "docx" (a leading
            dot is allowed).

    Returns:
        The document's contents as Markdown text.
    """
    md = MarkItDown()
    extension = "." + file_type.lower().lstrip(".")
    file_obj = io.BytesIO(binary_data)
    stream_info = StreamInfo(extension=extension)
    result = md.convert(file_obj, stream_info=stream_info)
    return result.text_content
