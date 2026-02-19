"""Generate a synthetic Amex credit card statement PDF for testing."""
from fpdf import FPDF


def generate_amex_pdf(output_path: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "American Express", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, "Statement Period: 01/01/25 - 01/31/25", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, "Account Ending: 1234", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Transaction table
    pdf.set_font("Helvetica", "B", 10)
    col_widths = [30, 100, 40]
    headers = ["Date", "Description", "Amount"]
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 8, header, border=1)
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    transactions = [
        ("01/03/25", "WHOLE FOODS MARKET", "87.32"),
        ("01/05/25", "UBER EATS", "32.50"),
        ("01/08/25", "NETFLIX.COM", "15.99"),
        ("01/12/25", "SHELL OIL", "45.00"),
        ("01/15/25", "PAYMENT RECEIVED - THANK YOU", "-500.00"),
        ("01/20/25", "AMAZON.COM", "129.99"),
    ]

    for date, desc, amount in transactions:
        pdf.cell(col_widths[0], 8, date, border=1)
        pdf.cell(col_widths[1], 8, desc, border=1)
        pdf.cell(col_widths[2], 8, amount, border=1)
        pdf.ln()

    pdf.output(output_path)


if __name__ == "__main__":
    import os
    output = os.path.join(os.path.dirname(__file__), "amex_cc", "amex_jan2025.pdf")
    generate_amex_pdf(output)
    print(f"Generated: {output}")
