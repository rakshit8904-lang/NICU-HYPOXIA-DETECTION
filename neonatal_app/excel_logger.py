"""
Auto-logs vitals to Excel file using openpyxl.
Creates file on first use; appends rows on each vital submission.
"""
import os
from datetime import datetime

EXCEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'excel_logs', 'vitals_log.xlsx')

HEADERS = [
    'Timestamp', 'Patient ID', 'Baby Name', 'SpO2 (%)',
    'Heart Rate (bpm)', 'Temperature (°C)', 'PF Index',
    'Prediction Level', 'Prediction Label', 'Confidence Normal',
    'Confidence Warning', 'Confidence Critical',
]

LEVEL_LABELS = {0: 'Normal', 1: 'Warning', 2: 'Critical'}


def ensure_excel_file():
    """Create Excel file with headers if it doesn't exist."""
    try:
        import openpyxl
    except ImportError:
        return False

    os.makedirs(os.path.dirname(EXCEL_PATH), exist_ok=True)

    if not os.path.exists(EXCEL_PATH):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Vitals Log"

        # Style headers
        from openpyxl.styles import Font, PatternFill, Alignment
        header_font = Font(bold=True, color='FFFFFF', size=11)
        header_fill = PatternFill(start_color='1A3A5C', end_color='1A3A5C', fill_type='solid')

        for col, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')

        # Set column widths
        widths = [20, 15, 20, 12, 18, 18, 12, 18, 18, 20, 20, 22]
        for col, width in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width

        wb.save(EXCEL_PATH)
    return True


def log_vital(patient_id, baby_name, spo2, heart_rate, temperature, pf_index,
              prediction_level, confidence_dict=None):
    """Append a vitals row to the Excel log."""
    try:
        import openpyxl
        from openpyxl.styles import PatternFill, Font
    except ImportError:
        print("openpyxl not installed — Excel logging disabled.")
        return False

    ensure_excel_file()

    try:
        wb = openpyxl.load_workbook(EXCEL_PATH)
        ws = wb.active

        if confidence_dict is None:
            confidence_dict = {}

        row = [
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            patient_id,
            baby_name,
            round(spo2, 2),
            round(heart_rate, 1),
            round(temperature, 2),
            round(pf_index, 1),
            prediction_level,
            LEVEL_LABELS.get(prediction_level, 'Unknown'),
            round(confidence_dict.get(0, 0.0) * 100, 1),
            round(confidence_dict.get(1, 0.0) * 100, 1),
            round(confidence_dict.get(2, 0.0) * 100, 1),
        ]

        new_row = ws.max_row + 1
        for col, value in enumerate(row, 1):
            ws.cell(row=new_row, column=col, value=value)

        # Color-code rows by prediction level
        level_colors = {0: 'E8F5E9', 1: 'FFF9C4', 2: 'FFEBEE'}
        fill_color = level_colors.get(prediction_level, 'FFFFFF')
        fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type='solid')
        for col in range(1, len(HEADERS) + 1):
            ws.cell(row=new_row, column=col).fill = fill

        wb.save(EXCEL_PATH)
        return True
    except Exception as e:
        print(f"Excel log error: {e}")
        return False
