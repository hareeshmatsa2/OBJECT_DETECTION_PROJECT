import csv
import os
import datetime

class ReportExporter:
    """
    Subsystem responsible for exporting detection logs and weather metrics
    into CSV, Excel, and structured PDF reports.
    """
    @staticmethod
    def export_csv(file_path, log_data):
        """
        Exports history logs to a CSV file.
        log_data: list of dicts [{'timestamp', 'weather', 'class', 'confidence'}]
        """
        try:
            with open(file_path, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Weather Condition', 'Object Category', 'Detection Confidence (%)'])
                for item in log_data:
                    writer.writerow([
                        item.get('timestamp', ''),
                        item.get('weather', ''),
                        item.get('class', ''),
                        f"{item.get('confidence', 0.0) * 100:.2f}"
                    ])
            return True, f"Successfully exported to CSV: {os.path.basename(file_path)}"
        except Exception as e:
            return False, f"Failed to export CSV: {e}"

    @staticmethod
    def export_excel(file_path, log_data):
        """
        Exports history logs to a beautifully formatted Excel sheet.
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Detection Log Summary"
            
            # Styles
            font_title = Font(name='Segoe UI', size=16, bold=True, color='2C3E50')
            font_header = Font(name='Segoe UI', size=11, bold=True, color='FFFFFF')
            font_data = Font(name='Segoe UI', size=10)
            
            fill_header = PatternFill(start_color='3F51B5', end_color='3F51B5', fill_type='solid') # Indigo header
            fill_zebra = PatternFill(start_color='F5F7FA', end_color='F5F7FA', fill_type='solid')
            
            align_center = Alignment(horizontal='center', vertical='center')
            align_left = Alignment(horizontal='left', vertical='center')
            
            border_thin = Border(
                left=Side(style='thin', color='BDC3C7'),
                right=Side(style='thin', color='BDC3C7'),
                top=Side(style='thin', color='BDC3C7'),
                bottom=Side(style='thin', color='BDC3C7')
            )
            
            # Title
            ws.merge_cells('A1:D1')
            ws['A1'] = "CWAD-YOLO Object Detection & Weather Report"
            ws['A1'].font = font_title
            ws['A1'].alignment = align_left
            ws.row_dimensions[1].height = 30
            
            # Empty spacer
            ws.append([])
            
            # Headers
            headers = ['Timestamp', 'Weather Condition', 'Object Category', 'Confidence Score (%)']
            ws.append(headers)
            header_row_idx = 3
            ws.row_dimensions[header_row_idx].height = 24
            
            for col_idx in range(1, 5):
                cell = ws.cell(row=header_row_idx, column=col_idx)
                cell.font = font_header
                cell.fill = fill_header
                cell.alignment = align_center
                cell.border = border_thin
                
            # Write data rows
            for idx, item in enumerate(log_data):
                row_data = [
                    item.get('timestamp', ''),
                    item.get('weather', ''),
                    item.get('class', ''),
                    f"{item.get('confidence', 0.0) * 100:.1f}%"
                ]
                ws.append(row_data)
                curr_row = idx + 4
                ws.row_dimensions[curr_row].height = 20
                
                # Striping and borders
                for col_idx in range(1, 5):
                    cell = ws.cell(row=curr_row, column=col_idx)
                    cell.font = font_data
                    cell.border = border_thin
                    if col_idx in [2, 4]:
                        cell.alignment = align_center
                    else:
                        cell.alignment = align_left
                        
                    if idx % 2 == 1:
                        cell.fill = fill_zebra
                        
            # Adjust column widths
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 3, 15)
                
            wb.save(file_path)
            return True, f"Successfully exported to Excel: {os.path.basename(file_path)}"
        except Exception as e:
            return False, f"Failed to export Excel: {e}"

    @staticmethod
    def export_pdf(file_path, log_data):
        """
        Generates a premium, formatted PDF report using ReportLab.
        """
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            
            doc = SimpleDocTemplate(file_path, pagesize=letter,
                                    rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
            story = []
            
            # Setup styles
            styles = getSampleStyleSheet()
            
            title_style = ParagraphStyle(
                'DocTitle',
                parent=styles['Heading1'],
                fontName='Helvetica-Bold',
                fontSize=22,
                textColor=colors.HexColor('#1E1E24'),
                spaceAfter=15
            )
            
            meta_style = ParagraphStyle(
                'MetaStyle',
                parent=styles['Normal'],
                fontName='Helvetica',
                fontSize=9,
                textColor=colors.HexColor('#7F8C8D')
            )
            
            h2_style = ParagraphStyle(
                'SectionHeader',
                parent=styles['Heading2'],
                fontName='Helvetica-Bold',
                fontSize=14,
                textColor=colors.HexColor('#3F51B5'),
                spaceBefore=15,
                spaceAfter=10
            )
            
            body_style = ParagraphStyle(
                'TableBody',
                parent=styles['Normal'],
                fontName='Helvetica',
                fontSize=9,
                textColor=colors.HexColor('#2C3E50')
            )
            
            header_cell_style = ParagraphStyle(
                'TableHeaderCell',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=9,
                textColor=colors.white
            )
            
            # Write Header details
            story.append(Paragraph("Weather-Adaptive Enhanced CWAD-YOLO", title_style))
            story.append(Paragraph(f"Detection Logs & System Performance Report", ParagraphStyle('Sub', parent=title_style, fontSize=14, spaceAfter=5)))
            
            curr_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            story.append(Paragraph(f"Generated on: {curr_time} | Scope: Autonomous Driving adverse conditions monitoring", meta_style))
            story.append(Spacer(1, 15))
            
            # Write metrics summary cards (as a table)
            total_objs = len(log_data)
            avg_conf = (sum([item.get('confidence', 0.0) for item in log_data]) / total_objs) * 100 if log_data else 0.0
            
            # Count weather distribution
            weather_counts = {}
            for item in log_data:
                w = item.get('weather', 'Clear')
                weather_counts[w] = weather_counts.get(w, 0) + 1
            weather_summary = ", ".join([f"{k}: {v}" for k, v in weather_counts.items()]) if weather_counts else "N/A"
            
            summary_data = [
                [Paragraph("<b>Total Detections:</b>", body_style), Paragraph(str(total_objs), body_style)],
                [Paragraph("<b>Average Confidence:</b>", body_style), Paragraph(f"{avg_conf:.1f}%", body_style)],
                [Paragraph("<b>Weather Breakdown:</b>", body_style), Paragraph(weather_summary, body_style)]
            ]
            
            summary_table = Table(summary_data, colWidths=[120, 400])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8F9FA')),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 8),
                ('TOPPADDING', (0,0), (-1,-1), 8),
                ('LEFTPADDING', (0,0), (-1,-1), 12),
                ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ]))
            
            story.append(Paragraph("Executive Performance Metrics", h2_style))
            story.append(summary_table)
            story.append(Spacer(1, 20))
            
            # Detections History Table
            story.append(Paragraph("Detailed Detection Stream Log", h2_style))
            
            table_headers = [
                Paragraph("Timestamp", header_cell_style),
                Paragraph("Weather Context", header_cell_style),
                Paragraph("Detected Object", header_cell_style),
                Paragraph("Confidence Score", header_cell_style)
            ]
            
            table_rows = [table_headers]
            for item in log_data:
                table_rows.append([
                    Paragraph(item.get('timestamp', ''), body_style),
                    Paragraph(item.get('weather', ''), body_style),
                    Paragraph(item.get('class', ''), body_style),
                    Paragraph(f"{item.get('confidence', 0.0) * 100:.1f}%", body_style)
                ])
                
            history_table = Table(table_rows, colWidths=[140, 110, 140, 130])
            
            t_style = TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#3F51B5')),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ])
            
            # Add alternating row background fills
            for i in range(1, len(table_rows)):
                if i % 2 == 0:
                    t_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#F8F9FA'))
                    
            history_table.setStyle(t_style)
            story.append(history_table)
            
            doc.build(story)
            return True, f"Successfully generated PDF report: {os.path.basename(file_path)}"
        except Exception as e:
            return False, f"Failed to generate PDF report: {e}"
