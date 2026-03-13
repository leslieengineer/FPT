# -*- coding: utf-8 -*-
"""
Generate MPU Sharing PowerPoint - 30 phút presentation
"""
import sys
import os

# Add local libs path for python-pptx
_libs_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libs")
if os.path.isdir(_libs_path):
    sys.path.insert(0, _libs_path)

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.enum.shapes import MSO_SHAPE
    print("pptx imported OK")
except ImportError as e:
    print(f"ERROR: {e}")
    sys.exit(1)

import os

# ========== COLORS ==========
C_DARK_BG    = RGBColor(0x1E, 0x1E, 0x2E)
C_SLIDE_BG   = RGBColor(0x23, 0x24, 0x3B)
C_WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
C_LIGHT_GRAY = RGBColor(0xCC, 0xCC, 0xDD)
C_ACCENT1    = RGBColor(0x89, 0xB4, 0xFA)  # Blue
C_ACCENT2    = RGBColor(0xA6, 0xE3, 0xA1)  # Green
C_ACCENT3    = RGBColor(0xFA, 0xB3, 0x87)  # Peach/Orange
C_ACCENT4    = RGBColor(0xF3, 0x8B, 0xA8)  # Red/Pink
C_ACCENT5    = RGBColor(0xF9, 0xE2, 0xAF)  # Yellow
C_CODE_BG    = RGBColor(0x30, 0x30, 0x46)
C_GRAY       = RGBColor(0x6C, 0x70, 0x86)
C_PRIV_GREEN = RGBColor(0x40, 0xA0, 0x2B)
C_UNPRIV_ORANGE = RGBColor(0xE6, 0x9F, 0x00)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# ========== HELPER FUNCTIONS ==========

def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_textbox(slide, left, top, width, height, text, 
                font_size=18, color=C_WHITE, bold=False, alignment=PP_ALIGN.LEFT,
                font_name='Segoe UI'):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_para(text_frame, text, font_size=16, color=C_LIGHT_GRAY, bold=False, 
             alignment=PP_ALIGN.LEFT, font_name='Segoe UI', space_before=Pt(4)):
    p = text_frame.add_paragraph()
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    p.space_before = space_before
    return p

def add_code_box(slide, left, top, width, height, code_text, font_size=11):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, 
                                    Inches(left), Inches(top), 
                                    Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = C_CODE_BG
    shape.line.fill.background()
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.2)
    tf.margin_top = Inches(0.15)
    for i, line in enumerate(code_text.split('\n')):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = line
        p.font.size = Pt(font_size)
        p.font.color.rgb = C_ACCENT5
        p.font.name = 'Consolas'
        p.space_before = Pt(0)
        p.space_after = Pt(0)
    return shape

def add_rounded_rect(slide, left, top, width, height, fill_color, text="", 
                     font_size=14, font_color=C_WHITE, bold=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                    Inches(left), Inches(top),
                                    Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.15)
    tf.margin_top = Inches(0.1)
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = font_color
    p.font.bold = bold
    p.font.name = 'Segoe UI'
    p.alignment = PP_ALIGN.CENTER
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    shape.text_frame.auto_size = None
    return shape

def add_arrow(slide, x1, y1, x2, y2, color=C_ACCENT1, width=Pt(2)):
    connector = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))  # 1 = straight
    connector.line.color.rgb = color
    connector.line.width = width
    return connector

def slide_header(slide, title, subtitle="", section_num=""):
    # Section number badge
    if section_num:
        badge = add_rounded_rect(slide, 0.4, 0.25, 0.6, 0.5, C_ACCENT1,
                                  section_num, font_size=16, bold=True, font_color=C_DARK_BG)
    # Title
    left = 1.2 if section_num else 0.5
    add_textbox(slide, left, 0.2, 10, 0.6, title, 
                font_size=32, color=C_WHITE, bold=True)
    if subtitle:
        add_textbox(slide, left, 0.75, 10, 0.4, subtitle,
                    font_size=16, color=C_GRAY)

def add_table(slide, left, top, width, height, rows, cols, data, 
              header_color=C_ACCENT1, body_colors=None):
    """data = list of lists, first row = header"""
    table_shape = slide.shapes.add_table(rows, cols, 
                                          Inches(left), Inches(top),
                                          Inches(width), Inches(height))
    table = table_shape.table
    
    for col_idx in range(cols):
        for row_idx in range(rows):
            cell = table.cell(row_idx, col_idx)
            cell.text = str(data[row_idx][col_idx]) if row_idx < len(data) and col_idx < len(data[row_idx]) else ""
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.size = Pt(12)
                paragraph.font.name = 'Segoe UI'
                paragraph.alignment = PP_ALIGN.CENTER
                if row_idx == 0:
                    paragraph.font.bold = True
                    paragraph.font.color.rgb = C_DARK_BG
                else:
                    paragraph.font.color.rgb = C_WHITE
            
            # Cell fill
            cell_fill = cell.fill
            cell_fill.solid()
            if row_idx == 0:
                cell_fill.fore_color.rgb = header_color
            else:
                cell_fill.fore_color.rgb = RGBColor(0x31, 0x32, 0x4E) if row_idx % 2 == 1 else RGBColor(0x2A, 0x2B, 0x42)
    
    return table_shape


# ================================================================
#                        SLIDE CREATION
# ================================================================

# -------- SLIDE 1: Title --------
slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
set_slide_bg(slide, C_DARK_BG)

add_textbox(slide, 0.5, 1.5, 12.3, 1.2,
            "Memory Protection Unit (MPU)",
            font_size=48, color=C_WHITE, bold=True, alignment=PP_ALIGN.CENTER)
add_textbox(slide, 0.5, 2.8, 12.3, 0.8,
            "Bảo vệ bộ nhớ bằng phần cứng trên ARM Cortex-M",
            font_size=24, color=C_ACCENT1, alignment=PP_ALIGN.CENTER)

# Divider line
div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                              Inches(4), Inches(3.8), Inches(5.3), Inches(0.03))
div.fill.solid()
div.fill.fore_color.rgb = C_ACCENT1
div.line.fill.background()

add_textbox(slide, 0.5, 4.1, 12.3, 0.5,
            "Chia sẻ kiến thức | ~30 phút | Live Demo trên STM32F407",
            font_size=18, color=C_GRAY, alignment=PP_ALIGN.CENTER)

# Info boxes at bottom
add_rounded_rect(slide, 2.5, 5.2, 2.5, 0.8, RGBColor(0x31, 0x32, 0x4E),
                  "Board: STM32F407\nDiscovery", font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 5.4, 5.2, 2.5, 0.8, RGBColor(0x31, 0x32, 0x4E),
                  "Core: Cortex-M4\nPMSAv7", font_size=13, font_color=C_ACCENT3)
add_rounded_rect(slide, 8.3, 5.2, 2.5, 0.8, RGBColor(0x31, 0x32, 0x4E),
                  "RTOS: FreeRTOS\nStandard Port", font_size=13, font_color=C_ACCENT1)

print("Slide 1: Title - Done")

# -------- SLIDE 2: Agenda --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Agenda", "Nội dung chia sẻ hôm nay")

agenda_items = [
    ("1", "Tại sao cần MPU?", "Vấn đề thực tế, MPU là gì", C_ACCENT1, "3'"),
    ("2", "ARM Privilege Model", "Mode × Privilege, CONTROL register", C_ACCENT1, "3'"),
    ("3", "MPU Fundamentals", "Region, AP, PMSAv7 vs v8, PRIVDEFENA", C_ACCENT2, "5'"),
    ("4", "SVC & Context Switch", "Exception, SVC gate, PendSV + CONTROL", C_ACCENT2, "4'"),
    ("5", "Fault Handling", "MemManage, CFSR/MMFAR, Debug technique", C_ACCENT3, "3'"),
    ("6", "Áp dụng dự án", "JumpTable, Solution C, Migration", C_ACCENT3, "5'"),
    ("7", "Live Demo", "MPU region, Privilege, SVC gate, FreeRTOS", C_ACCENT4, "7'"),
]

for i, (num, title, desc, color, time) in enumerate(agenda_items):
    y = 1.4 + i * 0.75
    add_rounded_rect(slide, 0.5, y, 0.55, 0.55, color, num, font_size=16, bold=True, font_color=C_DARK_BG)
    add_textbox(slide, 1.2, y, 6, 0.35, title, font_size=20, color=C_WHITE, bold=True)
    add_textbox(slide, 1.2, y + 0.32, 6, 0.25, desc, font_size=13, color=C_GRAY)
    add_textbox(slide, 11.5, y + 0.05, 1.2, 0.4, time, font_size=18, color=color, bold=True, alignment=PP_ALIGN.RIGHT)

print("Slide 2: Agenda - Done")

# -------- SLIDE 3: Why MPU? Problem --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Tại sao cần MPU?", "Vấn đề thực tế trong dự án", "1")

# Problem diagram
add_rounded_rect(slide, 0.6, 1.5, 3.5, 1.5, RGBColor(0x31, 0x52, 0x4E),
                  "MTR (Metrology)\n\nĐo lường điện\nCÓ chứng chỉ MID/DLMS", 
                  font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 4.8, 1.5, 3.5, 1.5, RGBColor(0x52, 0x31, 0x4E),
                  "QUAL (Qualimetry)\n\nPhát hiện sự kiện\nKHÔNG cần chứng chỉ", 
                  font_size=13, font_color=C_ACCENT3)

# Arrow QUAL -> MTR
add_textbox(slide, 4.2, 1.8, 0.7, 0.5, "API\n(JT)", font_size=11, color=C_GRAY, alignment=PP_ALIGN.CENTER)

# Risk box
add_rounded_rect(slide, 0.6, 3.5, 7.7, 1.3, RGBColor(0x55, 0x22, 0x22),
                  "⚠ Rủi ro: QUAL có bug → wild pointer → GHI VÀO MTR RAM\n"
                  "→ Kết quả đo sai → MẤT CHỨNG CHỈ!",
                  font_size=15, font_color=C_ACCENT4)

# Right side: MPU solution
add_rounded_rect(slide, 8.8, 1.5, 4, 3.3, RGBColor(0x22, 0x33, 0x55),
                  "", font_size=12)
tb = add_textbox(slide, 9, 1.6, 3.6, 0.4, "✅  MPU = Memory Protection Unit", 
                font_size=18, color=C_ACCENT2, bold=True)

bullets = [
    "Phần cứng kiểm tra MỌI memory access",
    "Zero-cost khi access hợp lệ (0 cycle)",
    "Fault NGAY LẬP TỨC khi vi phạm",
    "Cấu hình bằng SW, enforce bằng HW",
]
y = 2.2
for b in bullets:
    add_textbox(slide, 9.2, y, 3.4, 0.35, f"•  {b}", font_size=13, color=C_LIGHT_GRAY)
    y += 0.42

# Bottom comparison
add_rounded_rect(slide, 0.6, 5.2, 5.8, 1.5, RGBColor(0x44, 0x22, 0x22),
                  "❌  Không có MPU\n\nWild pointer → ghi MTR RAM → dữ liệu hỏng\n→ Mất chứng chỉ, không phát hiện được",
                  font_size=13, font_color=C_ACCENT4)
add_rounded_rect(slide, 7, 5.2, 5.8, 1.5, RGBColor(0x22, 0x44, 0x22),
                  "✅  Có MPU\n\nWild pointer → MPU BLOCK → MemManage Fault\n→ MTR data an toàn, log & report ngay",
                  font_size=13, font_color=C_ACCENT2)

print("Slide 3: Why MPU - Done")

# -------- SLIDE 4: ARM Privilege Model --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "ARM Privilege Model", "2 chiều phân quyền: Mode × Privilege", "2")

# Matrix diagram
# Headers
add_textbox(slide, 3.5, 1.5, 3.5, 0.4, "PRIVILEGED (Sếp)", 
            font_size=16, color=C_ACCENT2, bold=True, alignment=PP_ALIGN.CENTER)
add_textbox(slide, 7.5, 1.5, 3.5, 0.4, "UNPRIVILEGED (NV)", 
            font_size=16, color=C_ACCENT3, bold=True, alignment=PP_ALIGN.CENTER)

# Row headers
add_textbox(slide, 0.5, 2.1, 2.8, 0.4, "THREAD MODE", 
            font_size=16, color=C_ACCENT1, bold=True)
add_textbox(slide, 0.5, 2.5, 2.8, 0.3, "(Ứng dụng, Tasks)", font_size=12, color=C_GRAY)
add_textbox(slide, 0.5, 3.5, 2.8, 0.4, "HANDLER MODE", 
            font_size=16, color=C_ACCENT1, bold=True)
add_textbox(slide, 0.5, 3.9, 2.8, 0.3, "(ISR, SVC, Fault)", font_size=12, color=C_GRAY)

# Matrix cells
add_rounded_rect(slide, 3.5, 2.0, 3.5, 1.2, RGBColor(0x22, 0x44, 0x22),
                  "✅ Mặc định reset\nMTR tasks chạy đây\nmain(), RTOS tasks", 
                  font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 7.5, 2.0, 3.5, 1.2, RGBColor(0x44, 0x33, 0x11),
                  "✅ QUAL tasks\nchạy ở đây\n(sau set CONTROL)", 
                  font_size=13, font_color=C_ACCENT3)
add_rounded_rect(slide, 3.5, 3.4, 3.5, 1.2, RGBColor(0x22, 0x22, 0x55),
                  "✅ ISR, SVC, Fault\nLUÔN ở đây!", 
                  font_size=14, font_color=C_ACCENT1, bold=True)
add_rounded_rect(slide, 7.5, 3.4, 3.5, 1.2, RGBColor(0x44, 0x22, 0x22),
                  "❌ KHÔNG TỒN TẠI\n\nHandler = Luôn Privileged", 
                  font_size=13, font_color=C_ACCENT4)

# Key rule
add_rounded_rect(slide, 0.5, 5.0, 11, 0.7, RGBColor(0x22, 0x22, 0x55),
                  "🔑  Quy tắc vàng: Handler mode = LUÔN LUÔN Privileged → ISR tự động bypass MPU restriction",
                  font_size=16, font_color=C_ACCENT1, bold=True)

# CONTROL register
add_textbox(slide, 0.5, 5.9, 5, 0.4, "CONTROL Register — \"Thẻ nhân viên\"", 
            font_size=18, color=C_WHITE, bold=True)

ctrl_data = [
    ["Bit", "Tên", "0", "1"],
    ["0", "nPRIV", "Privileged (Sếp)", "Unprivileged (NV)"],
    ["1", "SPSEL", "MSP (Main Stack)", "PSP (Process Stack)"],
]
add_table(slide, 0.5, 6.3, 6, 0.9, 3, 4, ctrl_data)

# Common values
add_textbox(slide, 7, 5.9, 5.5, 0.4, "Giá trị phổ biến:", font_size=16, color=C_WHITE, bold=True)
add_code_box(slide, 7, 6.3, 5.5, 1.0,
             "0x00 → Privileged + MSP  (reset/main)\n"
             "0x02 → Privileged + PSP  (MTR task)\n"
             "0x03 → Unprivileged + PSP (QUAL task!)", font_size=13)

print("Slide 4: ARM Privilege - Done")

# -------- SLIDE 5: MPU Architecture --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "MPU Fundamentals", "Vị trí MPU & Region concept", "3")

# MPU position diagram
add_rounded_rect(slide, 1, 1.5, 2.5, 1.5, RGBColor(0x31, 0x42, 0x6E),
                  "CPU Core\n\nInstruction Fetch\nData Read/Write", font_size=13, font_color=C_ACCENT1)

add_rounded_rect(slide, 4.5, 1.5, 2.5, 1.5, RGBColor(0x22, 0x44, 0x66),
                  "🛡️  MPU\n\nRegion Table\nAP Check", font_size=14, font_color=C_ACCENT2, bold=True)

add_rounded_rect(slide, 8, 1.3, 2.2, 0.7, RGBColor(0x31, 0x42, 0x4E),
                  "Flash", font_size=13, font_color=C_ACCENT1)
add_rounded_rect(slide, 8, 2.1, 2.2, 0.7, RGBColor(0x31, 0x42, 0x4E),
                  "SRAM", font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 8, 2.9, 2.2, 0.7, RGBColor(0x31, 0x42, 0x4E),
                  "Peripheral", font_size=13, font_color=C_ACCENT3)

# Arrows (text-based)
add_textbox(slide, 3.5, 1.9, 1, 0.3, "→", font_size=28, color=C_ACCENT2, bold=True, alignment=PP_ALIGN.CENTER)
add_textbox(slide, 7, 1.9, 1, 0.3, "✅ →", font_size=20, color=C_ACCENT2, bold=True, alignment=PP_ALIGN.CENTER)
add_textbox(slide, 7, 2.5, 1, 0.3, "❌ ⚡", font_size=18, color=C_ACCENT4, alignment=PP_ALIGN.CENTER)

add_rounded_rect(slide, 10.5, 2.1, 2.3, 0.7, RGBColor(0x55, 0x22, 0x22),
                  "MemManage\nFault!", font_size=13, font_color=C_ACCENT4, bold=True)

# Key attributes
attrs = [
    ("Zero-cost", "Access hợp lệ → 0 cycle overhead", C_ACCENT2),
    ("Instant fault", "Vi phạm → MemManage Fault ngay", C_ACCENT4),
    ("CPU only", "DMA bypass MPU hoàn toàn!", C_ACCENT3),
]
for i, (title, desc, color) in enumerate(attrs):
    x = 0.6 + i * 4.2
    add_rounded_rect(slide, x, 3.8, 3.8, 0.7, RGBColor(0x31, 0x32, 0x4E),
                      f"{title}\n{desc}", font_size=12, font_color=color)

# PMSAv7 vs PMSAv8 comparison
add_textbox(slide, 0.5, 4.8, 5, 0.4, "PMSAv7 (M4) vs PMSAv8 (M33)", 
            font_size=18, color=C_WHITE, bold=True)

cmp_data = [
    ["Feature", "PMSAv7 (Cortex-M4)", "PMSAv8 (Cortex-M33)"],
    ["Region Size", "Power-of-2 aligned ⚠", "Base + Limit (linh hoạt)"],
    ["Registers", "RBAR + RASR", "RBAR + RLAR"],
    ["Memory Attr", "TEX + S + C + B", "MAIR (8 slots)"],
    ["Max Regions", "8", "8 hoặc 16"],
    ["Nguyên lý AP", "Giống nhau ✅", "Giống nhau ✅"],
]
add_table(slide, 0.5, 5.2, 8, 1.8, 6, 3, cmp_data)

# Region overlap rule
add_rounded_rect(slide, 9, 4.8, 3.8, 2.2, RGBColor(0x31, 0x32, 0x4E),
                  "📋 Region Overlap\n\n"
                  "2+ regions cover cùng 1 địa chỉ\n"
                  "→ Region number CAO hơn\n"
                  "   sẽ THẮNG!\n\n"
                  "Region 1 > Region 0",
                  font_size=13, font_color=C_ACCENT5)

print("Slide 5: MPU Fundamentals - Done")

# -------- SLIDE 6: Access Permission + PRIVDEFENA --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Access Permission & PRIVDEFENA", "Ai được vào? Ở đâu?", "3")

# AP Table PMSAv7
add_textbox(slide, 0.5, 1.3, 5, 0.4, "AP Table — PMSAv7 (Demo M4)", 
            font_size=16, color=C_ACCENT1, bold=True)

ap_data = [
    ["AP[2:0]", "Privileged", "Unprivileged", "Dùng cho"],
    ["000", "No Access", "No Access", "Cấm tất cả"],
    ["001", "RW ✅", "No Access ❌", "Vùng bảo vệ (MTR)"],
    ["011", "RW ✅", "RW ✅", "Vùng chung (QUAL)"],
    ["101", "RO ✅", "No Access ❌", "—"],
    ["110", "RO ✅", "RO ✅", "Flash code"],
]
add_table(slide, 0.5, 1.7, 6.5, 2, 6, 4, ap_data)

# Visual: Who can access what
add_textbox(slide, 7.5, 1.3, 5, 0.4, "Trực quan: Ai truy cập được gì?", 
            font_size=16, color=C_ACCENT2, bold=True)

# MTR RAM box
add_rounded_rect(slide, 7.5, 1.8, 5, 1.7, RGBColor(0x31, 0x32, 0x4E), "", font_size=12)
add_textbox(slide, 7.7, 1.8, 2, 0.3, "MTR RAM", font_size=14, color=C_ACCENT4, bold=True)
add_textbox(slide, 7.7, 2.1, 4.5, 0.3, "AP: Priv RW / Unpriv NA", font_size=12, color=C_GRAY)
add_textbox(slide, 7.7, 2.5, 4.5, 0.3, "🟢  MTR Task (Priv)     → RW ✅", font_size=13, color=C_ACCENT2)
add_textbox(slide, 7.7, 2.8, 4.5, 0.3, "🟡  QUAL Task (Unpriv)  → ❌ BLOCKED", font_size=13, color=C_ACCENT4)
add_textbox(slide, 7.7, 3.1, 4.5, 0.3, "🔒  ISR (Handler=Priv)  → RW ✅", font_size=13, color=C_ACCENT1)

# PRIVDEFENA section
add_textbox(slide, 0.5, 4.0, 8, 0.4, "PRIVDEFENA — Background Map (bit 2 của MPU_CTRL)", 
            font_size=18, color=C_WHITE, bold=True)

add_textbox(slide, 0.5, 4.5, 12, 0.35, 
            "Khi address KHÔNG match bất kỳ region nào:",
            font_size=15, color=C_LIGHT_GRAY)

# Two cases
add_rounded_rect(slide, 0.5, 5.0, 5.8, 1.8, RGBColor(0x22, 0x44, 0x22),
                  "PRIVDEFENA = 1  (Khuyến nghị)\n\n"
                  "• Privileged → dùng default map ✅\n"
                  "• Unprivileged → FAULT ❌\n\n"
                  "→ Chỉ cần 2 regions! ISR/Periph tự OK",
                  font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 6.8, 5.0, 5.8, 1.8, RGBColor(0x55, 0x22, 0x22),
                  "PRIVDEFENA = 0\n\n"
                  "• Privileged → FAULT ❌\n"
                  "• Unprivileged → FAULT ❌\n\n"
                  "→ MỌI vùng nhớ phải có region → dùng hết!",
                  font_size=13, font_color=C_ACCENT4)

print("Slide 6: AP & PRIVDEFENA - Done")

# -------- SLIDE 7: Exception & SVC --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Exception Model & SVC Mechanism", "Controlled entry: Unprivileged → Privileged", "4")

# Exception types (key ones)
add_textbox(slide, 0.5, 1.3, 5, 0.4, "Key Exceptions cho MPU", font_size=16, color=C_ACCENT1, bold=True)

exc_items = [
    ("#4  MemManage", "MPU violation!", C_ACCENT3),
    ("#11 SVCall", "SVC gate cho JumpTable", C_ACCENT1),
    ("#14 PendSV", "Context switch!", C_ACCENT2),
]
for i, (name, desc, color) in enumerate(exc_items):
    y = 1.75 + i * 0.6
    add_rounded_rect(slide, 0.6, y, 2.3, 0.5, RGBColor(0x31, 0x32, 0x4E),
                      name, font_size=12, font_color=color, bold=True)
    add_textbox(slide, 3.1, y + 0.08, 3, 0.35, desc, font_size=13, color=C_LIGHT_GRAY)

# Stack Frame
add_textbox(slide, 0.5, 3.5, 5, 0.4, "Stack Frame (Auto push/pop)", font_size=16, color=C_ACCENT2, bold=True)
add_code_box(slide, 0.5, 3.9, 5.2, 2.0,
             "┌─────────────────┐  ← SP trước\n"
             "│ xPSR            │  +28\n"
             "│ Return PC  ⭐   │  +24  ← fault PC!\n"
             "│ LR (R14)        │  +20\n"
             "│ R12             │  +16\n"
             "│ R3, R2, R1, R0  │  +0~+12\n"
             "└─────────────────┘  ← SP sau\n"
             "CPU tự push/pop! 0 code cần viết.",
             font_size=11)

# SVC flow - right side
add_textbox(slide, 6.3, 1.3, 6, 0.4, "SVC Gate — \"Xin phép vào phòng VIP\"", 
            font_size=18, color=C_ACCENT5, bold=True)

svc_steps = [
    ("🟡", "QUAL (Unprivileged)", "Cần gọi JumpTable", C_UNPRIV_ORANGE),
    ("↓", "SVC #1", "Trap → Handler mode", C_GRAY),
    ("🔒", "SVC_Handler", "Extract SVC#, set Privileged", C_ACCENT1),
    ("🟢", "JumpTable call", "MTR code access MTR RAM ✅", C_PRIV_GREEN),
    ("↓", "SVC #2 / demote", "CONTROL.nPRIV = 1", C_GRAY),
    ("🟡", "QUAL tiếp tục", "Unprivileged, MTR blocked", C_UNPRIV_ORANGE),
]
for i, (icon, title, desc, color) in enumerate(svc_steps):
    y = 1.8 + i * 0.75
    add_textbox(slide, 6.3, y, 0.5, 0.35, icon, font_size=16, color=color, alignment=PP_ALIGN.CENTER)
    add_textbox(slide, 6.9, y, 3, 0.3, title, font_size=14, color=C_WHITE, bold=True)
    add_textbox(slide, 6.9, y + 0.28, 3.5, 0.25, desc, font_size=11, color=C_GRAY)

# SVC code snippet
add_code_box(slide, 6.3, 6.0, 6.3, 1.2,
             "// Macro dùng trong QUAL code:\n"
             "#define JT_CALL_VOID(func, ...) do { \\\n"
             "    svc_elevate();    /* SVC #1 */    \\\n"
             "    func(__VA_ARGS__);                 \\\n"
             "    svc_demote();     /* SVC #2 */    \\\n"
             "} while(0)\n"
             "\n"
             "JT_CALL_VOID(GOS_SemaphoreTake, sem, 100);",
             font_size=11)

print("Slide 7: Exception & SVC - Done")

# -------- SLIDE 8: Context Switch + PendSV --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "PendSV Context Switch + CONTROL", "Giữ Privilege Level cho mỗi task", "4")

# PendSV flow
add_textbox(slide, 0.5, 1.3, 6, 0.4, "PendSV Handler — Sửa đổi cho Solution C", 
            font_size=18, color=C_ACCENT1, bold=True)

# Save/Restore steps
steps_save = [
    "1. Lấy PSP hiện tại (task cũ)",
    "2. STMDB: Push R4-R11 vào stack",
    "3. Push CONTROL register ⭐ (MỚI!)",
    "4. Lưu PSP vào TCB",
]
steps_restore = [
    "5. Gọi vTaskSwitchContext()",
    "6. Pop CONTROL register ⭐ (MỚI!)",
    "7. LDMIA: Pop R4-R11",
    "8. Set PSP, ISB, BX LR",
]

add_rounded_rect(slide, 0.5, 1.8, 5.8, 2.5, RGBColor(0x22, 0x33, 0x55), "", font_size=12)
add_textbox(slide, 0.7, 1.85, 3, 0.3, "SAVE (Task cũ)", font_size=14, color=C_ACCENT3, bold=True)
for i, s in enumerate(steps_save):
    color = C_ACCENT5 if "⭐" in s else C_LIGHT_GRAY
    add_textbox(slide, 0.8, 2.2 + i * 0.45, 5, 0.35, s, font_size=13, color=color)

add_rounded_rect(slide, 6.8, 1.8, 5.8, 2.5, RGBColor(0x22, 0x44, 0x33), "", font_size=12)
add_textbox(slide, 7.0, 1.85, 3, 0.3, "RESTORE (Task mới)", font_size=14, color=C_ACCENT2, bold=True)
for i, s in enumerate(steps_restore):
    color = C_ACCENT5 if "⭐" in s else C_LIGHT_GRAY
    add_textbox(slide, 7.1, 2.2 + i * 0.45, 5, 0.35, s, font_size=13, color=color)

# ASM code
add_textbox(slide, 0.5, 4.5, 5, 0.4, "Chỉ thêm 4 dòng ASM:", font_size=16, color=C_ACCENT5, bold=True)
add_code_box(slide, 0.5, 4.9, 6, 1.8,
             ";; SAVE - Sau STMDB R0!, {R4-R11}:\n"
             "    MRS     R3, CONTROL      ; Đọc CONTROL\n"
             "    STMDB   R0!, {R3}        ; Push vào stack\n"
             "\n"
             ";; RESTORE - Trước LDMIA R0!, {R4-R11}:\n"
             "    LDMIA   R0!, {R3}        ; Pop từ stack\n"
             "    MSR     CONTROL, R3      ; Ghi CONTROL\n"
             "    ISB                       ; Pipeline flush",
             font_size=12)

# Timeline visualization
add_textbox(slide, 7, 4.5, 5.5, 0.4, "Timeline: 2 tasks xen kẽ", font_size=16, color=C_ACCENT1, bold=True)

add_rounded_rect(slide, 7, 5.0, 5.5, 1, RGBColor(0x22, 0x44, 0x22),
                  "🟢 MTR Task — CONTROL=0x02 (Priv+PSP)\nTruy cập MTR RAM trực tiếp ✅",
                  font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 7, 6.2, 5.5, 1, RGBColor(0x44, 0x33, 0x11),
                  "🟡 QUAL Task — CONTROL=0x03 (Unpriv+PSP)\nTruy cập MTR qua SVC gate, trực tiếp ❌",
                  font_size=13, font_color=C_ACCENT3)

print("Slide 8: Context Switch - Done")

# -------- SLIDE 9: Memory Layout --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Memory Layout & MPU Mapping", "Linker Script → MPU Regions", "5")

# Memory map visualization
add_textbox(slide, 0.5, 1.3, 3, 0.4, "SRAM Layout (640KB)", 
            font_size=16, color=C_WHITE, bold=True)

# Stack bars representing memory regions
regions = [
    ("MTR RAM", "0x20000000", "~256KB", "Priv RW / Unpriv NA", C_ACCENT4, 2.2),
    ("GAP (Guard)", "0x20040000", "64KB", "No region → PRIVDEFENA", C_GRAY, 0.8),
    ("QUAL RAM", "0x20050000", "314KB", "Priv RW / Unpriv RW", C_ACCENT2, 2.5),
]

y = 1.8
for name, addr, size, ap, color, h_factor in regions:
    h = h_factor * 0.5
    add_rounded_rect(slide, 0.5, y, 5, h, RGBColor(
        min(color[0] + 30, 255) >> 1, 
        min(color[1] + 30, 255) >> 1, 
        min(color[2] + 30, 255) >> 1),
        f"{name}\n{addr}  |  {size}\nAP: {ap}", font_size=11, font_color=color)
    y += h + 0.15

# Access matrix
add_textbox(slide, 6, 1.3, 6.5, 0.4, "Access Matrix", 
            font_size=16, color=C_ACCENT1, bold=True)

access_data = [
    ["", "MTR RAM", "GAP", "QUAL RAM", "Peripheral"],
    ["MTR Task (Priv)", "RW ✅", "RW ✅", "RW ✅", "RW ✅"],
    ["QUAL Task (Unpriv)", "❌ FAULT", "❌ FAULT", "RW ✅", "❌ FAULT"],
    ["ISR (Handler)", "RW ✅", "RW ✅", "RW ✅", "RW ✅"],
]
add_table(slide, 6, 1.7, 6.8, 1.5, 4, 5, access_data)

# Linker config
add_textbox(slide, 6, 3.5, 6.5, 0.4, "Linker Script → MPU Config Pipeline", 
            font_size=16, color=C_ACCENT2, bold=True)

pipeline_items = [
    ("📝 Scatter File", "Quyết định DATA đặt ở đâu", C_ACCENT3),
    ("→", "", C_GRAY),
    ("🔗 Linker Symbols", "_mtr_start, _mtr_end", C_ACCENT1),
    ("→", "", C_GRAY),
    ("🛡️ MPU Config", "Dùng symbols làm base/limit", C_ACCENT2),
]
x = 6.1
for title, desc, color in pipeline_items:
    if title == "→":
        add_textbox(slide, x, 4.0, 0.4, 0.5, "→", font_size=20, color=C_GRAY, bold=True, alignment=PP_ALIGN.CENTER)
        x += 0.5
    else:
        w = 2.0
        add_rounded_rect(slide, x, 3.9, w, 0.8, RGBColor(0x31, 0x32, 0x4E),
                          f"{title}\n{desc}", font_size=11, font_color=color)
        x += w + 0.1

# Code example
add_code_box(slide, 6, 5.0, 6.5, 2.2,
             "/* Linker symbols trong C code */\n"
             "extern uint32_t _mtr_ram_start, _mtr_ram_end;\n"
             "\n"
             "void MPU_Config(void) {\n"
             "    uint32_t base  = (uint32_t)&_mtr_ram_start;\n"
             "    uint32_t limit = (uint32_t)&_mtr_ram_end - 1;\n"
             "    ARM_MPU_SetRegion(0,\n"
             "        ARM_MPU_RBAR(base, ...),\n"
             "        ARM_MPU_RLAR(limit, 0));\n"
             "}\n"
             "// ⚠️ &symbol = address, symbol = value (SAI!)",
             font_size=11)

# Key Alignment note
add_rounded_rect(slide, 0.5, 5.6, 5, 1.5, RGBColor(0x44, 0x33, 0x11),
                  "⚠ Linker & MPU phải nhất quán!\n\n"
                  "• Data ở đâu → Region ở đó\n"
                  "• M4: Power-of-2 aligned\n"
                  "• M33: 32-byte aligned\n"
                  "• Dùng __attribute__((aligned(32)))",
                  font_size=13, font_color=C_ACCENT5)

print("Slide 9: Memory Layout - Done")

# -------- SLIDE 10: Fault Handling --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Fault Handling", "Khi vi phạm MPU — Debug & Production", "5")

# Fault hierarchy
add_textbox(slide, 0.5, 1.3, 5, 0.4, "Fault Hierarchy", font_size=16, color=C_ACCENT4, bold=True)

fault_items = [
    ("MemManage (#4) ⭐", "MPU violation, XN execute", C_ACCENT3),
    ("BusFault (#5)", "Bus error, peripheral timeout", C_ACCENT1),
    ("UsageFault (#6)", "UNDEFINED, DIV/0, alignment", C_ACCENT1),
    ("HardFault (#3) 🔴", "Default / Escalated", C_ACCENT4),
]
for i, (name, desc, color) in enumerate(fault_items):
    y = 1.75 + i * 0.6
    add_rounded_rect(slide, 0.6, y, 5, 0.5, RGBColor(0x31, 0x32, 0x4E),
                      f"{name}  —  {desc}", font_size=12, font_color=color)

add_textbox(slide, 0.6, 4.2, 5.2, 0.4, 
            "⚠ PHẢI enable MemManage:\nSCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;",
            font_size=12, color=C_ACCENT5)

# Key registers
add_textbox(slide, 6.5, 1.3, 6, 0.4, "Key Registers — \"Camera an ninh\"", 
            font_size=16, color=C_ACCENT1, bold=True)

reg_data = [
    ["Register", "Address", "Mô tả"],
    ["CFSR", "0xE000ED28", "Fault Status (MMFSR+BFSR+UFSR)"],
    ["MMFAR", "0xE000ED34", "MemManage Fault Address ⭐"],
    ["HFSR", "0xE000ED2C", "HardFault Status (FORCED?)"],
    ["MMFSR.DACCVIOL", "Bit 1", "Data access violation ⭐"],
    ["MMFSR.MMARVALID", "Bit 7", "MMFAR address valid?"],
]
add_table(slide, 6.5, 1.7, 6, 2.0, 6, 3, reg_data)

# 4-step debug
add_textbox(slide, 0.5, 4.8, 12, 0.4, "Debug Technique — 4 bước \"Khám nghiệm\"", 
            font_size=18, color=C_WHITE, bold=True)

debug_steps = [
    ("1", "Xác định loại fault\nĐọc CFSR → MMFSR?", C_ACCENT1),
    ("2", "Tìm fault address\nMMFAR (nếu valid)", C_ACCENT2),
    ("3", "Tìm faulting PC\nstack[6] → addr2line", C_ACCENT3),
    ("4", "Fix!\nJT_CALL / fix bug", C_ACCENT5),
]
for i, (num, desc, color) in enumerate(debug_steps):
    x = 0.5 + i * 3.15
    add_rounded_rect(slide, x, 5.3, 2.9, 1.5, RGBColor(0x31, 0x32, 0x4E), "", font_size=12)
    add_rounded_rect(slide, x + 0.05, 5.35, 0.5, 0.5, color, num, font_size=16, bold=True, font_color=C_DARK_BG)
    add_textbox(slide, x + 0.1, 5.95, 2.6, 0.8, desc, font_size=12, color=C_LIGHT_GRAY)

print("Slide 10: Fault Handling - Done")

# -------- SLIDE 11: Project — Problem & JumpTable --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Áp dụng dự án — JumpTable Constraint", "Ràng buộc quan trọng nhất", "6")

# JumpTable explanation
add_textbox(slide, 0.5, 1.3, 6, 0.4, "JumpTable là gì?", font_size=18, color=C_ACCENT1, bold=True)

add_code_box(slide, 0.5, 1.8, 6, 1.8,
             "// JumpTable @ 0x0801E300: ~40 B.W instructions\n"
             "void jumpTableMTR(void) {\n"
             "    __asm(\"B.W __main\");            // JT[0]\n"
             "    __asm(\"B.W GOS_SemaphoreTake\"); // JT[1]\n"
             "    __asm(\"B.W Storage_Read\");       // JT[2]\n"
             "    ... (~40 functions)\n"
             "}\n"
             "\n"
             "// QUAL gọi → B.W → MTR code → access MTR RAM\n"
             "// B.W = SAME context, SAME privilege level!",
             font_size=11)

# Core problem
add_rounded_rect(slide, 0.5, 3.9, 6, 1.2, RGBColor(0x55, 0x22, 0x22),
                  "⚠ Vấn đề cốt lõi:\n\n"
                  "B.W = same privilege → QUAL (Unpriv) gọi JT\n"
                  "→ MTR code VẪN Unpriv → access MTR RAM → FAULT!\n"
                  "~35/40 JT functions CẦN MTR RAM!",
                  font_size=13, font_color=C_ACCENT4)

# Solution: SVC gate
add_rounded_rect(slide, 0.5, 5.4, 6, 1.5, RGBColor(0x22, 0x44, 0x22),
                  "✅ Giải pháp: SVC Gate\n\n"
                  "QUAL → SVC #1 (Elevate) → Gọi JT (Privileged)\n"
                  "→ Access MTR RAM OK → SVC #2 (Demote)\n"
                  "→ QUAL tiếp tục Unprivileged",
                  font_size=13, font_color=C_ACCENT2)

# JT Function categories - right side
add_textbox(slide, 7, 1.3, 5.5, 0.4, "Phân loại JT Functions", 
            font_size=18, color=C_ACCENT2, bold=True)

jt_data = [
    ["Category", "Ví dụ", "Cần MTR RAM?"],
    ["RTOS Services", "SemaphoreTake, QueueSend", "✅ Có"],
    ["Crypto", "Sha256Init, DecipherCbc", "✅ Có"],
    ["Storage", "Storage_Read, Write", "✅ Có"],
    ["MTR App", "HEART_GetConfig", "✅ Có"],
    ["HAL/LL", "LL_TIM_Init, GPIO_Init", "❌ Không"],
    ["Pure Functions", "SquareRoot, CRC32", "❌ Không"],
]
add_table(slide, 7, 1.8, 5.5, 2.5, 7, 3, jt_data)

# Conclusion
add_rounded_rect(slide, 7, 4.6, 5.5, 0.8, RGBColor(0x44, 0x33, 0x11),
                  "Kết luận: KHÔNG thể block MTR RAM 100% thời gian\n→ Phải TẠM MỞ khi gọi JumpTable (SVC gate!)",
                  font_size=13, font_color=C_ACCENT5)

# Jira requirement
add_rounded_rect(slide, 7, 5.7, 5.5, 1.2, RGBColor(0x22, 0x22, 0x55),
                  "Yêu cầu Jira:\n\"Detect when the APP/QUAL\naccesses MTR RAM by mistake\"\n\n"
                  "→ DETECT, không cần PREVENT 100%\n→ Solution C đáp ứng đủ!",
                  font_size=13, font_color=C_ACCENT1)

print("Slide 11: JumpTable - Done")

# -------- SLIDE 12: Solution Comparison --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "So sánh 3 Solutions", "A vs B vs C — Chọn Solution C ⭐", "6")

# 3 solution boxes
# Solution A
add_rounded_rect(slide, 0.5, 1.4, 3.9, 2.5, RGBColor(0x44, 0x22, 0x22),
                  "Solution A\nStatic MPU (đơn giản)\n\n"
                  "• MPU config 1 lần\n"
                  "• QUAL chạy Privileged\n"
                  "❌ QUAL có thể tắt MPU\n"
                  "❌ JumpTable FAULT!",
                  font_size=12, font_color=C_ACCENT4)

# Solution B
add_rounded_rect(slide, 4.7, 1.4, 3.9, 2.5, RGBColor(0x44, 0x33, 0x11),
                  "Solution B\nFreeRTOS-MPU (phức tạp)\n\n"
                  "• MPU dynamic mỗi switch\n"
                  "• Task-level isolation\n"
                  "✅ Bảo mật cao nhất\n"
                  "❌ Effort: 31-70 giờ!",
                  font_size=12, font_color=C_ACCENT3)

# Solution C
add_rounded_rect(slide, 8.9, 1.4, 3.9, 2.5, RGBColor(0x22, 0x44, 0x22),
                  "Solution C ⭐\nPriv/Unpriv + SVC\n\n"
                  "• MPU static + SVC gate\n"
                  "• QUAL = Unprivileged\n"
                  "✅ JT qua SVC gate\n"
                  "✅ Chỉ 4 ASM thêm!",
                  font_size=12, font_color=C_ACCENT2, bold=False)

# Comparison table
cmp_detail = [
    ["Tiêu chí", "Solution A", "Solution B", "Solution C ⭐"],
    ["MPU config", "Static", "Dynamic/switch", "Static (1 lần)"],
    ["QUAL privilege", "Privileged", "Unprivileged", "Unprivileged"],
    ["JT compatible?", "❌", "✅ (SVC)", "✅ (SVC gate)"],
    ["FreeRTOS port", "Không sửa", "MPU port (khác!)", "Standard + 4 ASM"],
    ["Context switch", "+0 cycle", "+50-80 cycles", "+10 cycles"],
    ["Effort", "Thấp (broken)", "31-70 giờ", "8-11 ngày"],
    ["Protection", "N/A", "Enforce (task)", "Detect (binary)"],
]
add_table(slide, 0.5, 4.2, 12.3, 3, 8, 4, cmp_detail)

print("Slide 12: Solution Comparison - Done")

# -------- SLIDE 13: Solution C Architecture --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Solution C — Kiến trúc chi tiết", "MPU Static + Priv/Unpriv + SVC Gate", "6")

# Core principles
principles = [
    ("1", "MPU static — config 1 lần, KHÔNG đổi runtime", C_ACCENT1),
    ("2", "QUAL tasks → Unprivileged, MTR tasks → Privileged", C_ACCENT2),
    ("3", "JumpTable → SVC elevate → gọi JT → SVC demote", C_ACCENT3),
    ("4", "PendSV save/restore CONTROL per-task", C_ACCENT5),
    ("5", "ISR → Handler mode → auto Privileged → zero overhead", C_ACCENT1),
]
for i, (num, text, color) in enumerate(principles):
    y = 1.4 + i * 0.52
    add_rounded_rect(slide, 0.5, y, 0.45, 0.42, color, num, font_size=12, bold=True, font_color=C_DARK_BG)
    add_textbox(slide, 1.1, y + 0.05, 8, 0.35, text, font_size=14, color=C_LIGHT_GRAY)

# Timeline diagram
add_textbox(slide, 0.5, 4.1, 12, 0.4, "Timeline trực quan", font_size=16, color=C_ACCENT5, bold=True)

# QUAL task timeline
add_textbox(slide, 0.5, 4.5, 1.5, 0.3, "QUAL Task:", font_size=12, color=C_ACCENT3, bold=True)
# Unprivileged blocks
add_rounded_rect(slide, 2.0, 4.5, 2, 0.5, RGBColor(0x44, 0x33, 0x00),
                  "Unprivileged\nMTR blocked ❌", font_size=10, font_color=C_ACCENT3)
add_rounded_rect(slide, 4.2, 4.5, 1.5, 0.5, RGBColor(0x22, 0x44, 0x22),
                  "SVC → Priv\nJT call ✅", font_size=10, font_color=C_ACCENT2)
add_rounded_rect(slide, 5.9, 4.5, 2, 0.5, RGBColor(0x44, 0x33, 0x00),
                  "Unprivileged\nMTR blocked ❌", font_size=10, font_color=C_ACCENT3)
add_rounded_rect(slide, 8.1, 4.5, 1.5, 0.5, RGBColor(0x22, 0x44, 0x22),
                  "SVC → Priv\nJT call ✅", font_size=10, font_color=C_ACCENT2)
add_rounded_rect(slide, 9.8, 4.5, 2.5, 0.5, RGBColor(0x44, 0x33, 0x00),
                  "Unprivileged\nMTR blocked ❌", font_size=10, font_color=C_ACCENT3)

# ISR timeline
add_textbox(slide, 0.5, 5.2, 1.5, 0.3, "ISR:", font_size=12, color=C_ACCENT1, bold=True)
add_rounded_rect(slide, 2.0, 5.2, 10.3, 0.5, RGBColor(0x22, 0x22, 0x55),
                  "Handler mode = auto Privileged → MTR RAM OK ✅  |  ISR latency: ZERO impact",
                  font_size=11, font_color=C_ACCENT1)

# Performance
add_textbox(slide, 0.5, 6.0, 12, 0.4, "Performance Impact", font_size=16, color=C_ACCENT2, bold=True)

perf_items = [
    ("SVC elevate", "~12-20 cycles", C_ACCENT1),
    ("SVC demote", "~4-6 cycles", C_ACCENT1),
    ("Total/JT_CALL", "~16-26 cycles (≈160ns @ 160MHz)", C_ACCENT2),
    ("Overall CPU", "< 0.001%", C_ACCENT2),
    ("ISR latency", "ZERO impact ✅", C_ACCENT5),
]
for i, (label, value, color) in enumerate(perf_items):
    x = 0.5 + (i % 3) * 4.2
    y = 6.4 + (i // 3) * 0.45
    add_textbox(slide, x, y, 2, 0.3, f"{label}:", font_size=12, color=C_GRAY)
    add_textbox(slide, x + 1.8, y, 2.3, 0.3, value, font_size=12, color=color, bold=True)

print("Slide 13: Solution C Architecture - Done")

# -------- SLIDE 14: Migration Path --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Migration Path & Implementation", "Lộ trình triển khai 5 phases", "6")

phases = [
    ("Phase 1", "Static MPU Config", "4 regions, PRIVDEFENA=1\nEnable MemManage Fault", C_ACCENT2, "2 ngày"),
    ("Phase 2", "SVC Handler + JT_CALL", "SVC_Handler C\nJT_CALL macro wrappers", C_ACCENT1, "3 ngày"),
    ("Phase 3", "PendSV Modification", "4 ASM lines\nCONTROL save/restore", C_ACCENT1, "1 ngày"),
    ("Phase 4", "Audit & Testing", "JT call sites audit\nStress testing", C_ACCENT3, "2-3 ngày"),
    ("Phase 5", "Optional: → Sol B", "Nếu cần task-level\nisolation (IEC 61508)", C_GRAY, "31-70h"),
]

for i, (label, title, desc, color, effort) in enumerate(phases):
    y = 1.4 + i * 1.07
    # Phase badge
    add_rounded_rect(slide, 0.5, y, 1.2, 0.45, color, label, font_size=12, bold=True, font_color=C_DARK_BG)
    # Title
    add_textbox(slide, 1.85, y, 3, 0.35, title, font_size=16, color=C_WHITE, bold=True)
    # Description
    add_textbox(slide, 1.85, y + 0.35, 3.5, 0.6, desc, font_size=12, color=C_GRAY)
    # Effort
    add_textbox(slide, 5.5, y + 0.1, 1.3, 0.3, effort, font_size=14, color=color, bold=True, alignment=PP_ALIGN.RIGHT)
    # Arrow down
    if i < 4:
        add_textbox(slide, 0.9, y + 0.55, 0.5, 0.4, "↓", font_size=18, color=C_GRAY, alignment=PP_ALIGN.CENTER)

# Right: Code integration example
add_textbox(slide, 7.2, 1.3, 5.5, 0.4, "Code Integration Summary", 
            font_size=16, color=C_ACCENT5, bold=True)

add_code_box(slide, 7.2, 1.8, 5.5, 5.0,
             "/* ═══ Phase 1: MPU Config (startup) ═══ */\n"
             "void MPU_Config_Init(void) {\n"
             "    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;\n"
             "    ARM_MPU_Disable();\n"
             "    // Region 0: MTR RAM — Priv RW, Unpriv NA\n"
             "    ARM_MPU_SetRegion(0, ...);\n"
             "    // Region 1: QUAL RAM — Priv+Unpriv RW\n"
             "    ARM_MPU_SetRegion(1, ...);\n"
             "    ARM_MPU_Enable(MPU_CTRL_PRIVDEFENA_Msk);\n"
             "}\n"
             "\n"
             "/* ═══ Phase 2: QUAL Task ═══ */\n"
             "void QUAL_Task(void *p) {\n"
             "    SVC_Demote();  // Đầu task\n"
             "    for (;;) {\n"
             "        JT_CALL_VOID(GOS_SemTake, sem, 100);\n"
             "        process_event(...);\n"
             "    }\n"
             "}\n"
             "\n"
             "/* ═══ Phase 3: PendSV (4 ASM) ═══ */\n"
             "// STMDB R0!, {R3}  // Save CONTROL\n"
             "// LDMIA R0!, {R3}  // Restore CONTROL\n"
             "// MSR CONTROL, R3; ISB",
             font_size=10)

print("Slide 14: Migration - Done")

# -------- SLIDE 15: Demo Overview --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Live Demo — STM32F407 Discovery", "5 demos minh họa toàn bộ kiến thức", "7")

demos = [
    ("Demo 1", "MPU Basic Region", 
     "Cấu hình 1 region Read-Only\nĐọc buffer → ✅\nGhi buffer → ❌ MemManage Fault!",
     C_ACCENT1, "🟢 xanh → 🔴 đỏ"),
    ("Demo 2", "Privilege Switch",
     "Privileged → Ghi OK\n__set_CONTROL(1) → Unprivileged\nGhi → ❌ FAULT!",
     C_ACCENT2, "🟢 → 🟠 → 🔴"),
    ("Demo 3", "SVC Gate",
     "Unprivileged → SVC elevate\n→ Ghi OK → SVC demote\n→ Ghi trực tiếp → FAULT!",
     C_ACCENT3, "🟠→🟢→🟠→🔴"),
    ("Demo 4", "FreeRTOS + CONTROL",
     "2 tasks: Priv (CONTROL=0x02)\nvà Unpriv (CONTROL=0x03)\nXen kẽ, CONTROL đúng mỗi task",
     C_ACCENT5, "🟢 blink + 🟠 blink"),
    ("Demo 5", "Mở rộng",
     "Stack overflow detection\nPeripheral isolation\nExecute Never (XN)",
     C_ACCENT4, "Ý tưởng"),
]

for i, (num, title, desc, color, led) in enumerate(demos):
    y = 1.4 + i * 1.15
    add_rounded_rect(slide, 0.5, y, 1.3, 0.8, color, num, font_size=13, bold=True, font_color=C_DARK_BG)
    add_textbox(slide, 2.0, y, 3, 0.35, title, font_size=18, color=C_WHITE, bold=True)
    add_textbox(slide, 2.0, y + 0.35, 4.5, 0.6, desc, font_size=12, color=C_LIGHT_GRAY)
    add_textbox(slide, 7.5, y + 0.1, 5, 0.35, f"LED: {led}", font_size=13, color=color, bold=True)

# Bottom: Board info
add_rounded_rect(slide, 0.5, 6.8, 3, 0.5, RGBColor(0x31, 0x32, 0x4E),
                  "Board: STM32F407 Discovery", font_size=13, font_color=C_ACCENT1)
add_rounded_rect(slide, 3.8, 6.8, 3, 0.5, RGBColor(0x31, 0x32, 0x4E),
                  "Core: Cortex-M4 (PMSAv7)", font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 7.1, 6.8, 3, 0.5, RGBColor(0x31, 0x32, 0x4E),
                  "RTOS: FreeRTOS std port", font_size=13, font_color=C_ACCENT3)
add_rounded_rect(slide, 10.4, 6.8, 2.5, 0.5, RGBColor(0x31, 0x32, 0x4E),
                  "Output: LED + UART", font_size=13, font_color=C_ACCENT5)

print("Slide 15: Demo Overview - Done")

# -------- SLIDE 16: Demo 1 Detail --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Demo 1: MPU Basic Region", "Cấu hình Read-Only → Trigger Fault", "7")

# Flow
flow_items = [
    ("1", "Cấu hình MPU\nRegion 0: buffer = RO", C_ACCENT1),
    ("→", "", C_GRAY),
    ("2", "Đọc buffer\n✅ OK — LED xanh", C_ACCENT2),
    ("→", "", C_GRAY),
    ("3", "Ghi buffer\n❌ MemManage Fault!", C_ACCENT4),
    ("→", "", C_GRAY),
    ("4", "Fault Handler\nLED đỏ + UART log", C_ACCENT3),
]
x = 0.3
for item in flow_items:
    if item[0] == "→":
        add_textbox(slide, x, 1.6, 0.4, 0.6, "→", font_size=24, color=C_GRAY, alignment=PP_ALIGN.CENTER)
        x += 0.5
    else:
        add_rounded_rect(slide, x, 1.4, 2.6, 1, RGBColor(0x31, 0x32, 0x4E),
                          f"{item[0]}. {item[1]}", font_size=12, font_color=item[2])
        x += 2.8

# Code
add_code_box(slide, 0.5, 2.7, 7.5, 3.5,
             "__attribute__((aligned(1024)))\n"
             "uint32_t protected_buffer[256]; // 1KB, aligned\n"
             "\n"
             "void MPU_Config_Demo1(void) {\n"
             "    HAL_MPU_Disable();\n"
             "    MPU_Region_InitTypeDef MPU_Init = {0};\n"
             "    MPU_Init.Enable           = MPU_REGION_ENABLE;\n"
             "    MPU_Init.BaseAddress      = (uint32_t)protected_buffer;\n"
             "    MPU_Init.Size             = MPU_REGION_SIZE_1KB;\n"
             "    MPU_Init.AccessPermission = MPU_REGION_PRIV_RO; // RO!\n"
             "    HAL_MPU_ConfigRegion(&MPU_Init);\n"
             "    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);\n"
             "}\n"
             "\n"
             "// Test:\n"
             "uint32_t val = protected_buffer[0]; // ✅ Read OK\n"
             "protected_buffer[0] = 0xDEADDEAD;   // ❌ FAULT!",
             font_size=11)

# Expected output
add_rounded_rect(slide, 8.5, 2.7, 4.3, 3.5, RGBColor(0x22, 0x33, 0x22),
                  "📟 UART Output:\n\n"
                  "Test 1 PASS: Read = 0xCAFEBABE\n"
                  "About to write...\n"
                  "MemManage! MMFAR=0x20000400\n"
                  "           PC=0x080012A4\n\n"
                  "🟢 LED xanh sáng (đọc OK)\n"
                  "   → 2 giây →\n"
                  "🔴 LED đỏ sáng (FAULT!)",
                  font_size=12, font_color=C_ACCENT2)

# Key lesson
add_rounded_rect(slide, 0.5, 6.5, 12.3, 0.8, RGBColor(0x22, 0x22, 0x55),
                  "💡 Key lesson: MPU check NGAY tại hardware level — zero overhead cho read hợp lệ, instant fault cho write bất hợp pháp",
                  font_size=15, font_color=C_ACCENT1, bold=True)

print("Slide 16: Demo 1 - Done")

# -------- SLIDE 17: Demo 3 Detail (SVC Gate) --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Demo 3: SVC Gate — Elevate/Demote", "Pattern chính cho dự án", "7")

# SVC flow visual
steps = [
    ("🟡 Unprivileged", "CONTROL = 0x01", C_UNPRIV_ORANGE),
    ("SVC #1 → Elevate", "Handler mode → set Priv", C_ACCENT1),
    ("🟢 Privileged", "CONTROL = 0x00", C_PRIV_GREEN),
    ("Ghi buffer ✅", "MTR RAM accessible", C_ACCENT2),
    ("SVC #2 → Demote", "CONTROL = 0x01", C_ACCENT1),
    ("🟡 Unprivileged", "MTR blocked lại", C_UNPRIV_ORANGE),
    ("Ghi buffer ❌", "MemManage Fault!", C_ACCENT4),
]

for i, (title, desc, color) in enumerate(steps):
    x = 0.3 + i * 1.8
    h = 0.9
    add_rounded_rect(slide, x, 1.4, 1.6, h, RGBColor(
        color[0] >> 2, color[1] >> 2, color[2] >> 2),
        f"{title}\n{desc}", font_size=10, font_color=color)
    if i < len(steps) - 1:
        add_textbox(slide, x + 1.6, 1.6, 0.25, 0.4, "→", font_size=14, color=C_GRAY)

# SVC Handler code
add_code_box(slide, 0.5, 2.6, 6, 3.5,
             "// SVC_Handler_C — dispatch SVC number\n"
             "void SVC_Handler_C(uint32_t *stack) {\n"
             "    uint8_t svc_num = ((uint8_t*)stack[6])[-2];\n"
             "    switch (svc_num) {\n"
             "        case 1: // ELEVATE → Privileged\n"
             "            __set_CONTROL(__get_CONTROL() & ~0x01);\n"
             "            __ISB();\n"
             "            break;\n"
             "        case 2: // DEMOTE → Unprivileged\n"
             "            __set_CONTROL(__get_CONTROL() | 0x01);\n"
             "            __ISB();\n"
             "            break;\n"
             "    }\n"
             "}",
             font_size=11)

# Usage code
add_code_box(slide, 7, 2.6, 5.5, 3.5,
             "// Trong QUAL code:\n"
             "svc_elevate();  // SVC #1\n"
             "protected_buffer[0] = 0xBBBBBBBB; // ✅ OK\n"
             "svc_demote();   // SVC #2\n"
             "\n"
             "// Hoặc dùng JT_CALL macro:\n"
             "#define JT_CALL_VOID(func, ...) do { \\\n"
             "    svc_elevate();                    \\\n"
             "    func(__VA_ARGS__);                \\\n"
             "    svc_demote();                     \\\n"
             "} while(0)\n"
             "\n"
             "JT_CALL_VOID(GOS_SemaphoreTake, sem, 100);\n"
             "// Đây là pattern chính cho dự án! ⭐",
             font_size=11)

# LED sequence
add_rounded_rect(slide, 0.5, 6.4, 12.3, 0.8, RGBColor(0x31, 0x32, 0x4E),
                  "LED: 🟠 Unpriv → 🟢 Elevate → 🟠 Demote → 🟢 Elevate (JT_CALL) → 🟠 Demote → 🔴 FAULT! (direct access)",
                  font_size=15, font_color=C_ACCENT5, bold=True)

print("Slide 17: Demo 3 - Done")

# -------- SLIDE 18: Key Takeaways --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)
slide_header(slide, "Key Takeaways", "Tổng kết những điểm chính")

takeaways = [
    ("🛡️", "MPU = phần cứng bảo vệ bộ nhớ",
     "Zero-cost cho access hợp lệ, instant fault cho vi phạm. Không phải MMU — không có address translation.",
     C_ACCENT1),
    ("🔑", "2 chiều bảo vệ: Mode × Privilege",
     "Handler mode = luôn Privileged. Thread mode = configurable. CONTROL register quyết định.",
     C_ACCENT2),
    ("🚪", "SVC Gate = controlled entry point",
     "Unprivileged → SVC → Handler (Privileged) → set nPRIV=0 → access OK → demote lại.",
     C_ACCENT3),
    ("⚙️", "Solution C = best fit cho dự án",
     "Static MPU + Priv/Unpriv + SVC gate. Chỉ 4 ASM trong PendSV. < 0.001% overhead.",
     C_ACCENT5),
    ("🐛", "Detect bugs bằng phần cứng",
     "Wild pointer vào MTR RAM → MemManage Fault → CrashReport → biết chính xác FILE + LINE.",
     C_ACCENT4),
]

for i, (icon, title, desc, color) in enumerate(takeaways):
    y = 1.3 + i * 1.15
    add_textbox(slide, 0.5, y, 0.6, 0.5, icon, font_size=28, alignment=PP_ALIGN.CENTER)
    add_textbox(slide, 1.2, y, 10, 0.4, title, font_size=20, color=color, bold=True)
    add_textbox(slide, 1.2, y + 0.4, 11, 0.5, desc, font_size=14, color=C_LIGHT_GRAY)

# Quick ref
add_rounded_rect(slide, 0.5, 6.7, 12.3, 0.6, RGBColor(0x22, 0x22, 0x55),
                  "📚 Tài liệu chi tiết: Sharing/ folder (7 phần) | Knowledge Base: 00_ARM_Privilege → 80_Practise | Solution.md",
                  font_size=14, font_color=C_ACCENT1)

print("Slide 18: Takeaways - Done")

# -------- SLIDE 19: Q&A --------
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, C_DARK_BG)

add_textbox(slide, 0.5, 2.0, 12.3, 1,
            "Q & A",
            font_size=64, color=C_WHITE, bold=True, alignment=PP_ALIGN.CENTER)

div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                              Inches(4.5), Inches(3.2), Inches(4.3), Inches(0.03))
div.fill.solid()
div.fill.fore_color.rgb = C_ACCENT1
div.line.fill.background()

add_textbox(slide, 0.5, 3.5, 12.3, 0.5,
            "Câu hỏi & Thảo luận",
            font_size=24, color=C_ACCENT1, alignment=PP_ALIGN.CENTER)

add_textbox(slide, 0.5, 4.5, 12.3, 0.5,
            "Cảm ơn đã lắng nghe!",
            font_size=20, color=C_GRAY, alignment=PP_ALIGN.CENTER)

# Resource boxes
add_rounded_rect(slide, 2, 5.5, 3, 1, RGBColor(0x31, 0x32, 0x4E),
                  "📂 Tài liệu\nSharing/ (7 phần)\nKnowledge Base", font_size=13, font_color=C_ACCENT1)
add_rounded_rect(slide, 5.3, 5.5, 3, 1, RGBColor(0x31, 0x32, 0x4E),
                  "🔧 Demo Code\n07_Demo_STM32F407.md\nCopy & Flash", font_size=13, font_color=C_ACCENT2)
add_rounded_rect(slide, 8.6, 5.5, 3, 1, RGBColor(0x31, 0x32, 0x4E),
                  "📋 Solution\nSolution.md\nConfluence.md", font_size=13, font_color=C_ACCENT3)

print("Slide 19: Q&A - Done")

# ========== SAVE ==========
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MPU_Sharing_30min.pptx")
prs.save(output_path)
print(f"\n✅ Saved to: {output_path}")
print(f"Total slides: {len(prs.slides)}")
