import zipfile, re, sys
from pathlib import Path

p = Path(r"C:\Users\65091\Desktop\BlockChain\审稿意见.docx")
with zipfile.ZipFile(p) as z:
    names = z.namelist()
    print([n for n in names if n.endswith(".xml")][:20])
    xml = z.read("word/document.xml").decode("utf-8")

# paragraphs
paras = re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)
out = []
for para in paras:
    texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", para, flags=re.S)
    line = "".join(texts)
    line = (line.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                .replace("&quot;", '"').replace("&apos;", "'"))
    out.append(line)
text = "\n".join(out)
print("CHARS", len(text))
Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\notes\_reviews.txt").write_text(text, encoding="utf-8")
print(text[:3000])
