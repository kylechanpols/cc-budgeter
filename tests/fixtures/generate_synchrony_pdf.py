"""Generate a synthetic Synchrony Bank credit card statement PDF for testing."""
from fpdf import FPDF

# Shorthand for cell keyword args
_NL = {"new_x": "LMARGIN", "new_y": "NEXT"}


def generate_synchrony_pdf(output_path: str) -> None:
    pdf = FPDF()

    # Page 1: Account summary with statement period
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Synchrony Bank", **_NL)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, "Statement Period: 01/16/2026 - 02/13/2026", **_NL)
    pdf.cell(0, 8, "Account Ending: XXXX", **_NL)
    pdf.cell(0, 8, "Payment Due Date: 03/10/2026", **_NL)
    pdf.ln(10)
    pdf.cell(0, 8, "Account Summary", **_NL)
    pdf.cell(0, 8, "Previous Balance: $1,200.00", **_NL)
    pdf.cell(0, 8, "New Balance: $850.25", **_NL)

    # Page 2: Transaction detail
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 10, "Transaction Detail", **_NL)
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 7, "Date Reference # Description Amount", **_NL)
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 9)

    # Payments section
    pdf.cell(0, 7, "Payments -$600.00", **_NL)
    payment = (
        "01/23 8755719D900XS6H14"
        " ONLINE PAYMENT THANK YOU -$600.00"
    )
    pdf.cell(0, 7, payment, **_NL)
    pdf.cell(0, 7, "Total -$600.00", **_NL)
    pdf.ln(3)

    # Other credits section
    pdf.cell(0, 7, "Other credits -$16.41", **_NL)
    refund = (
        "01/18 0543684D1BLR12E6Z"
        " RETURN CREDIT STORE123 MILPITAS CA -$16.41"
    )
    pdf.cell(0, 7, refund, **_NL)
    pdf.cell(0, 7, "Total -$16.41", **_NL)
    pdf.ln(3)

    # Purchases section
    pdf.cell(0, 7, "Purchases and other debits $266.66", **_NL)
    purchases = [
        "01/16 0543684D1BLHASKA2 WAL-MART #2119 MILPITAS CA $5.44",
        "01/17 0514048D1MHE1DQM5 COSTCO WHOLESALE SUNNYVALE CA $103.57",
        "02/01 5550629D1HZJJNB6M AMAZON.COM SEATTLE WA $127.76",
        "02/10 1234567D1ABCDEFGH TARGET T-1234 CUPERTINO CA $29.89",
    ]
    for p in purchases:
        pdf.cell(0, 7, p, **_NL)
    pdf.cell(0, 7, "Total $266.66", **_NL)
    pdf.ln(3)

    # Interest charges (have dates, should be included)
    pdf.cell(0, 7, "02/13 INTEREST CHARGE ON PURCHASES $0.00", **_NL)
    pdf.ln(3)

    # Summary lines (no dates, should be skipped)
    pdf.cell(0, 7, "Total Fees Charged $0.00", **_NL)
    pdf.cell(0, 7, "Total Interest Charged $0.00", **_NL)

    pdf.output(output_path)


if __name__ == "__main__":
    import os
    output = os.path.join(
        os.path.dirname(__file__), "synchrony_cc", "synchrony_feb2026.pdf",
    )
    generate_synchrony_pdf(output)
    print(f"Generated: {output}")
