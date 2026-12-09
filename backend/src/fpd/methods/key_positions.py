"""固定翼常规指定高度离场，依据及边界见 docs/software/tool-defaults.md。"""


class KeyPositionInputError(ValueError):
    pass


def departure_tp_distance(
    der_elevation_m: float, turn_altitude_m: float, pdg_percent: float
) -> float:
    # I-3-3 §3.3.2.4：指定转弯高不能低于本切片的 120 m 条件。
    if turn_altitude_m < der_elevation_m + 120:
        raise KeyPositionInputError("目标转弯标高不得低于 DER 标高以上 120 m")
    # I-3-2 §2.2.6、I-3-3 §3.3.5.2：PDG 从 DER 以上 5 m 起算。
    return (turn_altitude_m - der_elevation_m - 5) / (pdg_percent / 100)
