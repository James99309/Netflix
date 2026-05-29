"""Geometry utilities — pure functions, no side effects."""


def point_in_polygon(lng, lat, polygon):
    """Ray casting point-in-polygon test.

    Args:
        lng, lat: 测试点经纬度 (float)
        polygon: [[lng, lat], ...] 闭合或不闭合都支持. 至少 3 点.

    Returns:
        bool. polygon 不合法 (None / 空 / < 3 点) 返回 False.
    """
    if not polygon or len(polygon) < 3:
        return False
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i][0], polygon[i][1]
        xj, yj = polygon[j][0], polygon[j][1]
        intersect = ((yi > lat) != (yj > lat)) and \
            (lng < (xj - xi) * (lat - yi) / (yj - yi + 1e-15) + xi)
        if intersect:
            inside = not inside
        j = i
    return inside
