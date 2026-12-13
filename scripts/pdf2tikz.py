"""把 PDF 里的矢量图元转换为 TikZ 代码。

仅在用户明确选择 Graph TikZ 重绘时使用。本脚本只生成代码，不自动判定重绘是否成功；
编译与整页复核按 SKILL.md 的常规流程执行。
"""
from __future__ import annotations

import pymupdf


def hx(c):
    return "%02X%02X%02X" % tuple(int(round(v * 255)) for v in c)


def paths(pg, rect, tol=6):
    out = []
    for d in pg.get_drawings():
        r = pymupdf.Rect(d["rect"])
        if not (r & rect).get_area():
            continue
        items = []
        for it in d["items"]:
            op = it[0]
            if op == "l":
                p1, p2 = it[1], it[2]
                items.append(("l", (p1.x, p1.y), (p2.x, p2.y)))
            elif op == "c":
                pts = [it[1], it[2], it[3], it[4]]
                items.append(("c", tuple((p.x, p.y) for p in pts)))
            elif op == "re":
                q = it[1]
                items.append(("re", (q.x0, q.y0, q.x1, q.y1)))
            elif op == "qu":
                q = it[1]
                items.append(("qu", [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.ll.x, q.ll.y), (q.lr.x, q.lr.y)]))
        if items:
            out.append(
                dict(
                    items=items,
                    fill=d.get("fill"),
                    color=d.get("color") or (0, 0, 0),
                    width=d.get("width") or 0.4,
                )
            )
    return out


def tikz(pg, rect, body_scale=1.0):
    X0, Y1 = rect.x0, rect.y1

    def P(x, y):
        return "(%.2f,%.2f)" % ((x - X0) * body_scale, (Y1 - y) * body_scale)

    lines = [
        r"\begin{tikzpicture}[x=1pt,y=1pt,line cap=round,line join=round]",
        r"\useasboundingbox (0,0) rectangle (%.2f,%.2f);" % ((rect.x1 - X0) * body_scale, (Y1 - rect.y0) * body_scale),
    ]
    for d in paths(pg, rect):
        col = hx(d["color"])
        w = max(0.2, d["width"])
        fill = ""
        if d["fill"] is not None:
            fill = ",fill={rgb,255:red,%d;green,%d;blue,%d}" % tuple(int(v * 255) for v in d["fill"])
        for it in d["items"]:
            op = it[0]
            if op == "l":
                lines.append(
                    r"\draw[color={rgb,255:red,%d;green,%d;blue,%d},line width=%.2fpt%s] %s -- %s;"
                    % (int(d["color"][0] * 255), int(d["color"][1] * 255), int(d["color"][2] * 255), w, fill, P(*it[1]), P(*it[2]))
                )
            elif op == "c":
                p = it[1]
                lines.append(
                    r"\draw[color={rgb,255:red,%d;green,%d;blue,%d},line width=%.2fpt%s] %s .. controls %s and %s .. %s;"
                    % (
                        int(d["color"][0] * 255),
                        int(d["color"][1] * 255),
                        int(d["color"][2] * 255),
                        w,
                        fill,
                        P(*p[0]),
                        P(*p[1]),
                        P(*p[2]),
                        P(*p[3]),
                    )
                )
            elif op == "re":
                x0, y0, x1, y1 = it[1]
                lines.append(
                    r"\draw[color={rgb,255:red,%d;green,%d;blue,%d},line width=%.2fpt%s] %s rectangle %s;"
                    % (int(d["color"][0] * 255), int(d["color"][1] * 255), int(d["color"][2] * 255), w, fill, P(x0, y1), P(x1, y0))
                )
            elif op == "qu":
                pts = it[1]
                lines.append(
                    r"\draw[color={rgb,255:red,%d;green,%d;blue,%d},line width=%.2fpt%s] %s -- %s -- %s -- %s -- cycle;"
                    % (
                        int(d["color"][0] * 255),
                        int(d["color"][1] * 255),
                        int(d["color"][2] * 255),
                        w,
                        fill,
                        P(*pts[0]),
                        P(*pts[1]),
                        P(*pts[3]),
                        P(*pts[2]),
                    )
                )

    for b in pg.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text:
                continue
            x, y = line["spans"][0]["origin"]
            if not rect.contains(pymupdf.Point(x, y)):
                continue
            size = max(s["size"] for s in line["spans"])
            text = text.replace("\\", r"\textbackslash").replace("$", r"\$").replace("&", r"\&")
            text = text.replace("#", r"\#").replace("%", r"\%").replace("_", r"\_")
            lines.append(
                r"\node[anchor=base,inner sep=0,outer sep=0,font=\fontsize{%.2f}{%.2f}\selectfont] at %s {%s};"
                % (size, size * 1.1, P(x, y), text)
            )
    lines.append(r"\end{tikzpicture}")
    return "\n".join(lines)
