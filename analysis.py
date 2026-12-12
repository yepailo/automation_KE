"""Saving, plotting and PDF report helpers."""
from io import BytesIO

import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from tabulate import tabulate

try:
    from pypdf import PdfReader, PdfWriter      # maintained successor of PyPDF2
except ImportError:                             # pragma: no cover
    from PyPDF2 import PdfReader, PdfWriter


def get_mpp(voltages, currents):
    """Return (index, voltage, current) of the maximum power point."""
    power = np.asarray(voltages) * np.asarray(currents)
    idx = int(np.argmax(power))
    return idx, voltages[idx], currents[idx]


def save_data_to_file(pixel_number, voltage_values, current_values, username):
    """Write a tab separated voltage/current table to <username>_<pixel>_data.txt."""
    file_name = f"{username}_{pixel_number}_data.txt"
    data_table = list(zip(voltage_values, current_values))
    with open(file_name, "w") as file:
        file.write("Voltage\t \t Current\n")
        file.write(tabulate(data_table, tablefmt="plain", floatfmt=(".6f", ".6e")))
    return file_name


def plot_new(vvalues, cvalues, pixel_number, ax):
    """Plot an IV curve with the current sign flipped. Does not modify cvalues."""
    ax.plot(vvalues, [-c for c in cvalues])
    ax.set_title(f" Pixel {pixel_number}")
    ax.set_xlabel("VOLTAGE(V)")
    ax.set_ylabel("CURRENT(A)")


def add_page_heading(pdf_path, title, author, other_details, current_date,
                     output_path="final_plots.pdf"):
    """Prepend a title page to pdf_path and write the result to output_path."""
    packet = BytesIO()
    can = canvas.Canvas(packet, pagesize=A4)
    can.setFont("Helvetica", 16)
    can.drawString(160, 550, f"Title: {title}")
    can.drawString(160, 530, f"Author: {author}")
    can.drawString(160, 510, f"Other Details: {other_details}")
    can.drawString(160, 490, f"Date: {current_date}")
    can.save()
    packet.seek(0)

    output_pdf = PdfWriter()
    output_pdf.add_page(PdfReader(packet).pages[0])
    with open(pdf_path, "rb") as existing:
        for page in PdfReader(existing).pages:
            output_pdf.add_page(page)
        with open(output_path, "wb") as final_pdf:
            output_pdf.write(final_pdf)
    return output_path
