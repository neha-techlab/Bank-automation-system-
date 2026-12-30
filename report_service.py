import io
import csv
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

class ReportService:
    @staticmethod
    def generate_statement_pdf(account, transactions, start_date=None, end_date=None):
        """Generates an official bank account statement in PDF format using ReportLab."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        elements = []
        styles = getSampleStyleSheet()

        # Custom Styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=18,
            textColor=colors.HexColor('#0F172A'),
            spaceAfter=6
        )
        subtitle_style = ParagraphStyle(
            'DocSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            textColor=colors.HexColor('#64748B'),
            spaceAfter=14
        )
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading3'],
            fontName='Helvetica-Bold',
            fontSize=11,
            textColor=colors.HexColor('#1E293B'),
            spaceBefore=10,
            spaceAfter=6
        )

        # Header
        elements.append(Paragraph("APEX CLOUD BANK", title_style))
        elements.append(Paragraph("Official Statement of Account | Certified Cloud Banking System", subtitle_style))
        elements.append(Spacer(1, 10))

        # Account Details Table
        branch_info = account.branch.branch_name if account.branch else "Main Branch"
        ifsc_info = account.branch.ifsc_code if account.branch else "APEX0001001"
        
        info_data = [
            ["Account Holder:", account.user.full_name, "Account Number:", account.account_number],
            ["Account Type:", f"{account.account_type.upper()} ACCOUNT", "Currency / Status:", f"{account.currency} ({account.status.upper()})"],
            ["Branch:", branch_info, "IFSC Code:", ifsc_info],
            ["Statement Period:", f"{start_date or 'All Time'} to {end_date or 'Present'}", "Current Balance:", f"INR {account.balance:,.2f}"]
        ]
        info_table = Table(info_data, colWidths=[110, 160, 110, 160])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1E293B')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 16))

        # Transactions Table
        elements.append(Paragraph("Transaction Activity", section_style))
        txn_data = [["Date & Time", "Reference", "Type / Channel", "Description", "Amount (INR)", "Balance (INR)"]]
        
        for t in transactions:
            is_credit = (t.type == 'deposit') or (t.recipient_account_no == account.account_number and t.type == 'transfer')
            amt_str = f"+{t.amount:,.2f}" if is_credit else f"-{t.amount:,.2f}"
            date_str = t.created_at.strftime("%d/%m/%Y %H:%M") if t.created_at else "N/A"
            desc = (t.description or "")[:35]
            txn_data.append([
                date_str,
                t.txn_reference[-12:],
                f"{t.type.upper()} ({t.transfer_mode})",
                desc,
                amt_str,
                f"{t.balance_after:,.2f}"
            ])

        if len(txn_data) == 1:
            txn_data.append(["-", "-", "No transactions found", "-", "-", "-"])

        txn_table = Table(txn_data, colWidths=[85, 80, 95, 140, 75, 65])
        txn_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7.5),
            ('ALIGN', (4, 0), (-1, -1), 'RIGHT'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#94A3B8')),
        ]))
        elements.append(txn_table)
        elements.append(Spacer(1, 20))

        # Footer
        elements.append(Paragraph("This is a computer-generated official banking document securely authenticated by Apex Cloud Core Banking Engine.", subtitle_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_statement_excel(account, transactions):
        """Generates an Excel statement (.xlsx) with OpenPyXL."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Account Statement"

        header_font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
        sub_font = Font(name="Arial", size=10, bold=True, color="334155")
        bold_font = Font(name="Arial", size=9, bold=True)
        norm_font = Font(name="Arial", size=9)

        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        accent_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")

        # Bank Header
        ws.merge_cells("A1:G1")
        ws["A1"] = "APEX CLOUD BANK - ACCOUNT STATEMENT"
        ws["A1"].font = header_font
        ws["A1"].fill = header_fill
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        # Account Meta
        ws["A3"] = "Account Holder:"
        ws["B3"] = account.user.full_name
        ws["D3"] = "Account Number:"
        ws["E3"] = account.account_number

        ws["A4"] = "Account Type:"
        ws["B4"] = account.account_type.upper()
        ws["D4"] = "Current Balance:"
        ws["E4"] = account.balance

        ws["A5"] = "IFSC Code:"
        ws["B5"] = account.branch.ifsc_code if account.branch else "APEX0001001"
        ws["D5"] = "Generated At:"
        ws["E5"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for row in range(3, 6):
            ws[f"A{row}"].font = bold_font
            ws[f"D{row}"].font = bold_font
            ws[f"B{row}"].font = norm_font
            ws[f"E{row}"].font = norm_font

        # Transactions Header
        headers = ["Date", "Txn Reference", "Type", "Channel", "Description", "Amount", "Balance After"]
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=7, column=col_idx, value=h)
            cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")

        # Rows
        row_idx = 8
        for t in transactions:
            ws.cell(row=row_idx, column=1, value=t.created_at.strftime("%Y-%m-%d %H:%M:%S") if t.created_at else "")
            ws.cell(row=row_idx, column=2, value=t.txn_reference)
            ws.cell(row=row_idx, column=3, value=t.type.upper())
            ws.cell(row=row_idx, column=4, value=t.transfer_mode)
            ws.cell(row=row_idx, column=5, value=t.description or "")
            amt_cell = ws.cell(row=row_idx, column=6, value=t.amount)
            amt_cell.number_format = "#,##0.00"
            bal_cell = ws.cell(row=row_idx, column=7, value=t.balance_after)
            bal_cell.number_format = "#,##0.00"
            
            if row_idx % 2 == 0:
                for col in range(1, 8):
                    ws.cell(row=row_idx, column=col).fill = accent_fill

            row_idx += 1

        # Adjust column widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_statement_csv(account, transactions):
        """Generates CSV statement string buffer."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["APEX CLOUD BANK - ACCOUNT STATEMENT"])
        writer.writerow(["Account Holder", account.user.full_name])
        writer.writerow(["Account Number", account.account_number])
        writer.writerow(["Account Type", account.account_type])
        writer.writerow(["Current Balance", account.balance])
        writer.writerow([])
        writer.writerow(["Timestamp", "Reference", "Type", "Mode", "Description", "Amount", "Balance After"])
        
        for t in transactions:
            writer.writerow([
                t.created_at.strftime("%Y-%m-%d %H:%M:%S") if t.created_at else "",
                t.txn_reference,
                t.type,
                t.transfer_mode,
                t.description or "",
                t.amount,
                t.balance_after
            ])
            
        buffer.seek(0)
        return io.BytesIO(buffer.getvalue().encode('utf-8'))
