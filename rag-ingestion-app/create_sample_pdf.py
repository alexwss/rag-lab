#!/usr/bin/env python3
"""
Generate a sample bill PDF for testing the ingestion app.
"""

from fpdf import FPDF

class BillPDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'ELECTRICITY BILL', 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def create_sample_bill():
    pdf = BillPDF()
    pdf.add_page()

    # Bill header
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Customer Information', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.cell(0, 8, 'Account Number: 123456789', 0, 1)
    pdf.cell(0, 8, 'Customer Name: John Doe', 0, 1)
    pdf.cell(0, 8, 'Service Address: 123 Main Street, Anytown, USA', 0, 1)
    pdf.cell(0, 8, 'Billing Period: April 1, 2024 - April 30, 2024', 0, 1)
    pdf.ln(10)

    # Usage details
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Electricity Usage', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.cell(0, 8, 'Previous Reading: 15,420 kWh', 0, 1)
    pdf.cell(0, 8, 'Current Reading: 15,680 kWh', 0, 1)
    pdf.cell(0, 8, 'Usage This Period: 260 kWh', 0, 1)
    pdf.cell(0, 8, 'Rate: $0.12 per kWh', 0, 1)
    pdf.ln(10)

    # Charges
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Charges', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.cell(80, 8, 'Electricity Charge:', 0, 0)
    pdf.cell(0, 8, '$31.20', 0, 1)
    pdf.cell(80, 8, 'Service Charge:', 0, 0)
    pdf.cell(0, 8, '$15.00', 0, 1)
    pdf.cell(80, 8, 'Taxes:', 0, 0)
    pdf.cell(0, 8, '$4.63', 0, 1)
    pdf.set_font('Arial', 'B', 10)
    pdf.cell(80, 8, 'Total Amount Due:', 0, 0)
    pdf.cell(0, 8, '$50.83', 0, 1)
    pdf.ln(10)

    # Payment information
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Payment Information', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.cell(0, 8, 'Due Date: May 15, 2024', 0, 1)
    pdf.cell(0, 8, 'Payment Methods: Online, Mail, Phone', 0, 1)
    pdf.cell(0, 8, 'Late Payment Fee: $5.00 after due date', 0, 1)
    pdf.ln(10)

    # Important notices
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Important Notices', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.multi_cell(0, 8, 'Thank you for being our valued customer. This bill reflects your electricity usage for the billing period shown above. Please pay by the due date to avoid late fees. If you have any questions about this bill, please contact our customer service at 1-800-POWER or visit our website at www.electriccompany.com.')
    pdf.ln(10)

    # Energy saving tips
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Energy Saving Tips', 0, 1)
    pdf.set_font('Arial', '', 10)
    pdf.multi_cell(0, 8, '- Turn off lights when not in use\n- Unplug electronics when not using them\n- Use energy-efficient appliances\n- Set your thermostat to 78°F in summer and 68°F in winter\n- Wash clothes in cold water when possible')

    return pdf

if __name__ == "__main__":
    pdf = create_sample_bill()
    pdf.output("sample_bill.pdf")
    print("Sample bill PDF created: sample_bill.pdf")