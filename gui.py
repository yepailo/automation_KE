# -*- coding: utf-8 -*-
"""Solar cell IV test GUI (Keithley + 6-channel multiplexer).

Originally created on Wed Oct 18 12:29:52 2023, @author: WAVELABS-R90VZ50M
"""
import logging
import math
import threading
import tkinter as tk
import tkinter.ttk as ttk
from datetime import datetime
from tkinter import messagebox

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from analysis import add_page_heading, plot_new, save_data_to_file
from control import Keithley
from multiplexer_control import DEFAULT_SETTLE, PIXEL_COUNT, Multiplexer

log = logging.getLogger(__name__)

BG = "#9dceff"
A4_INCHES = (8.27, 11.69)
COM_PORTS = ["COM5", "COM3", "COM4", "COM31", "COM7"]


def run_iv_measurement(keithley, mux, pixel_count, start, stop, step, username,
                       pdf_file_path="plots.pdf"):
    """Sweep every pixel up and down, save one data file per pixel and
    a PDF page with all IV curves. Returns the PDF path."""
    num_cols = 2
    num_rows = max(3, math.ceil(pixel_count / num_cols))
    # Figure (not pyplot) so this is safe to run outside the Tk main thread.
    fig = Figure(figsize=A4_INCHES)
    axes = fig.subplots(nrows=num_rows, ncols=num_cols, squeeze=False)
    fig.subplots_adjust(wspace=0.3, hspace=0.5)

    for pixel in range(pixel_count):
        mux.pixel_on(pixel, settle=DEFAULT_SETTLE)
        try:
            v_up, i_up, _ = keithley.sweep(start, stop, step, direction=0)
            v_down, i_down, _ = keithley.sweep(start, stop, step, direction=1)
        finally:
            mux.pixel_off(pixel, settle=DEFAULT_SETTLE)
        voltages = v_up + v_down
        currents = i_up + i_down
        save_data_to_file(pixel, voltages, currents, username)
        plot_new(voltages, currents, pixel, axes[pixel // num_cols, pixel % num_cols])

    with PdfPages(pdf_file_path) as pdf:
        pdf.savefig(fig)
    return pdf_file_path


class DesignNewApp:
    def __init__(self, master=None):
        self.keithley = None
        self.mux = None
        self.busy = False

        top = self.top_main = tk.Tk() if master is None else tk.Toplevel(master)
        top.configure(background=BG, height=600, width=600)
        top.title("Solar Cell test")
        top.protocol("WM_DELETE_WINDOW", self.on_close)

        heading = tk.Text(top, background=BG, font="{Calibri} 24 {bold}",
                          height=0, width=15, wrap="word")
        heading.insert("0.0", "SOLAR CELL TEST")
        heading.configure(state="disabled")
        heading.place(anchor="nw", relx=0.26, rely=0.04)

        # --- connection section -----------------------------------------
        self._label("USER NAME", 0.04, 0.19, font="{Arial} 10 {bold}")
        self.user_name = tk.StringVar()
        ttk.Entry(top, font="{Arial} 12 {}", textvariable=self.user_name).place(
            anchor="nw", relx=0.19, rely=0.19)

        self.port = tk.StringVar(value="COM")
        tk.OptionMenu(top, self.port, *COM_PORTS).place(anchor="nw", relx=0.05, rely=0.26)

        self.conn_mux = ttk.Button(top, text="CONNECT MUX", command=self.connect_multiplexer)
        self.conn_mux.place(anchor="nw", relx=0.19, rely=0.26)

        self.connect_main = ttk.Button(top, text="CONNECT KEITHLEY", command=self.connect_keithley)
        self.connect_main.place(anchor="nw", relx=0.58, rely=0.19)

        self.disconnect_main = ttk.Button(top, text="DISCONNECT ALL", state="disabled",
                                          command=self.disconnect_all)
        self.disconnect_main.place(anchor="nw", relx=0.58, rely=0.25)

        for rely in (0.38, 0.65):
            ttk.Separator(top, orient="horizontal").place(
                bordermode="inside", height=5, relx=0.0, rely=rely, width=600)

        # --- sweep section ------------------------------------------------
        self.start_voltage = self._number_entry("START VOLTAGE", -0.2, 0.04, 0.23, 0.45)
        self.stop_voltage = self._number_entry("STOP VOLTAGE", 1.2, 0.04, 0.23, 0.55)
        self.sweep_voltage = self._number_entry("SWEEP STEP", 0.2, 0.39, 0.57, 0.45)

        self.Sweep_butt = ttk.Button(top, text="START SWEEP", state="disabled",
                                     command=self.start_sweeping)
        self.Sweep_butt.place(anchor="nw", relx=0.39, rely=0.55)

        self._label("MAIN\n    CONTROL\n", 0.74, 0.47, font="{Arial} 14 {italic}")
        self._label("MANUAL\n     CONTROL\n", 0.74, 0.71, font="{Arial} 14 {italic}")

        # --- manual mux section -------------------------------------------
        self._label("PIXEL Number", 0.1, 0.68)
        self.muxnum = tk.IntVar(value=1)
        tk.OptionMenu(top, self.muxnum, *range(1, PIXEL_COUNT + 1)).place(
            anchor="nw", relx=0.27, rely=0.68)
        tk.Button(top, text="ON", background="#008000", activebackground="#ffffff",
                  activeforeground="#ffffff", font="{Arial} 9 {bold}",
                  command=self.muxon).place(anchor="nw", relx=0.22, rely=0.74)
        tk.Button(top, text="OFF", background="#ff0000", activebackground="#ffffff",
                  activeforeground="#ffffff", font="{Arial} 9 {bold}",
                  command=self.muxoff).place(anchor="nw", relx=0.35, rely=0.74)

        self.manual_sweep = ttk.Button(top, text="START MANUAL SWEEP", state="disabled",
                                       command=self.start_manual_sweeping)
        self.manual_sweep.place(anchor="nw", relx=0.20, rely=0.83)

        self.mainwindow = top

    # --- widget helpers ---------------------------------------------------
    def _label(self, text, relx, rely, font="{Arial} 10 {}"):
        lbl = ttk.Label(self.top_main, text=text, background=BG, font=font)
        lbl.place(anchor="nw", relx=relx, rely=rely)
        return lbl

    def _number_entry(self, text, default, label_x, entry_x, rely):
        self._label(text, label_x, rely)
        var = tk.DoubleVar(value=default)
        ttk.Entry(self.top_main, font="{Arial} 10 {}", justify="center",
                  textvariable=var).place(anchor="nw", relheight=0.04, relwidth=0.09,
                                          relx=entry_x, rely=rely)
        return var

    def run(self):
        self.mainwindow.mainloop()

    # --- state ------------------------------------------------------------
    def update_buttons(self):
        ready = self.keithley is not None and self.mux is not None and not self.busy
        state = "normal" if ready else "disabled"
        self.Sweep_butt.configure(state=state)
        self.manual_sweep.configure(state=state)
        connected = self.keithley is not None or self.mux is not None
        self.disconnect_main.configure(state="normal" if connected and not self.busy else "disabled")
        self.connect_main.configure(state="normal" if self.keithley is None else "disabled")
        self.conn_mux.configure(state="normal" if self.mux is None else "disabled")

    # --- connections ------------------------------------------------------
    def connect_keithley(self):
        try:
            self.keithley = Keithley.connect()
            self.keithley.run_start_up_commands()
        except Exception as e:
            log.exception("Keithley connection failed")
            if self.keithley is not None:
                self.keithley.close()
                self.keithley = None
            messagebox.showerror("Keithley", f"Could not connect to the Keithley:\n{e}")
        self.update_buttons()

    def connect_multiplexer(self):
        port = self.port.get()
        try:
            self.mux = Multiplexer(port)
        except Exception as e:
            log.exception("Mux connection failed")
            messagebox.showerror("Multiplexer", f"Could not open {port}:\n{e}")
        self.update_buttons()

    def disconnect_all(self):
        for name in ("keithley", "mux"):
            device = getattr(self, name)
            if device is not None:
                try:
                    device.close()
                except Exception:
                    log.exception("Error closing %s", name)
                setattr(self, name, None)
        self.update_buttons()

    def on_close(self):
        if self.busy and not messagebox.askokcancel(
                "Quit", "A measurement is running. Quit anyway?"):
            return
        self.disconnect_all()
        self.top_main.destroy()

    # --- measurement ------------------------------------------------------
    def start_sweeping(self):
        try:
            start = self.start_voltage.get()
            stop = self.stop_voltage.get()
            step = self.sweep_voltage.get()
        except tk.TclError:
            messagebox.showerror("Sweep", "Start, stop and step must be numbers.")
            return
        if step <= 0 or stop <= start:
            messagebox.showerror("Sweep", "Need step > 0 and stop > start.")
            return
        username = self.user_name.get()
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        def worker():
            try:
                pdf = run_iv_measurement(self.keithley, self.mux, PIXEL_COUNT,
                                         start, stop, step, username)
                final = add_page_heading(pdf, "My Plots", username,
                                         "Plots of pixels", current_date)
                self.top_main.after(0, lambda: self._sweep_finished(None, final))
            except Exception as e:
                log.exception("Measurement failed")
                self.top_main.after(0, lambda e=e: self._sweep_finished(e, None))

        # Run in a background thread so the window stays responsive.
        self.busy = True
        self.update_buttons()
        threading.Thread(target=worker, daemon=True).start()

    def _sweep_finished(self, error, path):
        self.busy = False
        self.update_buttons()
        if error:
            messagebox.showerror("Sweep", f"Measurement failed:\n{error}")
        else:
            log.info("Saved %s", path)
            messagebox.showinfo("Sweep", f"Done. Report saved to {path}")

    # --- manual mux control -----------------------------------------------
    def _manual_mux(self, action):
        if self.mux is None:
            messagebox.showwarning("Multiplexer", "Connect the mux first.")
            return
        if self.busy:
            return
        action(self.muxnum.get() - 1)

    def muxon(self):
        self._manual_mux(lambda p: self.mux.pixel_on(p))

    def muxoff(self):
        self._manual_mux(lambda p: self.mux.pixel_off(p))

    def start_manual_sweeping(self):
        pass  # not implemented yet (same as original)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    DesignNewApp().run()
