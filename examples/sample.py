"""Generate a synthetic notebook in output/ for testing without personal data."""

from pathlib import Path

import pymupdf


def create_sample(path):
    with pymupdf.open() as document:
        page = document.new_page(width=440, height=300)
        for y in range(20, 300, 20):
            page.draw_line((0, y), (440, y), color=(0.8, 0.87, 0.93), width=0.6)
        ink = (0.08, 0.19, 0.34)
        page.insert_text((25, 55), "Field notes", fontname="heit", fontsize=24, color=ink)
        page.insert_text((25, 95), "Compare the two roof shapes.", fontsize=16, color=ink)
        for x, rise in [(26, 44), (236, 16)]:
            box = [(x, 118), (x + 174, 118), (x + 174, 272), (x, 272), (x, 118)]
            border = page.add_ink_annot([box])
            border.set_colors(stroke=(0.14, 0.52, 0.46))
            border.set_border(width=2)
            border.update()
            house = page.add_ink_annot(
                [
                    [(x + 34, 189), (x + 87, 189 - rise), (x + 141, 190)],
                    [(x + 46, 180), (x + 45, 237), (x + 129, 238), (x + 128, 181)],
                    [(x + 75, 237), (x + 76, 207), (x + 98, 208), (x + 99, 237)],
                ]
            )
            house.set_colors(stroke=ink)
            house.set_border(width=3)
            house.update()
        document.save(path)


if __name__ == "__main__":
    target = Path("output/Field notes.pdf")
    target.parent.mkdir(exist_ok=True)
    with target.open("xb") as stream:
        create_sample(stream)
    print(target)
