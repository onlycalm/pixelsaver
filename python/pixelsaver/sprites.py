"""字符画 sprite 解析工具。

sprite 用字符串矩阵 + 图例描述，例如：

    BOAT = make_sprite([
        "..oooo..",
        ".o####o.",
    ], {"o": 22, "#": 23})

图例中的值可以是调色板索引，也可以是 None（透明）。未登记的字符
按透明处理，方便快速迭代。
"""


def make_sprite(rows, legend):
    """把字符串矩阵转成 {"w", "h", "data"} 结构。"""
    width = max((len(row) for row in rows), default=0)
    height = len(rows)
    data = []
    for row in rows:
        cells = []
        for x in range(width):
            ch = row[x] if x < len(row) else "."
            cells.append(legend.get(ch))
        data.append(cells)
    return {"w": width, "h": height, "data": data}
