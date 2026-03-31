from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from datetime import datetime
import io

class PDFGenerator:
    @staticmethod
    def generate_travel_plan(plan: dict) -> bytes:
        """Generate a beautiful PDF travel plan"""
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f77b4'),
            spaceAfter=30
        )
        
        title = Paragraph(f"Travel Plan: {plan['destination_city']}", title_style)
        story.append(title)
        
        # Trip details
        details = f"""
        <b>Dates:</b> {plan['start_date']} to {plan['end_date']}<br/>
        <b>Duration:</b> {plan['total_days']} days<br/>
        <b>Budget:</b> {plan['currency']} {plan['budget']:,.2f}<br/>
        <b>Travel Style:</b> {plan['preferences']['travel_style'].capitalize()}<br/>
        """
        
        details_style = ParagraphStyle('Details', parent=styles['Normal'], fontSize=12, spaceAfter=20)
        story.append(Paragraph(details, details_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Budget section
        story.append(Paragraph("Budget Breakdown", styles['Heading2']))
        bs = plan.get('budget_summary') or {
            'flights': sum(f.get('price', 0) for f in plan.get('flights', [])),
            'accommodation': sum(a.get('total_price', 0) for a in plan.get('accommodations', [])),
            'activities': sum(d.get('total_cost', 0) for d in plan.get('daily_itinerary', [])),
        }
        bs.setdefault('total', bs.get('flights', 0) + bs.get('accommodation', 0) + bs.get('activities', 0))
        budget_data = [
            ['Category', 'Amount'],
            ['Flights', f"{plan['currency']} {bs['flights']:,.2f}"],
            ['Accommodation', f"{plan['currency']} {bs['accommodation']:,.2f}"],
            ['Activities', f"{plan['currency']} {bs['activities']:,.2f}"],
            ['Total', f"{plan['currency']} {bs['total']:,.2f}"]
        ]
        
        budget_table = Table(budget_data, colWidths=[2*inch, 2*inch])
        budget_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(budget_table)
        story.append(Spacer(1, 0.2 * inch))
        
        # Flights
        story.append(Paragraph("Flight Options", styles['Heading2']))
        for i, flight in enumerate(plan['flights'], 1):
            flight_text = f"""
            <b>Option {i}:</b> {flight['airline']}<br/>
            Departure: {flight['departure_time']}<br/>
            Arrival: {flight['arrival_time']}<br/>
            Duration: {flight['duration']}<br/>
            Price: {plan['currency']} {flight['price']:,.2f}<br/>
            """
            story.append(Paragraph(flight_text, styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))
        
        # Accommodation
        story.append(Paragraph("Accommodation Options", styles['Heading2']))
        for i, acc in enumerate(plan['accommodations'], 1):
            acc_text = f"""
            <b>Option {i}:</b> {acc['name']} (⭐ {acc['rating']}/5)<br/>
            Address: {acc['address']}<br/>
            Price: {plan['currency']} {acc['price_per_night']:,.2f} per night<br/>
            Total: {plan['currency']} {acc['total_price']:,.2f}<br/>
            Amenities: {', '.join(acc['amenities'])}<br/>
            """
            story.append(Paragraph(acc_text, styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))
        
        # Daily Itinerary
        story.append(Paragraph("Daily Itinerary", styles['Heading2']))
        for day in plan['daily_itinerary']:
            day_text = f"""
            <b>Day {day['day_number']}: {day['date']}</b><br/>
            """
            story.append(Paragraph(day_text, styles['Heading3']))
            
            for activity in day['activities']:
                activity_text = f"""
                • <b>{activity['name']}</b> - {activity['description']}<br/>
                  Duration: {activity['duration_hours']} hours | Cost: {plan['currency']} {activity['cost']:,.2f}<br/>
                """
                story.append(Paragraph(activity_text, styles['Normal']))
            
            story.append(Paragraph(f"<b>Daily Total:</b> {plan['currency']} {day['total_cost']:,.2f}", styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))
        
        # Travel Tips
        if plan.get('tips'):
            story.append(Paragraph("Travel Tips", styles['Heading2']))
            for tip in plan['tips']:
                story.append(Paragraph(f"• {tip}", styles['Normal']))
        
        # Footer
        story.append(Spacer(1, 0.5 * inch))
        footer = Paragraph(f"Generated by AI Travel Assistant on {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal'])
        story.append(footer)
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        return buffer.getvalue()