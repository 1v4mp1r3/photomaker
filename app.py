from __future__ import annotations

from io import BytesIO
from pathlib import Path
from time import time

import streamlit as st
from PIL import Image

from photomaker.assets import list_images
from photomaker.config import load_config
from photomaker.pipeline import PhotoPipeline, ProcessOptions


ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "config" / "default.yaml"


def image_to_png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def get_pipeline() -> PhotoPipeline:
    return PhotoPipeline(load_config(CONFIG_PATH))


def count_assets(path: Path) -> int:
    return len(list_images(path))


TRANSLATIONS = {
    "ru": {
        "language": "Язык",
        "toolbox": "Панель",
        "process": "Процесс",
        "title_label": "Photomaker - локальный редактор",
        "pics": "pics для 52/48",
        "stickers_count": "stickers",
        "dataset": "after для ЦК",
        "photo": "Фото",
        "split": "Split-screen 52/48",
        "smooth_transition": "Сглаживать переход",
        "transition_effect": "Эффект перехода",
        "transition_shape": "Форма перехода",
        "transition_intensity": "Интенсивность перехода",
        "edge_processing": "Обработка краёв",
        "edge_effect": "Эффект краёв",
        "edge_shape": "Форма краёв",
        "edge_intensity": "Интенсивность краёв",
        "color_loss": "Потеря цвета исходника",
        "stickers": "Добавить стикер",
        "outline": "Добавлять аутлайн",
        "effects": "Добавить эффекты",
        "particles": "Наложить texture particles",
        "randomize": "Новый рандом при обработке",
        "seed": "Seed",
        "create": "Создать",
        "upload_hint": "Загрузи фото слева, потом нажми «Создать».",
        "source": "Исходник",
        "result": "Результат",
        "result_hint": "Результат появится здесь.",
        "download": "Скачать PNG",
        "pixelate": "Пикселизация",
        "blur": "Размытие",
        "pixelsort": "Pixelsort",
        "dynamic": "Динамический",
        "static": "Статический",
        "dynamic_f": "Динамическая",
        "static_f": "Статическая",
    },
    "en": {
        "language": "Language",
        "toolbox": "Toolbox",
        "process": "Process",
        "title_label": "Photomaker - local editor",
        "pics": "pics for 52/48",
        "stickers_count": "stickers",
        "dataset": "after refs",
        "photo": "Photo",
        "split": "Split-screen 52/48",
        "smooth_transition": "Smooth transition",
        "transition_effect": "Transition effect",
        "transition_shape": "Transition shape",
        "transition_intensity": "Transition intensity",
        "edge_processing": "Edge processing",
        "edge_effect": "Edge effect",
        "edge_shape": "Edge shape",
        "edge_intensity": "Edge intensity",
        "color_loss": "Source color loss",
        "stickers": "Add sticker",
        "outline": "Add outline",
        "effects": "Add effects",
        "particles": "Apply texture particles",
        "randomize": "New random on process",
        "seed": "Seed",
        "create": "Create",
        "upload_hint": "Upload a photo on the left, then press Create.",
        "source": "Source",
        "result": "Result",
        "result_hint": "Result will appear here.",
        "download": "Download PNG",
        "pixelate": "Pixelate",
        "blur": "Blur",
        "pixelsort": "Pixelsort",
        "dynamic": "Dynamic",
        "static": "Static",
        "dynamic_f": "Dynamic",
        "static_f": "Static",
    },
}


def tr(key: str) -> str:
    return TRANSLATIONS[st.session_state.get("lang", "ru")][key]


st.set_page_config(
    page_title="Photomaker",
    page_icon="PM",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root {
        --win-bg: #008080;
        --win-face: #c0c0c0;
        --win-dark: #808080;
        --win-darker: #404040;
        --win-light: #ffffff;
        --win-blue: #000080;
        --win-text: #000000;
      }
      html, body, [data-testid="stAppViewContainer"] {
        background: var(--win-bg);
        color: var(--win-text);
        font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
      }
      [data-testid="stHeader"] { background: transparent; }
      [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }
      [data-testid="collapsedControl"],
      [data-testid="stSidebarCollapseButton"],
      button[kind="header"] {
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
      }
      .block-container { padding-top: 1rem; max-width: 1180px; }
      [data-testid="stSidebar"] {
        display: block !important;
        visibility: visible !important;
        transform: none !important;
        left: 0 !important;
        margin-left: 0 !important;
        opacity: 1 !important;
        width: 300px !important;
        min-width: 300px;
        background: var(--win-face);
        border-right: 2px solid var(--win-darker);
        box-shadow: inset -1px 0 0 var(--win-dark);
      }
      [data-testid="stSidebar"][aria-expanded="false"] {
        display: block !important;
        transform: none !important;
        width: 300px !important;
        min-width: 300px !important;
      }
      [data-testid="stSidebar"] * { color: var(--win-text); }
      h1, h2, h3 {
        color: var(--win-text) !important;
        letter-spacing: 0;
        text-transform: none;
        text-shadow: none;
      }
      .mach-title {
        border: 2px solid;
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        border-radius: 0;
        padding: 0;
        background: var(--win-face);
        box-shadow: 1px 1px 0 #000;
        margin-bottom: 10px;
      }
      .tool-strip {
        display: flex;
        align-items: center;
        gap: 8px;
        border: 2px solid;
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        background: var(--win-face);
        color: var(--win-text);
        padding: 3px;
        font-size: .82rem;
      }
      .tool-strip span:first-child {
        color: var(--win-text);
        font-size: .9rem;
        font-weight: 700;
        margin-right: auto;
      }
      .tool-strip span:not(:first-child) { display: none; }
      .tool-strip b {
        border: 2px solid;
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        color: var(--win-text);
        padding: 3px 8px;
        background: var(--win-face);
      }
      .mach-title .label {
        color: var(--win-light);
        background: var(--win-blue);
        font-size: .82rem;
        padding: 4px 8px;
        text-transform: none;
      }
      .mach-title .name {
        color: var(--win-text);
        font-size: 1.45rem;
        font-style: normal;
        font-weight: 700;
        line-height: 1.05;
        text-shadow: none;
        padding: 14px 12px;
      }
      .asset-row {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 8px;
        margin: 8px 0 12px;
      }
      .asset-box {
        border: 2px solid;
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        border-radius: 0;
        padding: 10px;
        background: var(--win-face);
        box-shadow: 1px 1px 0 #000;
      }
      .asset-box:first-child {
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        box-shadow: 1px 1px 0 #000;
      }
      .asset-box b {
        display: block;
        color: var(--win-text);
        font-size: 1.05rem;
        line-height: 1;
      }
      .asset-box span {
        color: var(--win-text);
        font-size: .74rem;
      }
      .stButton > button, .stDownloadButton > button {
        border: 2px solid;
        border-color: var(--win-light) var(--win-darker) var(--win-darker) var(--win-light);
        border-radius: 0;
        background: var(--win-face);
        color: var(--win-text);
        font-weight: 700;
        letter-spacing: 0;
        text-transform: none;
        box-shadow: 1px 1px 0 #000;
      }
      [data-testid="stFileUploader"], [data-testid="stImage"], .stAlert {
        border-radius: 0;
      }
      .stAlert {
        background: var(--win-face);
        border: 2px solid;
        border-color: var(--win-darker) var(--win-light) var(--win-light) var(--win-darker);
        color: var(--win-text);
      }
      .stAlert * { color: var(--win-text) !important; }
      div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stImage"]) {
        border: 2px solid;
        border-color: var(--win-darker) var(--win-light) var(--win-light) var(--win-darker);
        border-radius: 0;
        padding: 8px;
        background: var(--win-face);
      }
      [data-testid="stFileUploader"] section {
        background: var(--win-face);
        border: 2px solid;
        border-color: var(--win-darker) var(--win-light) var(--win-light) var(--win-darker);
      }
      [data-baseweb="select"] > div, input {
        border-radius: 0 !important;
        background: var(--win-light) !important;
        border: 2px solid !important;
        border-color: var(--win-darker) var(--win-light) var(--win-light) var(--win-darker) !important;
        color: var(--win-text) !important;
      }
      [data-baseweb="select"] input,
      [data-baseweb="select"] [role="combobox"] {
        caret-color: transparent !important;
      }
      [data-baseweb="select"] input {
        width: 0 !important;
        min-width: 0 !important;
        max-width: 0 !important;
        padding: 0 !important;
        margin: 0 !important;
        opacity: 0 !important;
        color: transparent !important;
        text-shadow: none !important;
        pointer-events: none !important;
      }
      [data-baseweb="select"] input::selection {
        background: transparent !important;
        color: transparent !important;
      }
      [data-testid="stSidebar"] [data-testid="stFileUploader"] {
        border-bottom: 0;
      }

      :root {
        --win-bg: #6fa7d8;
        --win-face: rgba(235, 242, 249, 0.92);
        --win-dark: #7b94ae;
        --win-darker: #35536f;
        --win-light: #ffffff;
        --win-blue: #1f68b4;
        --win-blue-2: #4da1ed;
        --win-text: #101820;
      }
      html, body, [data-testid="stAppViewContainer"] {
        background:
          radial-gradient(circle at 18% 8%, rgba(255,255,255,.38), transparent 26%),
          linear-gradient(135deg, #94c7ef 0%, #4e8fc7 44%, #1f5a91 100%) !important;
        font-family: "Segoe UI", Tahoma, Arial, sans-serif !important;
      }
      .block-container { padding-top: 1.2rem; max-width: 1220px; }
      [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(245,249,253,.96), rgba(210,225,238,.96)) !important;
        border-right: 1px solid rgba(28, 76, 118, .65) !important;
        box-shadow: inset -1px 0 0 rgba(255,255,255,.75), 8px 0 24px rgba(9, 41, 70, .24) !important;
      }
      .tool-strip, .mach-title, .asset-box {
        border: 1px solid rgba(35, 78, 118, .72) !important;
        border-radius: 7px !important;
        background: linear-gradient(180deg, rgba(255,255,255,.82), rgba(211,226,240,.74)) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.95), 0 14px 30px rgba(13, 48, 78, .22) !important;
      }
      .tool-strip { padding: 8px 10px !important; }
      .tool-strip b {
        color: #fff !important;
        border: 1px solid #15558f !important;
        border-radius: 4px !important;
        background: linear-gradient(180deg, #65b8ff, #1d70bd 48%, #135391) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.65) !important;
      }
      .mach-title .label {
        background: linear-gradient(180deg, #3d92dd, #155e9f) !important;
        border-radius: 6px 6px 0 0 !important;
        font-weight: 600;
      }
      .mach-title .name {
        color: #062541 !important;
        font-size: 1.7rem !important;
        text-shadow: 0 1px 0 #fff !important;
      }
      .asset-row { gap: 10px; }
      .asset-box { padding: 12px !important; }
      .stButton > button, .stDownloadButton > button {
        border: 1px solid #1b5d98 !important;
        border-radius: 5px !important;
        color: #fff !important;
        background: linear-gradient(180deg, #76c7ff 0%, #2e83cf 48%, #1660a4 100%) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.72), 0 1px 2px rgba(0,0,0,.25) !important;
      }
      .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #0f4f86 !important;
        filter: brightness(1.05);
      }
      [data-testid="stFileUploader"] section, .stAlert,
      div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stImage"]) {
        border: 1px solid rgba(65, 93, 122, .82) !important;
        border-radius: 6px !important;
        background: rgba(247, 250, 253, .82) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.95) !important;
      }
      [data-baseweb="select"] > div, input {
        border: 1px solid #7a96ae !important;
        border-radius: 3px !important;
        background: linear-gradient(180deg, #ffffff, #edf4fa) !important;
        box-shadow: inset 0 1px 2px rgba(0,0,0,.10) !important;
      }
      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] p,
      [data-testid="stSidebar"] span {
        text-shadow: 0 1px 0 rgba(255,255,255,.6);
      }

      :root {
        --aero-sky: #69c7ff;
        --aero-sea: #0a86d8;
        --aero-deep: #07548c;
        --aero-lime: #86e253;
        --aero-leaf: #1e9e52;
        --aero-glass: rgba(238, 251, 255, .58);
        --aero-glass-strong: rgba(255, 255, 255, .74);
        --aero-line: rgba(255, 255, 255, .72);
        --aero-shadow: rgba(4, 54, 94, .32);
        --win-text: #062139;
      }
      html, body, [data-testid="stAppViewContainer"] {
        background:
          linear-gradient(115deg, rgba(255,255,255,.42) 0 9%, transparent 9% 100%),
          linear-gradient(155deg, transparent 0 54%, rgba(139,231,85,.72) 54% 62%, rgba(36,158,86,.84) 62% 100%),
          linear-gradient(180deg, #bdf2ff 0%, #5ec7ff 32%, #1689d2 66%, #0866a9 100%) !important;
        color: var(--win-text) !important;
      }
      [data-testid="stAppViewContainer"]::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background:
          repeating-linear-gradient(100deg, rgba(255,255,255,.16) 0 2px, transparent 2px 24px),
          linear-gradient(90deg, rgba(255,255,255,.24), transparent 24%, rgba(255,255,255,.18) 62%, transparent);
        mix-blend-mode: screen;
        opacity: .58;
      }
      [data-testid="stHeader"] {
        background: linear-gradient(180deg, rgba(255,255,255,.38), rgba(255,255,255,0)) !important;
      }
      .block-container {
        max-width: 1240px !important;
        padding-top: 1.1rem !important;
      }
      [data-testid="stSidebar"] {
        background:
          linear-gradient(180deg, rgba(255,255,255,.74), rgba(194,239,255,.54) 48%, rgba(137,213,245,.48)),
          linear-gradient(145deg, rgba(255,255,255,.72), rgba(97,179,223,.30)) !important;
        border-right: 1px solid rgba(255,255,255,.78) !important;
        box-shadow:
          inset -1px 0 0 rgba(14, 94, 151, .32),
          inset 1px 0 0 rgba(255,255,255,.88),
          14px 0 34px rgba(5, 67, 113, .28) !important;
        backdrop-filter: blur(18px) saturate(1.35);
        -webkit-backdrop-filter: blur(18px) saturate(1.35);
      }
      [data-testid="stSidebar"]::before {
        content: "";
        display: block;
        height: 7px;
        margin: 0 -1rem 12px;
        background: linear-gradient(90deg, #42b7ff, #c7fbff 40%, #80e650 72%, #1f9d55);
        box-shadow: 0 1px 0 rgba(255,255,255,.86), 0 6px 18px rgba(18,130,188,.28);
      }
      .tool-strip,
      .mach-title,
      .asset-box,
      [data-testid="stFileUploader"] section,
      .stAlert,
      div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stImage"]) {
        border: 1px solid var(--aero-line) !important;
        border-radius: 14px !important;
        background:
          linear-gradient(180deg, rgba(255,255,255,.82), rgba(255,255,255,.44) 46%, rgba(166,231,255,.34)),
          rgba(235, 250, 255, .48) !important;
        box-shadow:
          inset 0 1px 0 rgba(255,255,255,.96),
          inset 0 -1px 0 rgba(28, 124, 178, .20),
          0 18px 40px var(--aero-shadow) !important;
        backdrop-filter: blur(14px) saturate(1.45);
        -webkit-backdrop-filter: blur(14px) saturate(1.45);
      }
      .tool-strip {
        padding: 9px 12px !important;
        gap: 10px !important;
      }
      .tool-strip span:first-child {
        color: #04345b !important;
        font-weight: 800 !important;
        letter-spacing: .01em;
      }
      .tool-strip span:not(:first-child) {
        display: inline-flex !important;
        align-items: center;
        min-height: 24px;
        padding: 3px 10px;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,.70);
        background: linear-gradient(180deg, rgba(255,255,255,.76), rgba(159,229,255,.38));
        color: #075482 !important;
        font-size: .68rem;
        font-weight: 700;
      }
      .tool-strip b {
        border: 1px solid rgba(255,255,255,.82) !important;
        border-radius: 999px !important;
        color: #003653 !important;
        background:
          linear-gradient(180deg, rgba(255,255,255,.90), rgba(132,230,83,.78) 48%, rgba(30,158,82,.88)) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.95), 0 4px 12px rgba(31,135,69,.28) !important;
      }
      .mach-title {
        overflow: hidden;
      }
      .mach-title .label {
        color: #effcff !important;
        background: linear-gradient(90deg, #035f9e, #22a8ee 54%, #53d96d) !important;
        border-radius: 13px 13px 0 0 !important;
        text-shadow: 0 1px 1px rgba(0,44,79,.48);
      }
      .mach-title .name {
        color: #022a49 !important;
        font-size: 2rem !important;
        letter-spacing: 0 !important;
        text-shadow: 0 1px 0 #fff, 0 8px 22px rgba(18,120,185,.22) !important;
        background: linear-gradient(180deg, #063b69, #0f97dc 54%, #1f9e52);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent !important;
      }
      .asset-row {
        grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
      }
      .asset-box {
        position: relative;
        overflow: hidden;
        min-height: 74px;
      }
      .asset-box::after {
        content: "";
        position: absolute;
        left: 10px;
        right: 10px;
        top: 8px;
        height: 18px;
        border-radius: 999px;
        background: linear-gradient(180deg, rgba(255,255,255,.58), transparent);
        pointer-events: none;
      }
      .asset-box b {
        color: #004f80 !important;
        font-size: 1.35rem !important;
        text-shadow: 0 1px 0 #fff;
      }
      .asset-box span {
        color: #165071 !important;
        font-weight: 700;
      }
      .stButton > button,
      .stDownloadButton > button {
        min-height: 42px;
        border: 1px solid rgba(255,255,255,.86) !important;
        border-radius: 999px !important;
        color: #052b1d !important;
        background:
          linear-gradient(180deg, rgba(255,255,255,.92), rgba(153,238,96,.82) 44%, rgba(31,158,82,.92) 100%) !important;
        box-shadow:
          inset 0 1px 0 rgba(255,255,255,.98),
          inset 0 -1px 0 rgba(0,75,35,.22),
          0 7px 18px rgba(16,105,58,.28) !important;
        text-shadow: 0 1px 0 rgba(255,255,255,.55);
      }
      .stButton > button:active,
      .stDownloadButton > button:active {
        transform: translateY(1px);
      }
      [data-baseweb="select"] > div,
      input,
      textarea {
        border: 1px solid rgba(51, 125, 171, .52) !important;
        border-radius: 10px !important;
        background:
          linear-gradient(180deg, rgba(255,255,255,.96), rgba(232,250,255,.88)) !important;
        box-shadow:
          inset 0 1px 3px rgba(4,48,83,.16),
          0 1px 0 rgba(255,255,255,.72) !important;
      }
      [data-testid="stSlider"] [role="slider"] {
        border: 2px solid rgba(255,255,255,.9) !important;
        background: linear-gradient(180deg, #ffffff, #7edfff 48%, #0a8bd2) !important;
        box-shadow: 0 3px 10px rgba(4,67,109,.32) !important;
      }
      [data-testid="stSlider"] [data-baseweb="slider"] > div > div:first-child {
        background: linear-gradient(90deg, #0d92d8, #59d95a) !important;
      }
      [data-testid="stSlider"] [data-baseweb="slider"] > div > div:nth-child(2) {
        background: rgba(255,255,255,.62) !important;
      }
      [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span {
        border-color: rgba(255,255,255,.92) !important;
        background:
          linear-gradient(180deg, rgba(255,255,255,.95), rgba(116,225,89,.86) 52%, rgba(27,150,80,.95)) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.95), 0 2px 7px rgba(13,115,69,.24) !important;
      }
      [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:not(:checked)) > span {
        background: linear-gradient(180deg, rgba(255,255,255,.96), rgba(224,247,255,.86)) !important;
      }
      [data-testid="stCheckbox"] input[type="checkbox"] {
        width: 0 !important;
        height: 0 !important;
        min-width: 0 !important;
        padding: 0 !important;
        margin: 0 !important;
        opacity: 0 !important;
        border: 0 !important;
        background: transparent !important;
        box-shadow: none !important;
      }
      [data-testid="stCheckbox"] label {
        min-height: 28px;
        padding: 2px 0;
      }
      [data-testid="stCheckbox"] span {
        font-weight: 650;
      }
      h1, h2, h3, [data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2 {
        color: #062139 !important;
        text-shadow: 0 1px 0 rgba(255,255,255,.65);
      }
      [data-testid="stImage"] img {
        border-radius: 12px !important;
      }
      @media (max-width: 900px) {
        .asset-row {
          grid-template-columns: 1fr !important;
        }
        .tool-strip {
          flex-wrap: wrap;
        }
      }
      @media (prefers-reduced-transparency: reduce) {
        [data-testid="stSidebar"],
        .tool-strip,
        .mach-title,
        .asset-box,
        [data-testid="stFileUploader"] section,
        .stAlert {
          backdrop-filter: none;
          -webkit-backdrop-filter: none;
          background: #e8f8ff !important;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

config = load_config(CONFIG_PATH)
assets_root = ROOT_DIR / "assets"
pics_count = count_assets(assets_root / "pics")
stickers_count = count_assets(assets_root / "stickers")
dataset_count = count_assets(assets_root / "datasets" / "example_style" / "after")

with st.sidebar:
    language = st.selectbox(
        "Язык / Language",
        options=["ru", "en"],
        format_func=lambda value: "Русский" if value == "ru" else "English",
        index=0 if st.session_state.get("lang", "ru") == "ru" else 1,
        key="language_picker",
    )
    st.session_state["lang"] = language

st.markdown(
    f"""
    <div class="tool-strip">
      <span>{tr("toolbox")}</span>
      <span>ARCHIVE</span>
      <span>LAB</span>
      <span>STX</span>
      <span>FEED</span>
      <b>{tr("process")}</b>
    </div>
    <div class="mach-title">
      <div class="label">{tr("title_label")}</div>
      <div class="name">Photomaker</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    f"""
    <div class="asset-row">
      <div class="asset-box"><b>{pics_count}</b><span>{tr("pics")}</span></div>
      <div class="asset-box"><b>{stickers_count}</b><span>{tr("stickers_count")}</span></div>
      <div class="asset-box"><b>{dataset_count}</b><span>{tr("dataset")}</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    uploaded = st.file_uploader(tr("photo"), type=["jpg", "jpeg", "png", "webp"])
    split_screen = st.checkbox(tr("split"), value=True)
    smooth_transition = False
    transition_effect = "pixelate"
    transition_shape = "dynamic"
    transition_intensity = 1.0
    if split_screen:
        smooth_transition = st.checkbox(tr("smooth_transition"), value=True)
        if smooth_transition:
            transition_effect = st.selectbox(
                tr("transition_effect"),
                options=["pixelate", "blur", "pixelsort"],
                format_func=lambda value: {
                    "pixelate": tr("pixelate"),
                    "blur": tr("blur"),
                    "pixelsort": tr("pixelsort"),
                }[value],
            )
            transition_shape = st.selectbox(
                tr("transition_shape"),
                options=["dynamic", "static"],
                format_func=lambda value: tr("dynamic") if value == "dynamic" else tr("static"),
            )
            transition_intensity = st.slider(tr("transition_intensity"), 0, 100, 100, 5) / 100
    edge_processing = st.checkbox(tr("edge_processing"), value=False)
    edge_effect = "pixelate"
    edge_shape = "dynamic"
    edge_intensity = 1.0
    if edge_processing:
        edge_effect = st.selectbox(
            tr("edge_effect"),
            options=["pixelate", "blur", "pixelsort"],
            format_func=lambda value: {
                "pixelate": tr("pixelate"),
                "blur": tr("blur"),
                "pixelsort": tr("pixelsort"),
            }[value],
        )
        edge_shape = st.selectbox(
            tr("edge_shape"),
            options=["dynamic", "static"],
            format_func=lambda value: tr("dynamic_f") if value == "dynamic" else tr("static_f"),
        )
        edge_intensity = st.slider(tr("edge_intensity"), 0, 100, 100, 5) / 100
    color_loss = st.checkbox(tr("color_loss"), value=False)
    add_stickers = st.checkbox(tr("stickers"), value=True)
    sticker_outline = st.checkbox(tr("outline"), value=True, disabled=not add_stickers)
    add_effects = st.checkbox(tr("effects"), value=True)
    add_particles = st.checkbox(tr("particles"), value=False)
    randomize = st.checkbox(tr("randomize"), value=True)
    seed = None
    if not randomize:
        seed = st.number_input(tr("seed"), value=42, step=1)
    run = st.button(tr("create"), type="primary", use_container_width=True)

left, right = st.columns(2, gap="large")

if uploaded is None:
    with left:
        st.info(tr("upload_hint"))
else:
    source = Image.open(uploaded).convert("RGB")
    with left:
        st.subheader(tr("source"))
        st.image(source, use_container_width=True)

    if run:
        options = ProcessOptions(
            split_screen=split_screen,
            smooth_transition=smooth_transition,
            transition_effect=transition_effect,
            transition_shape=transition_shape,
            transition_intensity=transition_intensity,
            edge_processing=edge_processing,
            edge_effect=edge_effect,
            edge_shape=edge_shape,
            edge_intensity=edge_intensity,
            color_loss=color_loss,
            stickers=add_stickers,
            sticker_outline=sticker_outline,
            effects=add_effects,
            particles=add_particles,
            seed=None if randomize else int(seed or 0),
        )
        if randomize:
            options = ProcessOptions(
                split_screen=options.split_screen,
                smooth_transition=options.smooth_transition,
                transition_effect=options.transition_effect,
                transition_shape=options.transition_shape,
                transition_intensity=options.transition_intensity,
                edge_processing=options.edge_processing,
                edge_effect=options.edge_effect,
                edge_shape=options.edge_shape,
                edge_intensity=options.edge_intensity,
                color_loss=options.color_loss,
                stickers=options.stickers,
                sticker_outline=options.sticker_outline,
                effects=options.effects,
                particles=options.particles,
                seed=int(time() * 1000),
            )

        result = get_pipeline().process_image(source, options)
        png = image_to_png_bytes(result)
        st.session_state["result_png"] = png
        st.session_state["result_image"] = result

    with right:
        st.subheader(tr("result"))
        result_image = st.session_state.get("result_image")
        if result_image is None:
            st.info(tr("result_hint"))
        else:
            st.image(result_image, use_container_width=True)
            st.download_button(
                tr("download"),
                data=st.session_state["result_png"],
                file_name="photomaker_result.png",
                mime="image/png",
                use_container_width=True,
            )
