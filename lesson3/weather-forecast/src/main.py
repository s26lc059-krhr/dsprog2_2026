import datetime

import flet as ft
import requests

AREA_URL = "http://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"
WEEKDAYS = ["月", "火", "水", "木", "金", "土", "日"]
DEFAULT_OFFICE = "130000"  # 起動時に自動表示する地域（東京都）
MAX_COVERED = 20           # 「対象市区町村」に表示する最大数

# ---- 配色 -------------------------------------------------------
BG = "#0B1220"          # 背景
PANEL = "#16213A"       # パネル
PANEL_HI = "#22315A"    # 選択中のパネル
PILL = "#26324F"        # ピル(未選択)
ACCENT = "#FBBF24"      # アンバー
RAIN = "#38BDF8"        # シアン
COLD = "#93C5FD"        # 最低気温
HOT = "#FDBA74"         # 最高気温
TEXT = "#E5EAF5"
SUBTEXT = "#8A97B5"

# 気象庁の天気コード → 天気名 (主なもの。未登録コードはコード番号を表示)
CODE_TEXT = {
    "100": "晴れ", "101": "晴れ時々くもり", "102": "晴れ一時雨", "103": "晴れ時々雨",
    "104": "晴れ一時雪", "105": "晴れ時々雪", "110": "晴れのち時々くもり",
    "111": "晴れのちくもり", "112": "晴れのち一時雨", "113": "晴れのち時々雨",
    "114": "晴れのち雨", "115": "晴れのち一時雪", "116": "晴れのち時々雪",
    "117": "晴れのち雪", "200": "くもり", "201": "くもり時々晴れ",
    "202": "くもり一時雨", "203": "くもり時々雨", "204": "くもり一時雪",
    "205": "くもり時々雪", "206": "くもり一時雨か雪", "207": "くもり時々雨か雪",
    "208": "くもり一時雨か雷雨", "209": "霧", "210": "くもりのち時々晴れ",
    "211": "くもりのち晴れ", "212": "くもりのち一時雨", "213": "くもりのち時々雨",
    "214": "くもりのち雨", "215": "くもりのち一時雪", "216": "くもりのち時々雪",
    "217": "くもりのち雪", "218": "くもりのち雨か雪", "300": "雨",
    "301": "雨時々晴れ", "302": "雨時々止む", "303": "雨時々雪", "304": "雨か雪",
    "306": "大雨", "308": "雨で暴風を伴う", "311": "雨のち晴れ", "313": "雨のちくもり",
    "314": "雨のち時々雪", "315": "雨のち雪", "400": "雪", "401": "雪時々晴れ",
    "402": "雪時々止む", "403": "雪時々雨", "405": "大雪", "411": "雪のち晴れ",
    "413": "雪のちくもり", "414": "雪のち雨",
}


# ---------------------------------------------------------------
# API アクセス
# ---------------------------------------------------------------
def fetch_area_json() -> dict:
    return requests.get(AREA_URL, timeout=10).json()


def fetch_forecast_json(code: str) -> list:
    return requests.get(FORECAST_URL.format(code=code), timeout=10).json()


# ---------------------------------------------------------------
# 表示用ヘルパー
# ---------------------------------------------------------------
def weather_icon(code) -> str:
    """天気コード → 絵文字 (簡易判定)"""
    try:
        c = int(code)
    except (TypeError, ValueError):
        return "❓"
    head, tail = c // 100, c % 100
    if head == 4:
        return "❄️"
    if head == 3:
        if tail in (8, 50):
            return "⛈️"
        if tail in (1, 11, 16, 20, 23, 24, 25):
            return "🌦️"
        if tail in (3, 4, 9, 14, 15, 17, 26, 27, 29, 40, 61):
            return "🌨️"
        return "🌧️"
    if head == 2:
        if tail in (0, 9, 31):
            return "☁️"
        if tail in (1, 10, 11, 23):
            return "⛅"
        if tail in (4, 5, 6, 7, 15, 16, 17, 18, 28, 29, 30, 60, 70, 81):
            return "🌨️"
        return "🌧️"
    if head == 1:
        if tail in (0, 30, 31, 32):
            return "☀️"
        if tail in (1, 10, 11):
            return "🌤️"
        if tail in (4, 5, 15, 16, 17, 24, 60, 70, 81):
            return "🌨️"
        return "🌦️"
    return "❓"


def fmt_date_long(d: str) -> str:
    """'2026-12-15' -> '2026年12月15日 (火)'"""
    dt = datetime.date.fromisoformat(d)
    return f"{dt.year}年{dt.month}月{dt.day}日 ({WEEKDAYS[dt.weekday()]})"


def fmt_date_short(d: str) -> str:
    """'2026-12-15' -> '12/15 (火)'"""
    dt = datetime.date.fromisoformat(d)
    return f"{dt.month}/{dt.day} ({WEEKDAYS[dt.weekday()]})"


def to_int(v):
    if v in ("", None):
        return None
    try:
        return int(v)
    except ValueError:
        return None


def sym_padding(h: int, v: int):
    """Flet のバージョン差(ft.Padding / ft.padding)を吸収"""
    if hasattr(ft, "Padding") and hasattr(ft.Padding, "symmetric"):
        return ft.Padding.symmetric(horizontal=h, vertical=v)
    if hasattr(ft, "padding") and hasattr(ft.padding, "symmetric"):
        return ft.padding.symmetric(horizontal=h, vertical=v)
    return h


def temp_str(v) -> str:
    return f"{v}°" if v is not None else "--°"


# ---------------------------------------------------------------
# 予報JSONの整形（予報区を指定できるように拡張）
#   area_code: 予報区コード (例 "130010")。None なら先頭の予報区
# ---------------------------------------------------------------
def parse_forecast(data: list, area_code=None) -> dict:
    days = {}

    def get_day(d):
        return days.setdefault(
            d,
            {"date": d, "code": None, "text": "", "tmin": None, "tmax": None,
             "pop": None, "slots": [], "_temps": []},
        )

    def pick(areas, code):
        """コードが一致するエリアを返す。無ければ先頭"""
        for a in areas:
            if a["area"]["code"] == code:
                return a
        return areas[0]

    short = data[0]

    # ---- 予報区の一覧 (天気の timeSeries から) ------------------
    sub_areas = []
    for ts in short["timeSeries"]:
        if "weatherCodes" in ts["areas"][0]:
            sub_areas = [(a["area"]["code"], a["area"]["name"]) for a in ts["areas"]]
            break
    codes = [c for c, _ in sub_areas]
    if area_code not in codes:
        area_code = codes[0] if codes else None
    idx = codes.index(area_code) if area_code in codes else 0
    area_name = dict(sub_areas).get(area_code, "")
    temp_point = {"code": None, "name": ""}

    # ---- data[0]: 直近(約3日) -----------------------------------
    for ts in short["timeSeries"]:
        areas = ts["areas"]
        first = areas[0]
        if "weatherCodes" in first:
            area = pick(areas, area_code)
            for i, t in enumerate(ts["timeDefines"]):
                day = get_day(t[:10])
                day["code"] = area["weatherCodes"][i]
                if i < len(area.get("weathers", [])):
                    day["text"] = area["weathers"][i].replace("\u3000", " ")
        elif "pops" in first:
            area = pick(areas, area_code)
            for t, p in zip(ts["timeDefines"], area["pops"]):
                p = to_int(p)
                if p is not None:
                    get_day(t[:10])["slots"].append((int(t[11:13]), p))
        elif "temps" in first:
            # 気温は「観測地点」単位。予報区と同数なら同じ並びで対応させる
            area = areas[idx] if len(areas) == len(sub_areas) else first
            temp_point = {"code": area["area"]["code"], "name": area["area"]["name"]}
            for t, v in zip(ts["timeDefines"], area["temps"]):
                v = to_int(v)
                if v is not None:
                    get_day(t[:10])["_temps"].append(v)

    # ---- data[1]: 週間予報 -------------------------------------
    weekly_pop, weekly_tmin, weekly_tmax = {}, {}, {}
    if len(data) > 1:
        for ts in data[1]["timeSeries"]:
            areas = ts["areas"]
            first = areas[0]
            dates = [t[:10] for t in ts["timeDefines"]]
            if "weatherCodes" in first:
                area = pick(areas, area_code)
                for i, d in enumerate(dates):
                    day = get_day(d)
                    if day["code"] is None:
                        day["code"] = area["weatherCodes"][i]
                        day["text"] = CODE_TEXT.get(str(area["weatherCodes"][i]), "")
                    weekly_pop[d] = to_int(area.get("pops", [""] * len(dates))[i])
            if "tempsMin" in first:
                area = pick(areas, temp_point["code"]) if temp_point["code"] else first
                for i, d in enumerate(dates):
                    get_day(d)
                    weekly_tmin[d] = to_int(area["tempsMin"][i])
                    weekly_tmax[d] = to_int(area["tempsMax"][i])

    # ---- 統合 --------------------------------------------------
    result = []
    for d in sorted(days):
        day = days[d]
        temps = day.pop("_temps")
        day["tmin"] = weekly_tmin.get(d)
        day["tmax"] = weekly_tmax.get(d)
        if day["tmin"] is None and day["tmax"] is None and len(temps) >= 2:
            day["tmin"], day["tmax"] = min(temps), max(temps)
        day["pop"] = weekly_pop.get(d)
        if day["pop"] is None and day["slots"]:
            day["pop"] = max(p for _, p in day["slots"])
        day["slots"].sort()
        if not day["text"] and day["code"]:
            day["text"] = CODE_TEXT.get(str(day["code"]), f"コード{day['code']}")
        result.append(day)

    return {
        "sub_areas": sub_areas,
        "area_code": area_code,
        "area_name": area_name,
        "temp_point": temp_point["name"],
        "office": short.get("publishingOffice", ""),
        "report": short.get("reportDatetime", "")[:16].replace("T", " "),
        "days": result,
    }


# ---------------------------------------------------------------
# メイン
# ---------------------------------------------------------------
def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG
    page.padding = 24

    state = {
        "center": None, "office": None, "office_name": "",
        "raw": None, "fc": None, "sel": 0,
    }

    # ---- 地域データ ------------------------------------------
    try:
        area_json = fetch_area_json()
    except Exception as e:
        area_json = {"centers": {}, "offices": {}}
        load_error = f"地域リストの取得に失敗しました: {e}"
    else:
        load_error = ""
    centers = area_json["centers"]
    offices = area_json["offices"]

    def covered_text(area_code: str) -> str:
        """予報区に含まれる市区町村名 (class10s → class15s → class20s)"""
        c10 = area_json.get("class10s", {}).get(area_code)
        if not c10:
            return ""
        names = []
        for c15 in c10.get("children", []):
            for c20 in area_json.get("class15s", {}).get(c15, {}).get("children", []):
                n = area_json.get("class20s", {}).get(c20, {}).get("name")
                if n:
                    names.append(n)
        if not names:
            return ""
        text = "、".join(names[:MAX_COVERED])
        if len(names) > MAX_COVERED:
            text += f" ほか{len(names) - MAX_COVERED}"
        return "対象: " + text

    # ===== 上部: タイトル + 地域ピル =============================
    title = ft.Row(
        [
            ft.Text("🌙", size=30),
            ft.Text("天気予報", size=20, color=TEXT),
        ],
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    updated_text = ft.Text("", size=12, color=SUBTEXT)

    center_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)  # 地方（横スクロール）
    office_row = ft.Row(spacing=8, run_spacing=8, wrap=True)    # 都道府県
    sub_label = ft.Text("予報区", size=12, color=SUBTEXT, visible=False)
    sub_row = ft.Row(spacing=8, run_spacing=8, wrap=True, visible=False)  # 予報区

    def pill(label: str, active: bool, on_click):
        return ft.Container(
            content=ft.Text(
                label,
                size=13,
                weight=ft.FontWeight.BOLD if active else ft.FontWeight.NORMAL,
                color="#1B1B1B" if active else TEXT,
            ),
            bgcolor=ACCENT if active else PILL,
            padding=sym_padding(16, 8),
            border_radius=20,
            on_click=on_click,
        )

    def render_centers():
        center_row.controls.clear()
        for c_code, c in centers.items():
            center_row.controls.append(
                pill(c["name"], c_code == state["center"], lambda e, k=c_code: on_center(k))
            )

    def render_offices():
        office_row.controls.clear()
        if state["center"] is None:
            return
        for o_code in centers[state["center"]].get("children", []):
            o = offices.get(o_code)
            if o:
                office_row.controls.append(
                    pill(o["name"], o_code == state["office"], lambda e, k=o_code: on_office(k))
                )

    def render_subs():
        """予報区ピル。予報区が1つだけなら非表示"""
        sub_row.controls.clear()
        fc = state["fc"]
        subs = fc["sub_areas"] if fc else []
        for code, name in subs:
            sub_row.controls.append(
                pill(name, code == fc["area_code"], lambda e, k=code: on_sub(k))
            )
        show = len(subs) > 1
        sub_label.visible = show
        sub_row.visible = show

    def on_center(c_code):
        state["center"] = c_code
        render_centers()
        render_offices()
        page.update()

    # ===== 本体: 左ヒーロー / 右週間リスト =========================
    hero = ft.Container(bgcolor=PANEL, border_radius=20, padding=24)
    hourly = ft.Container(bgcolor=PANEL, border_radius=20, padding=24)
    week_list = ft.Column(spacing=8)
    week_panel = ft.Container(
        bgcolor=PANEL,
        border_radius=20,
        padding=20,
        content=ft.Column(
            [ft.Text("週間予報", size=16, weight=ft.FontWeight.BOLD, color=TEXT), week_list],
            spacing=12,
        ),
    )

    def message_panel(text: str, color=SUBTEXT):
        return ft.Text(text, size=14, color=color)

    def render_hero():
        fc = state["fc"]
        d = fc["days"][state["sel"]]
        pop = f"{d['pop']}%" if d["pop"] is not None else "--%"
        covered = covered_text(fc["area_code"])
        point = f"気温の観測地点: {fc['temp_point']}" if fc["temp_point"] else ""
        notes = [t for t in (point, covered) if t]

        controls = [
            ft.Text(state["office_name"] + "・" + fc["area_name"], size=13, color=SUBTEXT),
            ft.Text(fmt_date_long(d["date"]), size=16, weight=ft.FontWeight.BOLD, color=TEXT),
            ft.Row(
                [
                    ft.Text(weather_icon(d["code"]), size=84),
                    ft.Column(
                        [
                            ft.Text(d["text"], size=18, weight=ft.FontWeight.BOLD, color=TEXT),
                            ft.Row(
                                [
                                    ft.Text(temp_str(d["tmax"]), size=44, weight=ft.FontWeight.W_800, color=HOT),
                                    ft.Text("/", size=28, color=SUBTEXT),
                                    ft.Text(temp_str(d["tmin"]), size=28, color=COLD),
                                ],
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.END,
                            ),
                        ],
                        spacing=2,
                    ),
                ],
                spacing=20,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Row(
                [
                    ft.Text("☔", size=18),
                    ft.Text(f"降水確率 {pop}", size=15, color=RAIN, weight=ft.FontWeight.BOLD),
                ],
                spacing=6,
            ),
        ]
        for n in notes:
            controls.append(ft.Text(n, size=11, color=SUBTEXT))
        hero.content = ft.Column(controls, spacing=10)

    def render_hourly():
        d = state["fc"]["days"][state["sel"]]
        head = ft.Text("時間帯別 降水確率", size=16, weight=ft.FontWeight.BOLD, color=TEXT)
        if not d["slots"]:
            hourly.content = ft.Column(
                [head, message_panel("この日の時間帯別データはありません（発表は約2日先まで）")],
                spacing=12,
            )
            return
        bars = []
        for h, p in d["slots"]:
            bars.append(
                ft.Column(
                    [
                        ft.Text(f"{p}%", size=13, color=RAIN, weight=ft.FontWeight.BOLD),
                        ft.Container(
                            width=44,
                            height=max(p * 1.2, 4),
                            bgcolor=RAIN,
                            border_radius=8,
                        ),
                        ft.Text(f"{h:02d}-{h + 6:02d}時", size=11, color=SUBTEXT),
                    ],
                    alignment=ft.MainAxisAlignment.END,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                )
            )
        hourly.content = ft.Column(
            [
                head,
                ft.Container(
                    height=190,
                    content=ft.Row(
                        bars,
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                ),
            ],
            spacing=12,
        )

    def render_week():
        week_list.controls.clear()
        for i, d in enumerate(state["fc"]["days"]):
            pop = f"{d['pop']}%" if d["pop"] is not None else "--%"
            active = i == state["sel"]
            week_list.controls.append(
                ft.Container(
                    bgcolor=PANEL_HI if active else None,
                    border_radius=14,
                    padding=12,
                    on_click=lambda e, idx=i: on_day_click(idx),
                    content=ft.Row(
                        [
                            ft.Text(
                                fmt_date_short(d["date"]), width=86, size=13,
                                color=ACCENT if active else TEXT,
                                weight=ft.FontWeight.BOLD if active else ft.FontWeight.NORMAL,
                            ),
                            ft.Text(weather_icon(d["code"]), size=26),
                            ft.Text(d["text"], size=12, color=SUBTEXT, expand=True),
                            ft.Text(f"☔{pop}", size=13, color=RAIN, width=64),
                            ft.Text(temp_str(d["tmax"]), size=14, color=HOT, width=40,
                                    text_align=ft.TextAlign.RIGHT),
                            ft.Text(temp_str(d["tmin"]), size=14, color=COLD, width=40,
                                    text_align=ft.TextAlign.RIGHT),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )

    def render_all():
        render_subs()
        render_hero()
        render_hourly()
        render_week()

    def apply_forecast(area_code=None, keep_sel=False):
        """保存済みの予報JSONを、指定した予報区で整形して表示"""
        fc = parse_forecast(state["raw"], area_code)
        state["fc"] = fc
        if keep_sel:
            state["sel"] = min(state["sel"], len(fc["days"]) - 1)
        else:
            state["sel"] = 0
        updated_text.value = f"発表: {fc['office']}  {fc['report']}"
        render_all()

    def on_day_click(idx):
        state["sel"] = idx
        render_hero()
        render_hourly()
        render_week()
        page.update()

    def on_sub(code):
        apply_forecast(code, keep_sel=True)  # 再取得は不要（同じJSONを使い回す）
        page.update()

    def on_office(code):
        state["office"] = code
        state["office_name"] = offices[code]["name"]
        state["fc"] = None
        render_offices()
        render_subs()
        hero.content = ft.ProgressRing(color=ACCENT)
        hourly.content = None
        week_list.controls.clear()
        updated_text.value = "読み込み中..."
        page.update()

        try:
            state["raw"] = fetch_forecast_json(code)
            apply_forecast()
        except Exception as e:
            hero.content = message_panel(f"取得に失敗しました: {e}", "#F87171")
            updated_text.value = ""
        page.update()

    # ===== レイアウト組み立て =====================================
    left = ft.Column([hero, hourly], spacing=16, expand=2)
    right = ft.Column([week_panel], spacing=16, expand=3)

    page.add(
        ft.Column(
            [
                ft.Row([title, updated_text], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text("地方", size=12, color=SUBTEXT),
                center_row,
                ft.Text("都道府県", size=12, color=SUBTEXT),
                office_row,
                sub_label,
                sub_row,
                ft.Divider(color=PILL),
                ft.Text(load_error, color="#F87171", visible=bool(load_error)),
                ft.Row([left, right], spacing=16, vertical_alignment=ft.CrossAxisAlignment.START),
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
    )

    # 起動時に東京都を自動表示
    render_centers()
    if DEFAULT_OFFICE in offices:
        for c_code, c in centers.items():
            if DEFAULT_OFFICE in c.get("children", []):
                state["center"] = c_code
                break
        render_centers()
        render_offices()
        page.update()
        on_office(DEFAULT_OFFICE)
    else:
        hero.content = message_panel("上のメニューから地域を選択してください")
        page.update()


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)
