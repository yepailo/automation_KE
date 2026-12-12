# -*- coding: utf-8 -*-
"""Manual multiplexer switch control GUI.

Originally created on Mon Mar 27 10:13:57 2023, @author: WAVELABS-R90VZ50M
(layout generated with pygubu).
"""
import logging
import tkinter as tk
from tkinter import messagebox

from multiplexer_control import PIXEL_COUNT, Multiplexer

log = logging.getLogger(__name__)

BG = "#9dceff"
COM_PORTS = ["COM5", "COM3", "COM4", "COM31", "COM7", "Other"]


class MultiplexerApp:
    def __init__(self, master=None):
        self.mux = None

        top = tk.Tk() if master is None else tk.Toplevel(master)
        top.configure(background=BG, height=200, width=200)
        top.geometry("480x320")
        top.resizable(True, True)
        top.title("Multiplexer Control")
        top.protocol("WM_DELETE_WINDOW", self.on_close)

        tk.Label(top, background=BG, font="{Arial} 14 {bold}",
                 text="MULTIPLEXER SWITCH CONTROL").place(anchor="center", relx=0.47, rely=0.07)

        self.port = tk.StringVar(value="COM5")
        tk.OptionMenu(top, self.port, *COM_PORTS).place(anchor="nw", relx=0.05, rely=0.16)
        self.com = tk.StringVar()
        tk.Entry(top, textvariable=self.com, width=13).place(anchor="nw", relx=0.22, rely=0.18)

        instruction = tk.Text(top, background=BG, borderwidth=0, font="{Arial} 10 {}",
                              height=4, width=20, wrap="word")
        instruction.insert("0.0", 'Select Other and enter the COM port manually when it is '
                                  'not in the list. Example: "COM3"')
        instruction.configure(state="disabled")
        instruction.place(anchor="nw", relheight=0.21, relwidth=0.35, relx=0.42, rely=0.17)

        self.comopen = tk.Button(top, text="OPEN COM", command=self.openport)
        self.comopen.place(anchor="nw", relx=0.05, rely=0.29)
        self.close = tk.Button(top, text="CLOSE COM", command=self.serialclose)
        self.close.place(anchor="nw", relx=0.23, rely=0.29)

        self.comstatus = tk.StringVar()
        self.status = tk.Message(top, borderwidth=0, font="{Arial} 10 {}", justify="center",
                                 textvariable=self.comstatus)
        self.status.place(anchor="nw", height=30, relx=0.11, rely=0.44, width=100)

        tk.Label(top, background=BG, font="{Arial} 10 {bold}",
                 text="MULTIPLEXER No:").place(anchor="nw", relx=0.32, rely=0.62)
        self.muxnum = tk.IntVar(value=1)
        tk.OptionMenu(top, self.muxnum, *range(1, PIXEL_COUNT + 1)).place(
            anchor="nw", relx=0.58, rely=0.6)

        self.button = tk.Button(top, text="ON", state="disabled", background="#008000",
                                activebackground="#ffffff", activeforeground="#ffffff",
                                font="{Arial} 9 {bold}", command=self.muxon)
        self.button.place(anchor="nw", relx=0.53, rely=0.71)
        self.buttoff1 = tk.Button(top, text="OFF", state="disabled", background="#ff0000",
                                  activebackground="#ffffff", activeforeground="#ffffff",
                                  font="{Arial} 9 {bold}", command=self.muxoff)
        self.buttoff1.place(anchor="nw", relx=0.65, rely=0.71)

        self.mainwindow = top
        self.set_status(None)

    def run(self):
        self.mainwindow.mainloop()

    def set_status(self, port):
        """port=None shows COM CLOSED (red), otherwise '<port> OPEN' (green)."""
        is_open = port is not None
        self.comstatus.set(f"{port} OPEN" if is_open else "COM CLOSED")
        self.status.configure(background="#008000" if is_open else "#ff0000")
        switch_state = "normal" if is_open else "disabled"
        self.button.configure(state=switch_state)
        self.buttoff1.configure(state=switch_state)
        self.comopen.configure(state="disabled" if is_open else "normal")

    def openport(self):
        port = self.port.get()
        if port == "Other":
            port = self.com.get().strip().upper()
        try:
            self.mux = Multiplexer(port)
        except Exception as e:
            log.exception("Could not open %s", port)
            messagebox.showerror("Multiplexer", f"Could not open {port}:\n{e}")
            self.mux = None
        self.set_status(port if self.mux is not None else None)

    def serialclose(self):
        if self.mux is not None:
            self.mux.close()
            self.mux = None
        self.set_status(None)

    def muxon(self):
        if self.mux is not None:
            self.mux.pixel_on(self.muxnum.get() - 1)

    def muxoff(self):
        if self.mux is not None:
            self.mux.pixel_off(self.muxnum.get() - 1)

    def on_close(self):
        self.serialclose()
        self.mainwindow.destroy()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    MultiplexerApp().run()
