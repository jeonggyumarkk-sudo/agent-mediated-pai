import sys, zipfile, re
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def extract(pptx_path):
    z = zipfile.ZipFile(pptx_path)
    slides = sorted(
        [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)],
        key=lambda n: int(re.search(r"(\d+)", n).group(1)),
    )
    print(f"==== {pptx_path} ({len(slides)} slides) ====")
    for n in slides:
        xml = z.read(n).decode("utf-8", errors="ignore")
        texts = re.findall(r"<a:t>([^<]*)</a:t>", xml)
        idx = int(re.search(r"(\d+)", n).group(1))
        print(f"\n## Slide {idx}")
        for t in texts:
            t = t.strip()
            if t:
                print(f"- {t}")
    # notes
    notes = sorted(
        [n for n in z.namelist() if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)],
        key=lambda n: int(re.search(r"(\d+)", n).group(1)),
    )
    if notes:
        print(f"\n==== NOTES ({len(notes)}) ====")
        for n in notes:
            xml = z.read(n).decode("utf-8", errors="ignore")
            texts = [t.strip() for t in re.findall(r"<a:t>([^<]*)</a:t>", xml) if t.strip()]
            if texts:
                idx = int(re.search(r"(\d+)", n).group(1))
                print(f"\n## NotesSlide {idx}")
                for t in texts:
                    print(f"- {t}")

for p in sys.argv[1:]:
    extract(p)
