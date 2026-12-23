#!/usr/bin/env python3
"""Wiring of the sensor to the ESP32 (DIP-31), editable source.

pip install schemdraw==0.23
python docs/diagrams/wiring.py     writes docs/assets/wiring-uart.svg and wiring-trig-echo.svg
"""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

ASSETS = Path(__file__).resolve().parents[1] / "assets"
schemdraw.use("svg")


def board(pins: list) -> elm.Ic:
    return elm.Ic(pins=[elm.IcPin(name=n, side="right", anchorname=a) for n, a in pins], edgepadW=1.6, pinspacing=1.4,
                  leadlen=0.6).label("ESP32 DevKit\n(USB power)", "top")


def sensor(pins: list, name: str) -> elm.Ic:
    return elm.Ic(pins=[elm.IcPin(name=n, side="left", anchorname=a) for n, a in pins], edgepadW=1.6, pinspacing=1.4,
                  leadlen=0.6).label(name, "top")


def uart() -> None:
    with schemdraw.Drawing(file=str(ASSETS / "wiring-uart.svg"), show=False) as d:
        d.config(fontsize=12, font="DejaVu Sans", bgcolor="white")
        esp = d.add(board([("GND", "gnd"), ("GND", "gnd2"), ("GPIO26 (RX2)", "rx"), ("3V3", "v")]))
        sen = d.add(sensor([("GND", "gnd"), ("RX", "mode"), ("TX", "tx"), ("VCC", "vcc")],
                           "A02YYUW or A01NYUB").at((esp.v[0] + 6.5, esp.gnd[1])).anchor("gnd"))
        d.add(elm.Line().at(esp.v).to(sen.vcc).color("firebrick").label("3.3 V", "top"))
        d.add(elm.Line().at(esp.rx).to(sen.tx).color("royalblue").label("data, up to 3.3 V", "top"))
        d.add(elm.Line().at(esp.gnd2).to(sen.mode).color("dimgray").label("low = every ping, no smoothing", "top"))
        d.add(elm.Line().at(esp.gnd).to(sen.gnd).label("common GND", "bottom"))


def trig_echo() -> None:
    with schemdraw.Drawing(file=str(ASSETS / "wiring-trig-echo.svg"), show=False) as d:
        d.config(fontsize=12, font="DejaVu Sans", bgcolor="white")
        esp = d.add(board([("GND", "gnd"), ("GPIO26", "echo"), ("GPIO25", "trig"), ("5V (VIN)", "v")]))
        x = esp.v[0] + 10
        sen = d.add(sensor([("GND", "gnd"), ("ECHO", "echo"), ("TRIG", "trig"), ("5V", "vcc")],
                           "JSN-SR04T V3.0").at((x, esp.gnd[1])).anchor("gnd"))
        d.add(elm.Line().at(esp.v).to(sen.vcc).color("firebrick").label("5 V", "top"))
        d.add(elm.Line().at(esp.trig).to(sen.trig).color("seagreen").label("trigger, 3.3 V", "top"))
        node = (esp.echo[0] + 4, esp.echo[1])
        d.add(elm.Line().at(esp.echo).to(node).color("royalblue").label("3.2 V", "top"))
        d.add(elm.Dot().at(node))
        d.add(elm.Resistor().at(node).to(sen.echo).color("royalblue").label("R1 10 kΩ", "top").label("5 V side", "bottom"))
        d.add(elm.Resistor().at(node).to((node[0], esp.gnd[1])).label("R2 18 kΩ", "bottom"))
        d.add(elm.Dot().at((node[0], esp.gnd[1])))
        d.add(elm.Line().at(esp.gnd).to(sen.gnd).label("common GND", "bottom"))


if __name__ == "__main__":
    uart()
    trig_echo()
