import sys
import json
from markitdown import MarkItDown

if __name__ == "__main__":
    pdf_path = sys.argv[1]
    mk = MarkItDown()
    result = mk.convert(pdf_path)
    print(json.dumps({"markdown": result.text_content}))
